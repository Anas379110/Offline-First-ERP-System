from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from core.models import AuditLog


def make_user():
    return get_user_model().objects.create_user(username="tester", password="pass-1234", is_staff=True)


class CoreApiTests(TestCase):
    def test_health(self):
        response = APIClient().get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")
        self.assertEqual(response.json()["service"], "offline-erp-api")

    def test_token_auth_and_throttle_scope(self):
        make_user()
        client = APIClient()
        bad = client.post("/api/v1/auth/token/", {"username": "tester", "password": "wrong"})
        self.assertEqual(bad.status_code, 401)
        ok = client.post("/api/v1/auth/token/", {"username": "tester", "password": "pass-1234"})
        self.assertEqual(ok.status_code, 200)
        self.assertIn("access", ok.data)

    def test_audit_log_requires_auth(self):
        self.assertEqual(APIClient().get("/api/v1/audit-log/").status_code, 401)

    def test_audit_log_lists_entries(self):
        user = make_user()
        AuditLog.objects.create(user=user, action="create", model="Submission", object_id="1", summary="seed")
        client = APIClient()
        token = client.post("/api/v1/auth/token/", {"username": "tester", "password": "pass-1234"}).data["access"]
        client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = client.get("/api/v1/audit-log/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"][0]["model"], "Submission")
