import uuid

from django.conf import settings
from django.db import models


class ClientOwnedModel(models.Model):
    """Entity that may originate on an offline client.

    client_id is the UUID the client generated while offline; it lets the
    sync endpoint upsert idempotently and lets later operations in the same
    batch reference rows the server has never seen.
    """

    client_id = models.UUIDField(null=True, blank=True, unique=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Product(ClientOwnedModel):
    sku = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    stock_qty = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["sku"]

    def __str__(self):
        return f"{self.sku} {self.name}"


class Customer(ClientOwnedModel):
    name = models.CharField(max_length=200)
    phone = models.CharField(max_length=40, blank=True)
    email = models.EmailField(blank=True)
    address = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Invoice(ClientOwnedModel):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        POSTED = "posted", "Posted"
        CANCELLED = "cancelled", "Cancelled"

    number = models.CharField(max_length=20, unique=True, editable=False)
    customer = models.ForeignKey(Customer, related_name="invoices", on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    issue_date = models.DateField()
    notes = models.CharField(max_length=300, blank=True)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    posted_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def save(self, *args, **kwargs):
        if not self.number:
            last = Invoice.objects.order_by("-id").values_list("id", flat=True).first() or 0
            self.number = f"INV-{last + 1:05d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return self.number


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, related_name="lines", on_delete=models.CASCADE)
    product = models.ForeignKey(Product, related_name="invoice_lines", on_delete=models.PROTECT)
    qty = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.invoice.number} / {self.product.sku} x{self.qty}"


class Expense(ClientOwnedModel):
    title = models.CharField(max_length=200)
    category = models.CharField(max_length=60, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    expense_date = models.DateField()

    class Meta:
        ordering = ["-expense_date", "-id"]

    def __str__(self):
        return f"{self.title} {self.amount}"


class SyncOperation(models.Model):
    """One applied (or deduplicated) offline operation, keyed by its op_id."""

    op_id = models.UUIDField(unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    entity = models.CharField(max_length=30)
    action = models.CharField(max_length=20)
    result = models.CharField(max_length=20)  # applied | duplicate | error
    detail = models.CharField(max_length=300, blank=True)
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.op_id} {self.entity}:{self.action} {self.result}"
