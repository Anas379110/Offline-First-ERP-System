from rest_framework import serializers

from .models import Customer, Expense, Invoice, InvoiceLine, Product, SyncOperation


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "client_id", "sku", "name", "name_ar", "price", "stock_qty", "is_active", "updated_at"]
        read_only_fields = ["updated_at"]


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ["id", "client_id", "name", "phone", "email", "address", "updated_at"]
        read_only_fields = ["updated_at"]


class ExpenseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Expense
        fields = ["id", "client_id", "title", "category", "amount", "expense_date", "updated_at"]
        read_only_fields = ["updated_at"]


class InvoiceLineSerializer(serializers.ModelSerializer):
    product_sku = serializers.CharField(source="product.sku", read_only=True)
    product_name = serializers.CharField(source="product.name", read_only=True)

    class Meta:
        model = InvoiceLine
        fields = ["id", "product", "product_sku", "product_name", "qty", "unit_price", "line_total"]
        read_only_fields = ["line_total"]


class InvoiceSerializer(serializers.ModelSerializer):
    lines = InvoiceLineSerializer(many=True)
    customer_name = serializers.CharField(source="customer.name", read_only=True)

    class Meta:
        model = Invoice
        fields = ["id", "client_id", "number", "customer", "customer_name", "status",
                  "issue_date", "notes", "total", "posted_at", "lines", "updated_at"]
        read_only_fields = ["number", "total", "posted_at", "updated_at"]

    def create(self, validated_data):
        lines = validated_data.pop("lines", [])
        from decimal import Decimal
        invoice = Invoice.objects.create(
            created_by=validated_data.pop("created_by", None), **validated_data
        )
        total = Decimal("0")
        for line in lines:
            line["line_total"] = line["unit_price"] * line["qty"]
            total += line["line_total"]
            InvoiceLine.objects.create(invoice=invoice, **line)
        invoice.total = total
        invoice.save(update_fields=["total", "updated_at"])
        return invoice


class SyncOperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncOperation
        fields = ["id", "op_id", "entity", "action", "result", "detail", "applied_at"]
