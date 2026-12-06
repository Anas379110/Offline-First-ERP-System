"""Seed the initial sample data: a catalog, customers and two invoices.

Idempotent: skips when products already exist.
"""
from decimal import Decimal

from django.core.management.base import BaseCommand

from erp.models import Expense, Customer, Invoice, InvoiceLine, Product
from erp.sync import post_invoice


class Command(BaseCommand):
    help = "Seed the initial catalog, customers and sample invoices."

    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write("Data already seeded; skipping.")
            return
        p1 = Product.objects.create(sku="FLR-001", name="All-Purpose Flour 1kg", name_ar="دقيق متعدد الاستخدامات 1كغ", price=Decimal("1.50"), stock_qty=120)
        p2 = Product.objects.create(sku="SGR-001", name="Sugar 1kg", name_ar="سكر 1كغ", price=Decimal("1.20"), stock_qty=90)
        p3 = Product.objects.create(sku="OIL-001", name="Sunflower Oil 1L", name_ar="زيت دوار الشمس 1ل", price=Decimal("3.75"), stock_qty=4)
        c1 = Customer.objects.create(name="Corner Market", phone="+352000111")
        c2 = Customer.objects.create(name="Neighborhood Bakery", phone="+352000222")
        inv = Invoice.objects.create(customer=c1, issue_date="2026-12-01")
        InvoiceLine.objects.create(invoice=inv, product=p1, qty=10, unit_price=p1.price, line_total=p1.price * 10)
        InvoiceLine.objects.create(invoice=inv, product=p2, qty=5, unit_price=p2.price, line_total=p2.price * 5)
        post_invoice(inv)
        Invoice.objects.create(customer=c2, issue_date="2026-12-05", notes="Awaiting confirmation")
        Expense.objects.create(title="Delivery fuel", category="logistics", amount=Decimal("18.00"), expense_date="2026-12-03")
        self.stdout.write("Seeded catalog, customers, invoices and an expense.")
