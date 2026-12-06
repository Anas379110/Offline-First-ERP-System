import csv
from datetime import timedelta

from django.http import HttpResponse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Customer, Expense, Invoice, Product, SyncOperation
from .serializers import (
    CustomerSerializer,
    ExpenseSerializer,
    InvoiceSerializer,
    ProductSerializer,
    SyncOperationSerializer,
)
from .sync import apply_ops, changes_since, post_invoice


class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [IsAuthenticated]


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAuthenticated]


class ExpenseViewSet(viewsets.ModelViewSet):
    queryset = Expense.objects.all()
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated]


class InvoiceViewSet(viewsets.ModelViewSet):
    queryset = Invoice.objects.prefetch_related("lines__product").select_related("customer")
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def post_invoice(self, request, pk=None):
        invoice = self.get_object()
        try:
            post_invoice(invoice, request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(InvoiceSerializer(invoice).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        invoice = self.get_object()
        if invoice.status != Invoice.Status.POSTED:
            return Response({"detail": "only posted invoices can be cancelled"},
                            status=status.HTTP_400_BAD_REQUEST)
        for line in invoice.lines.select_related("product"):
            line.product.stock_qty += line.qty
            line.product.save(update_fields=["stock_qty", "updated_at"])
        invoice.status = Invoice.Status.CANCELLED
        invoice.save(update_fields=["status", "updated_at"])
        return Response(InvoiceSerializer(invoice).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def sync_push(request):
    ops = request.data.get("ops")
    if not isinstance(ops, list) or not ops:
        return Response({"detail": "ops must be a non-empty list"},
                        status=status.HTTP_400_BAD_REQUEST)
    results = apply_ops(request.user, ops[:500])
    return Response({
        "results": results,
        "server_time": timezone.now().isoformat(),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sync_pull(request):
    since_raw = request.query_params.get("since")
    since = parse_datetime(since_raw) if since_raw else None
    if since is None:
        since = timezone.now() - timedelta(days=30)
    changes = changes_since(since)
    return Response({
        "products": ProductSerializer(changes["products"], many=True).data,
        "customers": CustomerSerializer(changes["customers"], many=True).data,
        "invoices": InvoiceSerializer(changes["invoices"], many=True).data,
        "expenses": ExpenseSerializer(changes["expenses"], many=True).data,
        "server_time": timezone.now().isoformat(),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def sync_status(request):
    applied = SyncOperation.objects.filter(result="applied").count()
    duplicates = SyncOperation.objects.filter(result="duplicate").count()
    errors = SyncOperation.objects.filter(result="error").count()
    recent = SyncOperationSerializer(SyncOperation.objects.all()[:10], many=True).data
    return Response({
        "applied": applied, "duplicates": duplicates, "errors": errors,
        "recent": recent, "server_time": timezone.now().isoformat(),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard(request):
    posted = Invoice.objects.filter(status=Invoice.Status.POSTED)
    sales_total = sum(inv.total for inv in posted)
    month_start = timezone.now().date().replace(day=1)
    month_sales = sum(inv.total for inv in posted.filter(issue_date__gte=month_start))
    low_stock = Product.objects.filter(is_active=True, stock_qty__lte=5).count()
    return Response({
        "products": Product.objects.filter(is_active=True).count(),
        "customers": Customer.objects.count(),
        "invoices_posted": posted.count(),
        "invoices_draft": Invoice.objects.filter(status=Invoice.Status.DRAFT).count(),
        "sales_total": str(sales_total),
        "sales_this_month": str(month_sales),
        "expenses_total": str(sum(e.amount for e in Expense.objects.all())),
        "low_stock": low_stock,
        "synced_operations": SyncOperation.objects.filter(result="applied").count(),
    })


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def report_summary(request):
    posted = Invoice.objects.filter(status=Invoice.Status.POSTED).prefetch_related("lines")
    rows = []
    for inv in posted:
        for line in inv.lines.all():
            rows.append({
                "number": inv.number, "customer": inv.customer.name,
                "issue_date": inv.issue_date.isoformat(), "sku": line.product.sku,
                "product": line.product.name, "qty": line.qty,
                "unit_price": str(line.unit_price), "line_total": str(line.line_total),
            })
    if request.query_params.get("export") == "csv":
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="sales-report.csv"'
        writer = csv.DictWriter(resp, fieldnames=[
            "number", "customer", "issue_date", "sku", "product", "qty", "unit_price", "line_total",
        ])
        writer.writeheader()
        writer.writerows(rows)
        return resp
    return Response({
        "posted_invoices": posted.count(),
        "sales_total": str(sum(inv.total for inv in posted)),
        "lines": rows,
    })
