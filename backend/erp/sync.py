"""Offline-sync engine.

Clients queue mutations while disconnected and push them as an ordered batch
of operations. Every op carries a client-generated op_id (UUID); the server
applies each op at most once and records the outcome in SyncOperation, so
retrying a push after a flaky network never double-applies. Entities are
matched by their client_id (the UUID the client minted offline), which also
lets one batch create a customer and an invoice for it in order.
"""
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import (
    Customer,
    Expense,
    Invoice,
    InvoiceLine,
    Product,
    SyncOperation,
)


def _resolve(model, ref):
    """Resolve a reference that may be a server pk or a client_id UUID."""
    if ref is None:
        return None
    try:
        return model.objects.get(pk=int(ref))
    except (ValueError, TypeError, model.DoesNotExist):
        pass
    try:
        return model.objects.get(client_id=ref)
    except (model.DoesNotExist, ValueError, TypeError):
        return None


def _create_product(p):
    existing = _resolve(Product, p.get("client_id"))
    if existing:
        return existing, "product already existed"
    return Product.objects.create(
        client_id=p.get("client_id"),
        sku=p["sku"],
        name=p["name"],
        name_ar=p.get("name_ar", ""),
        price=Decimal(str(p["price"])),
        stock_qty=int(p.get("stock_qty", 0)),
    ), "created"


def _create_customer(p):
    existing = _resolve(Customer, p.get("client_id"))
    if existing:
        return existing, "customer already existed"
    return Customer.objects.create(
        client_id=p.get("client_id"),
        name=p["name"],
        phone=p.get("phone", ""),
        email=p.get("email", ""),
        address=p.get("address", ""),
    ), "created"


def _create_expense(p):
    existing = _resolve(Expense, p.get("client_id"))
    if existing:
        return existing, "expense already existed"
    return Expense.objects.create(
        client_id=p.get("client_id"),
        title=p["title"],
        category=p.get("category", ""),
        amount=Decimal(str(p["amount"])),
        expense_date=p["expense_date"],
    ), "created"


def post_invoice(invoice, user=None):
    """Post a draft invoice: check stock, deduct it, stamp totals."""
    if invoice.status != Invoice.Status.DRAFT:
        raise ValueError(f"invoice {invoice.number} is {invoice.status}")
    lines = list(invoice.lines.select_related("product"))
    if not lines:
        raise ValueError("invoice has no lines")
    for line in lines:
        if line.product.stock_qty < line.qty:
            raise ValueError(f"insufficient stock for {line.product.sku}")
    total = Decimal("0")
    for line in lines:
        line.product.stock_qty -= line.qty
        line.product.save(update_fields=["stock_qty", "updated_at"])
        total += line.line_total
    invoice.total = total
    invoice.status = Invoice.Status.POSTED
    invoice.posted_at = timezone.now()
    invoice.save(update_fields=["total", "status", "posted_at", "updated_at"])
    return invoice


def _create_invoice(p, user):
    existing = _resolve(Invoice, p.get("client_id"))
    if existing:
        return existing, "invoice already existed"
    customer = _resolve(Customer, p.get("customer"))
    if customer is None:
        raise ValueError("customer not found")
    invoice = Invoice.objects.create(
        client_id=p.get("client_id"),
        customer=customer,
        issue_date=p["issue_date"],
        notes=p.get("notes", ""),
        created_by=user,
    )
    total = Decimal("0")
    for lp in p.get("lines", []):
        product = _resolve(Product, lp.get("product"))
        if product is None:
            raise ValueError("product not found")
        qty = int(lp["qty"])
        unit_price = Decimal(str(lp["unit_price"]))
        line_total = unit_price * qty
        InvoiceLine.objects.create(
            invoice=invoice, product=product, qty=qty,
            unit_price=unit_price, line_total=line_total,
        )
        total += line_total
    invoice.total = total
    invoice.save(update_fields=["total", "updated_at"])
    if p.get("post"):
        post_invoice(invoice, user)
    return invoice, "created"


def _post_invoice(p, user):
    invoice = _resolve(Invoice, p.get("client_id"))
    if invoice is None:
        raise ValueError("invoice not found")
    if invoice.status == Invoice.Status.POSTED:
        return invoice, "already posted"
    post_invoice(invoice, user)
    return invoice, "posted"


HANDLERS = {
    ("product", "create"): lambda p, u: _create_product(p),
    ("customer", "create"): lambda p, u: _create_customer(p),
    ("expense", "create"): lambda p, u: _create_expense(p),
    ("invoice", "create"): _create_invoice,
    ("invoice", "post"): _post_invoice,
}


def apply_ops(user, ops):
    """Apply an ordered batch; one result per op. Each op is atomic."""
    results = []
    for op in ops:
        op_id = op.get("op_id")
        entity = op.get("entity")
        action = op.get("action")
        payload = op.get("payload") or {}
        prior = SyncOperation.objects.filter(op_id=op_id).first()
        if prior:
            results.append({"op_id": str(op_id), "result": "duplicate"})
            continue
        handler = HANDLERS.get((entity, action))
        if handler is None:
            SyncOperation.objects.create(
                op_id=op_id, user=user, entity=entity or "", action=action or "",
                result="error", detail="unknown operation",
            )
            results.append({"op_id": str(op_id), "result": "error", "detail": "unknown operation"})
            continue
        try:
            with transaction.atomic():
                obj, detail = handler(payload, user)
                SyncOperation.objects.create(
                    op_id=op_id, user=user, entity=entity, action=action,
                    result="applied", detail=detail,
                )
            results.append({
                "op_id": str(op_id), "result": "applied",
                "server_id": obj.pk, "detail": detail,
            })
        except Exception as exc:  # per-op failure must not sink the batch
            results.append({"op_id": str(op_id), "result": "error", "detail": str(exc)[:280]})
    return results


def changes_since(since):
    """All entities changed after the watermark, for client pull."""
    return {
        "products": Product.objects.filter(updated_at__gt=since),
        "customers": Customer.objects.filter(updated_at__gt=since),
        "invoices": Invoice.objects.filter(updated_at__gt=since).prefetch_related("lines"),
        "expenses": Expense.objects.filter(updated_at__gt=since),
    }
