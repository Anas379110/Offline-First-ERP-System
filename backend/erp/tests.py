import uuid
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Customer, Expense, Invoice, InvoiceLine, Product, SyncOperation
from .sync import post_invoice


def make_product(sku="P-1", price="10.00", stock=20, **kw):
    return Product.objects.create(sku=sku, name=f"Product {sku}", price=price, stock_qty=stock, **kw)


class SyncEngineTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("admin", password="pass1234")

    def push(self, ops):
        from .sync import apply_ops
        return apply_ops(self.user, ops)

    def test_push_creates_product(self):
        cid = str(uuid.uuid4())
        results = self.push([{"op_id": str(uuid.uuid4()), "entity": "product", "action": "create",
                              "payload": {"client_id": cid, "sku": "P-9", "name": "Flour", "price": "2.50", "stock_qty": 30}}])
        self.assertEqual(results[0]["result"], "applied")
        self.assertTrue(Product.objects.filter(client_id=cid, sku="P-9").exists())

    def test_push_is_idempotent_by_op_id(self):
        op = {"op_id": str(uuid.uuid4()), "entity": "product", "action": "create",
              "payload": {"client_id": str(uuid.uuid4()), "sku": "P-10", "name": "Sugar", "price": "1.00", "stock_qty": 5}}
        first = self.push([op])
        second = self.push([op])
        self.assertEqual(first[0]["result"], "applied")
        self.assertEqual(second[0]["result"], "duplicate")
        self.assertEqual(Product.objects.filter(sku="P-10").count(), 1)

    def test_same_client_id_twice_does_not_duplicate_row(self):
        cid = str(uuid.uuid4())
        payload = {"client_id": cid, "sku": "P-11", "name": "Oil", "price": "3.00", "stock_qty": 8}
        self.push([{"op_id": str(uuid.uuid4()), "entity": "product", "action": "create", "payload": payload}])
        self.push([{"op_id": str(uuid.uuid4()), "entity": "product", "action": "create", "payload": payload}])
        self.assertEqual(Product.objects.filter(client_id=cid).count(), 1)

    def test_batch_customer_then_invoice_by_client_refs(self):
        cust_cid = str(uuid.uuid4())
        prod = make_product("P-20", stock=10)
        inv_cid = str(uuid.uuid4())
        results = self.push([
            {"op_id": str(uuid.uuid4()), "entity": "customer", "action": "create",
             "payload": {"client_id": cust_cid, "name": "Offline Shop"}},
            {"op_id": str(uuid.uuid4()), "entity": "invoice", "action": "create",
             "payload": {"client_id": inv_cid, "customer": cust_cid, "issue_date": "2026-12-06",
                         "post": True,
                         "lines": [{"product": str(prod.client_id or prod.pk), "qty": 3, "unit_price": "10.00"}]}},
        ])
        self.assertEqual([r["result"] for r in results], ["applied", "applied"])
        inv = Invoice.objects.get(client_id=inv_cid)
        self.assertEqual(inv.status, Invoice.Status.POSTED)
        self.assertEqual(str(inv.total), "30.00")
        prod.refresh_from_db()
        self.assertEqual(prod.stock_qty, 7)

    def test_failed_op_does_not_sink_batch(self):
        results = self.push([
            {"op_id": str(uuid.uuid4()), "entity": "invoice", "action": "create",
             "payload": {"client_id": str(uuid.uuid4()), "customer": 99999, "issue_date": "2026-12-06", "lines": []}},
            {"op_id": str(uuid.uuid4()), "entity": "expense", "action": "create",
             "payload": {"client_id": str(uuid.uuid4()), "title": "Fuel", "amount": "5.00", "expense_date": "2026-12-06"}},
        ])
        self.assertEqual(results[0]["result"], "error")
        self.assertEqual(results[1]["result"], "applied")
        self.assertEqual(Expense.objects.count(), 1)

    def test_unknown_operation_recorded_as_error(self):
        results = self.push([{"op_id": str(uuid.uuid4()), "entity": "spaceship", "action": "launch", "payload": {}}])
        self.assertEqual(results[0]["result"], "error")
        self.assertEqual(SyncOperation.objects.filter(result="error").count(), 1)

    def test_insufficient_stock_blocks_posting(self):
        prod = make_product("P-30", stock=1)
        results = self.push([
            {"op_id": str(uuid.uuid4()), "entity": "invoice", "action": "create",
             "payload": {"client_id": str(uuid.uuid4()), "customer": Customer.objects.create(name="C").pk,
                         "issue_date": "2026-12-06", "post": True,
                         "lines": [{"product": prod.pk, "qty": 5, "unit_price": "10.00"}]}},
        ])
        self.assertEqual(results[0]["result"], "error")
        prod.refresh_from_db()
        self.assertEqual(prod.stock_qty, 1)


class InvoiceRulesTests(TestCase):
    def test_post_invoice_deducts_stock_and_totals(self):
        prod = make_product("P-40", price="4.50", stock=12)
        inv = Invoice.objects.create(customer=Customer.objects.create(name="C"), issue_date="2026-12-06")
        InvoiceLine.objects.create(invoice=inv, product=prod, qty=4, unit_price=prod.price, line_total=Decimal(str(prod.price)) * 4)
        post_invoice(inv)
        inv.refresh_from_db()
        prod.refresh_from_db()
        self.assertEqual(inv.status, Invoice.Status.POSTED)
        self.assertEqual(str(inv.total), "18.00")
        self.assertEqual(prod.stock_qty, 8)
        self.assertIsNotNone(inv.posted_at)

    def test_invoice_number_auto_assigned_unique(self):
        c = Customer.objects.create(name="C")
        a = Invoice.objects.create(customer=c, issue_date="2026-12-06")
        b = Invoice.objects.create(customer=c, issue_date="2026-12-06")
        self.assertNotEqual(a.number, b.number)
        self.assertTrue(a.number.startswith("INV-"))

    def test_double_post_rejected(self):
        prod = make_product("P-41", stock=5)
        inv = Invoice.objects.create(customer=Customer.objects.create(name="C"), issue_date="2026-12-06")
        InvoiceLine.objects.create(invoice=inv, product=prod, qty=1, unit_price=prod.price, line_total=Decimal(str(prod.price)))
        post_invoice(inv)
        with self.assertRaises(ValueError):
            post_invoice(inv)


class ApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("admin", password="pass1234")
        self.client = APIClient()
        resp = self.client.post("/api/v1/auth/token/", {"username": "admin", "password": "pass1234"})
        self.client.credentials(HTTP_AUTHORIZATION="Bearer " + resp.data["access"])

    def test_anonymous_401(self):
        anon = APIClient()
        for url in ["/api/v1/products/", "/api/v1/customers/", "/api/v1/invoices/",
                    "/api/v1/dashboard/", "/api/v1/sync/pull/"]:
            self.assertEqual(anon.get(url).status_code, 401, url)

    def test_health_open(self):
        self.assertEqual(APIClient().get("/api/v1/health/").status_code, 200)

    def test_product_crud(self):
        resp = self.client.post("/api/v1/products/", {"sku": "P-50", "name": "Rice", "price": "2.00", "stock_qty": 15})
        self.assertEqual(resp.status_code, 201)
        pid = resp.data["id"]
        self.assertEqual(self.client.patch(f"/api/v1/products/{pid}/", {"stock_qty": 9}).data["stock_qty"], 9)

    def test_invoice_flow_post_and_cancel(self):
        prod = make_product("P-60", price="6.00", stock=10)
        cust = Customer.objects.create(name="Web Customer")
        resp = self.client.post("/api/v1/invoices/", {
            "customer": cust.pk, "issue_date": "2026-12-06",
            "lines": [{"product": prod.pk, "qty": 2, "unit_price": "6.00"}],
        }, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        inv_id = resp.data["id"]
        self.assertEqual(resp.data["status"], "draft")
        posted = self.client.post(f"/api/v1/invoices/{inv_id}/post_invoice/")
        self.assertEqual(posted.status_code, 200, posted.data)
        self.assertEqual(posted.data["status"], "posted")
        prod.refresh_from_db()
        self.assertEqual(prod.stock_qty, 8)
        cancelled = self.client.post(f"/api/v1/invoices/{inv_id}/cancel/")
        self.assertEqual(cancelled.data["status"], "cancelled")
        prod.refresh_from_db()
        self.assertEqual(prod.stock_qty, 10)

    def test_sync_endpoints_round_trip(self):
        cid = str(uuid.uuid4())
        resp = self.client.post("/api/v1/sync/push/", {"ops": [
            {"op_id": str(uuid.uuid4()), "entity": "customer", "action": "create",
             "payload": {"client_id": cid, "name": "Sync Customer"}},
        ]}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["results"][0]["result"], "applied")
        pulled = self.client.get("/api/v1/sync/pull/")
        names = [c["name"] for c in pulled.data["customers"]]
        self.assertIn("Sync Customer", names)
        self.assertIn("server_time", pulled.data)

    def test_sync_pull_since_watermark_filters(self):
        make_product("P-70")
        pulled = self.client.get("/api/v1/sync/pull/?since=2999-01-01T00:00:00Z")
        self.assertEqual(pulled.data["products"], [])

    def test_sync_status_counts(self):
        self.client.post("/api/v1/sync/push/", {"ops": [
            {"op_id": str(uuid.uuid4()), "entity": "customer", "action": "create",
             "payload": {"client_id": str(uuid.uuid4()), "name": "S"}},
        ]}, format="json")
        data = self.client.get("/api/v1/sync/status/").data
        self.assertEqual(data["applied"], 1)
        self.assertEqual(data["errors"], 0)

    def test_dashboard_and_report(self):
        prod = make_product("P-80", price="5.00", stock=7)
        inv = Invoice.objects.create(customer=Customer.objects.create(name="C"), issue_date="2026-12-06")
        InvoiceLine.objects.create(invoice=inv, product=prod, qty=2, unit_price=prod.price, line_total=Decimal(str(prod.price)) * 2)
        post_invoice(inv)
        dash = self.client.get("/api/v1/dashboard/").data
        self.assertEqual(dash["invoices_posted"], 1)
        self.assertEqual(dash["sales_total"], "10.00")
        rep = self.client.get("/api/v1/reports/summary/").data
        self.assertEqual(rep["posted_invoices"], 1)
        csv_resp = self.client.get("/api/v1/reports/summary/?export=csv")
        self.assertEqual(csv_resp["Content-Type"], "text/csv")

    def test_audit_log_records_changes(self):
        from core.models import AuditLog
        self.client.post("/api/v1/products/", {"sku": "P-90", "name": "Tea", "price": "1.00", "stock_qty": 3})
        self.assertTrue(AuditLog.objects.filter(model="Product", action="create").exists())
        self.assertGreaterEqual(self.client.get("/api/v1/audit-log/").status_code, 200)
