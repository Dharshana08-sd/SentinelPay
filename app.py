import csv, io, os, re, secrets
from decimal import Decimal, InvalidOperation
from flask import Flask, Response, abort, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error, IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash
from database import query, process_transaction

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

REPORTS = {
 "transactions": ("All transactions", "SELECT * FROM v_transaction_summary ORDER BY created_at DESC"),
 "daily": ("Daily summary", "SELECT DATE(created_at) AS day, COUNT(*) AS transactions, SUM(amount) AS amount FROM transactions WHERE status='SUCCESS' GROUP BY DATE(created_at) ORDER BY day DESC"),
 "monthly": ("Monthly summary", "SELECT DATE_FORMAT(created_at,'%Y-%m') AS month, type_code, COUNT(*) AS transactions, SUM(amount) AS amount FROM transactions WHERE status='SUCCESS' GROUP BY DATE_FORMAT(created_at,'%Y-%m'), type_code ORDER BY month, type_code"),
 "customers": ("Customer activity", "SELECT customer_id, customer, COUNT(*) AS transactions, SUM(CASE WHEN status='SUCCESS' THEN amount ELSE 0 END) AS successful_amount FROM v_transaction_summary GROUP BY customer_id, customer"),
 "cash": ("Deposits and withdrawals", "SELECT * FROM v_transaction_summary WHERE type_code IN('DEPOSIT','WITHDRAWAL') ORDER BY created_at DESC"),
 "suspicious": ("Suspicious transactions", "SELECT * FROM v_transaction_summary WHERE transaction_id IN(SELECT transaction_id FROM fraud_alerts) ORDER BY created_at DESC"),
 "alerts": ("Fraud alerts", "SELECT * FROM v_fraud_monitoring ORDER BY detected_at DESC"),
}

def log(action):
    query("INSERT INTO audit_logs(admin_id,action) VALUES(%s,%s)", (session.get("admin_id"), action[:200]))

def ensure_admin():
    if not query("SELECT 1 FROM admins LIMIT 1"):
        query("INSERT INTO admins(username,password_hash) VALUES(%s,%s)", ("admin", generate_password_hash("Admin@123")))

@app.before_request
def guard():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400, "Form expired. Reload the page and try again.")
    if request.endpoint not in ("login", "static") and "admin_id" not in session:
        return redirect(url_for("login"))

@app.errorhandler(Error)
def db_error(e):
    app.logger.error("Database error: %s", e)
    return render_template("base.html", failure="The database could not complete that request. Check that MySQL is running, .env is correct and all SQL scripts were imported."), 500

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        ensure_admin()
        row = query("SELECT * FROM admins WHERE username=%s", (request.form["username"],))
        if row and check_password_hash(row[0]["password_hash"], request.form["password"]):
            session.clear()
            session["admin_id"] = row[0]["admin_id"]
            return redirect(url_for("dashboard"))
        flash("Wrong username or password.", "error")
    return render_template("login.html")

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
def dashboard():
    s = query("""SELECT (SELECT COUNT(*) FROM customers) AS c, (SELECT COUNT(*) FROM accounts) AS a,
      COUNT(*) AS t, COALESCE(SUM(CASE WHEN status='SUCCESS' THEN amount END),0) AS v,
      COALESCE(SUM(status='SUCCESS'),0) AS ok, COALESCE(SUM(status='FAILED'),0) AS bad,
      (SELECT COUNT(DISTINCT transaction_id) FROM fraud_alerts) AS sus,
      (SELECT COUNT(*) FROM fraud_alerts) AS al FROM transactions""")[0]
    cards = zip(["Customers","Bank accounts","Transactions","Successful amount (₹)","Successful","Failed","Suspicious transactions","Fraud alerts"], s.values())
    def series(sql):
        r = query(sql)
        return {"labels": [str(x["k"]) for x in r], "data": [float(x["v"]) for x in r]}
    charts = {
      "monthly": series("SELECT DATE_FORMAT(created_at,'%Y-%m') AS k, COUNT(*) AS v FROM transactions GROUP BY DATE_FORMAT(created_at,'%Y-%m') ORDER BY k"),
      "split": series("SELECT type_code AS k, SUM(amount) AS v FROM transactions WHERE status='SUCCESS' AND type_code<>'TRANSFER' GROUP BY type_code"),
      "trend": series("SELECT DATE(created_at) AS k, SUM(amount) AS v FROM transactions WHERE status='SUCCESS' GROUP BY DATE(created_at) ORDER BY k"),
      "risk": series("SELECT risk AS k, COUNT(*) AS v FROM v_fraud_monitoring GROUP BY risk")}
    return render_template("dashboard.html", cards=cards, charts=charts,
      recent=query("SELECT transaction_id,created_at,type_code,amount,status,customer FROM v_transaction_summary ORDER BY created_at DESC LIMIT 8"),
      alerts=query("SELECT transaction_id,account_no,amount,risk,reason,alert_status FROM v_fraud_monitoring ORDER BY detected_at DESC LIMIT 6"))

def customer_values():
    v = [request.form.get(k, "").strip() for k in ("full_name", "email", "phone", "city")]
    if not all(v) or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v[1]) or not re.fullmatch(r"\d{10}", v[2]):
        return None
    return v

@app.route("/customers", methods=["GET", "POST"])
def customers():
    if request.method == "POST":
        act, cid = request.form["action"], request.form.get("id")
        try:
            if act == "delete":
                query("DELETE FROM customers WHERE customer_id=%s", (cid,))
            else:
                v = customer_values()
                if not v:
                    flash("Fill every field, with a valid email and a 10-digit phone.", "error")
                    return redirect(url_for("customers"))
                if act == "add":
                    query("INSERT INTO customers(full_name,email,phone,city) VALUES(%s,%s,%s,%s)", v)
                else:
                    query("UPDATE customers SET full_name=%s,email=%s,phone=%s,city=%s WHERE customer_id=%s", v + [cid])
            log(f"Customer {act} {cid or ''}")
            flash("Customer " + {"add": "added", "edit": "updated", "delete": "deleted"}.get(act, "saved") + ".", "ok")
        except IntegrityError:
            flash("Cannot delete a customer who has accounts." if act == "delete" else "That email or phone is already used.", "error")
        return redirect(url_for("customers"))
    q = f"%{request.args.get('q','')}%"
    rows = query("SELECT * FROM customers WHERE full_name LIKE %s OR email LIKE %s OR phone LIKE %s OR city LIKE %s ORDER BY customer_id DESC", (q,)*4)
    return render_template("customers.html", rows=rows)

@app.route("/customers/<int:cid>")
def customer(cid):
    c = query("SELECT * FROM customers WHERE customer_id=%s", (cid,)) or abort(404)
    return render_template("detail.html", title=c[0]["full_name"], info=c[0],
      sections={"Accounts": query("SELECT account_no,account_type,balance,status FROM accounts WHERE customer_id=%s", (cid,)),
                "Transactions": query("SELECT * FROM v_transaction_summary WHERE customer_id=%s ORDER BY created_at DESC", (cid,))})

@app.route("/accounts", methods=["GET", "POST"])
def accounts():
    if request.method == "POST":
        f = request.form
        try:
            limit = Decimal(f["daily_limit"])
            if not limit.is_finite() or limit <= 0 or f["account_type"] not in ("SAVINGS", "CURRENT"):
                raise InvalidOperation
            if f["action"] == "add":
                no = "SP" + str(secrets.randbelow(10**10)).zfill(10)
                query("INSERT INTO accounts(account_no,customer_id,account_type,daily_limit) VALUES(%s,%s,%s,%s)", (no, f["customer_id"], f["account_type"], limit))
                msg = f"Account {no} created."
            else:
                if f["status"] not in ("ACTIVE", "INACTIVE"):
                    raise InvalidOperation
                query("UPDATE accounts SET account_type=%s,daily_limit=%s,status=%s WHERE account_id=%s", (f["account_type"], limit, f["status"], f["id"]))
                msg = "Account updated."
            log(msg)
            flash(msg, "ok")
        except (InvalidOperation, Error):
            flash("Account not saved. Check the customer and daily limit.", "error")
        return redirect(url_for("accounts"))
    q = f"%{request.args.get('q','')}%"
    return render_template("accounts.html",
      rows=query("SELECT a.*, c.full_name FROM accounts a JOIN customers c USING(customer_id) WHERE a.account_no LIKE %s OR c.full_name LIKE %s ORDER BY a.account_id DESC", (q, q)),
      customers=query("SELECT customer_id,full_name FROM customers ORDER BY full_name"))

def filtered():
    sql, p = "SELECT * FROM v_transaction_summary WHERE 1=1", []
    for key, clause in (("type", "type_code=%s"), ("status", "status=%s"), ("from", "DATE(created_at)>=%s"), ("to", "DATE(created_at)<=%s")):
        if request.args.get(key):
            sql += " AND " + clause
            p.append(request.args[key])
    if request.args.get("q"):
        sql += " AND CONCAT_WS(' ',transaction_id,customer,from_account,to_account,remarks) LIKE %s"
        p.append(f"%{request.args['q']}%")
    return query(sql + " ORDER BY created_at DESC, transaction_id DESC", p)

@app.route("/transactions", methods=["GET", "POST"])
def transactions():
    if request.method == "POST":
        f = request.form
        try:
            amt = Decimal(f["amount"])
            if not amt.is_finite() or not 0 < amt < Decimal("1000000000") or amt.as_tuple().exponent < -2:
                raise InvalidOperation
            tid, status, msg = process_transaction(f["type"], f.get("src") or None, f.get("dst") or None, amt, f.get("remarks", "")[:150], session["admin_id"])
            flash(msg + (f" (#{tid})" if tid else ""), "ok" if status == "SUCCESS" else "error")
        except InvalidOperation:
            flash("Enter a positive amount with at most 2 decimals.", "error")
        except Error:
            flash("Transaction failed and was rolled back.", "error")
        return redirect(url_for("transactions"))
    return render_template("transactions.html", rows=filtered(), accounts=query("SELECT account_no, balance, status FROM accounts ORDER BY account_no"))

@app.route("/fraud", methods=["GET", "POST"])
def fraud():
    if request.method == "POST":
        if request.form["action"] == "scan":
            query("CALL sp_detect_suspicious(NULL)")
            flash("Scan complete.", "ok")
        elif request.form.get("status") in ("OPEN", "REVIEWING", "CLEARED", "CONFIRMED"):
            query("UPDATE fraud_alerts SET status=%s WHERE alert_id=%s", (request.form["status"], request.form["id"]))
            log(f"Alert {request.form['id']} set to {request.form['status']}")
            flash("Alert updated.", "ok")
        return redirect(url_for("fraud"))
    st = request.args.get("status", "")
    return render_template("fraud.html", rows=query("SELECT * FROM v_fraud_monitoring WHERE %s='' OR alert_status=%s ORDER BY detected_at DESC", (st, st)))

@app.route("/reports")
def reports():
    key = request.args.get("r", "daily")
    if key not in REPORTS: abort(404)
    return render_template("reports.html", reports=REPORTS, key=key, rows=query(REPORTS[key][1]))

@app.route("/export/<key>")
def export(key):
    if key != "history" and key not in REPORTS: abort(404)
    rows = filtered() if key == "history" else query(REPORTS[key][1])
    out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, rows[0].keys())
        w.writeheader()
        for r in rows:  # neutralise spreadsheet formulas
            w.writerow({k: "'" + v if isinstance(v, str) and v[:1] in "=+-@" else v for k, v in r.items()})
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={key}.csv"})

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
