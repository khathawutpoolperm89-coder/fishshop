import os
import unittest

os.environ.update(ADMIN_PASSWORD="test-password", SECRET_KEY="k" * 32,
                  SUPABASE_URL="", SUPABASE_SERVICE_ROLE_KEY="", NOTIFY_WEBHOOK_URL="", VERCEL="")

from fastapi.testclient import TestClient

from api import index

ORDER = {"customer_name": "ทดสอบ", "phone": "0812345678", "address": "99/9 ซอยตัวอย่าง กรุงเทพฯ"}


class ApiTest(unittest.TestCase):
    def setUp(self):
        index._store = index.MemoryStore()
        self.client = TestClient(index.app)

    def order(self, *items):
        return self.client.post("/api/orders", json={**ORDER, "items": [
            {"product_id": p, "qty": q} for p, q in items]})

    def auth(self):
        token = self.client.post("/api/admin/login", json={"password": "test-password"}).json()["token"]
        return {"Authorization": f"Bearer {token}"}

    def stock(self, pid):
        return next(p for p in self.client.get("/api/products").json() if p["id"] == pid)["stock"]

    def test_order_total_and_stock(self):
        res = self.order((1, 2), (3, 1))
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["total"], 400)
        self.assertEqual(self.stock(1), 38)

    def test_out_of_stock_changes_nothing(self):
        self.assertEqual(self.order((1, 1), (5, 13)).status_code, 409)
        self.assertEqual(self.stock(1), 40)

    def test_duplicate_lines_are_combined(self):
        self.assertEqual(self.order((5, 7), (5, 7)).status_code, 409)

    def test_bad_input(self):
        self.assertEqual(self.order((1, 0)).status_code, 422)

    def test_admin_requires_token(self):
        self.assertEqual(self.client.get("/api/admin/orders").status_code, 401)
        bad = {"Authorization": "Bearer 9999999999.abc"}
        self.assertEqual(self.client.get("/api/admin/orders", headers=bad).status_code, 401)

    def test_cancel_restocks_once(self):
        oid, head = self.order((1, 5)).json()["id"], self.auth()
        url = f"/api/admin/orders/{oid}"
        self.assertEqual(self.client.put(url, json={"status": "cancelled"}, headers=head).status_code, 200)
        self.assertEqual(self.client.put(url, json={"status": "cancelled"}, headers=head).status_code, 409)
        self.assertEqual(self.stock(1), 40)

    def test_upload_checks_content(self):
        head = self.auth()
        fake = {"file": ("a.png", b"<svg/>", "image/png")}
        self.assertEqual(self.client.post("/api/admin/upload", files=fake, headers=head).status_code, 415)
        real = {"file": ("a.png", b"\x89PNG\r\n\x1a\n0000", "image/png")}
        self.assertEqual(self.client.post("/api/admin/upload", files=real, headers=head).status_code, 200)


if __name__ == "__main__":
    unittest.main()
