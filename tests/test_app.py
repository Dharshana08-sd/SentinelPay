"""Run on freshly imported data: python -m unittest discover tests  (adds test rows)"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app, REPORTS
from database import query, process_transaction
from mysql.connector import Error

def one(sql, p=None): return list(query(sql, p)[0].values())[0]
def bal(n): return one("SELECT balance FROM accounts WHERE account_no=%s", (n,))
A, B = "SP1000000001", "SP1000000002"

class T(unittest.TestCase):
    def setUp(self):
        self.c = app.test_client()
        self.c.get("/login")
        self.post("/login", username="admin", password="Admin@123")
    def post(self, url, **d):
        with self.c.session_transaction() as s: d["csrf"] = s["csrf"]
        r = self.c.post(url, data=d, follow_redirects=True)
        self.assertEqual(r.status_code, 200)
        return r.get_data(as_text=True)
    def test_pages_and_csv(self):
        for u in ["/", "/customers", "/customers/1", "/accounts", "/transactions?q=Diya&status=SUCCESS", "/fraud", "/reports"]:
            self.assertEqual(self.c.get(u).status_code, 200, u)
        for k in [*REPORTS, "history"]:
            self.assertEqual(self.c.get("/export/" + k).status_code, 200, k)
        for k in REPORTS:
            self.assertEqual(self.c.get("/reports?r=" + k).status_code, 200, k)
    def test_login_required_and_logout(self):
        self.post("/logout")
        self.assertEqual(self.c.get("/").status_code, 302)
    def test_customer_and_account_crud(self):
        d = dict(full_name="Test One", email="t1@example.com", phone="9222222222", city="Erode")
        self.assertIn("Customer added", self.post("/customers", action="add", **d))
        self.assertIn("already used", self.post("/customers", action="add", **d))
        cid = one("SELECT customer_id FROM customers WHERE email='t1@example.com'")
        d["city"] = "Salem"
        self.assertIn("updated", self.post("/customers", action="edit", id=cid, **d))
        self.assertIn("deleted", self.post("/customers", action="delete", id=cid))
        self.assertIn("has accounts", self.post("/customers", action="delete", id=1))
        self.assertIn("created", self.post("/accounts", action="add", customer_id=1, account_type="SAVINGS", daily_limit="5000"))
        aid = one("SELECT MAX(account_id) FROM accounts")
        self.assertIn("updated", self.post("/accounts", action="edit", id=aid, account_type="CURRENT", daily_limit="9000", status="INACTIVE"))
    def test_money(self):
        a, b = bal(A), bal(B)
        self.post("/transactions", type="DEPOSIT", dst=A, amount="100")
        self.post("/transactions", type="WITHDRAWAL", src=A, amount="40")
        self.post("/transactions", type="TRANSFER", src=A, dst=B, amount="10")
        self.assertEqual((bal(A), bal(B)), (a + 50, b + 10))
        self.assertIn("Insufficient", self.post("/transactions", type="TRANSFER", src=A, dst=B, amount="99999999"))
        self.assertEqual(bal(A), a + 50)
    def test_rollback(self):
        before = (bal(A), one("SELECT COUNT(*) FROM transactions"))
        with self.assertRaises(Error):  # balance overflows inside the trigger
            process_transaction("DEPOSIT", None, A, "999999999999.99", "", None)
        self.assertEqual((bal(A), one("SELECT COUNT(*) FROM transactions")), before)
    def test_fraud(self):
        rules = {r["rule_code"] for r in query("SELECT DISTINCT rule_code FROM fraud_alerts")}
        self.assertEqual(rules, {"HIGH_VALUE", "VELOCITY", "FAILED", "LIMIT", "UNUSUAL"})
        n = one("SELECT COUNT(*) FROM fraud_alerts")
        self.post("/fraud", action="scan")
        self.assertEqual(one("SELECT COUNT(*) FROM fraud_alerts"), n)
        self.assertIn("Alert updated", self.post("/fraud", action="update", id=1, status="CLEARED"))

if __name__ == "__main__": unittest.main()
