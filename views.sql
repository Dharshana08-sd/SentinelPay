USE sentinelpay;
CREATE OR REPLACE VIEW v_transaction_summary AS
SELECT t.transaction_id, t.created_at, t.type_code, t.amount, t.status, t.remarks,
 f.account_no AS from_account, d.account_no AS to_account, c.customer_id, c.full_name AS customer
FROM transactions t
LEFT JOIN accounts f ON f.account_id=t.from_account_id
LEFT JOIN accounts d ON d.account_id=t.to_account_id
JOIN customers c ON c.customer_id=COALESCE(f.customer_id,d.customer_id);
CREATE OR REPLACE VIEW v_fraud_monitoring AS
SELECT a.alert_id, a.transaction_id, COALESCE(s.from_account,s.to_account) AS account_no, s.customer,
 s.amount, r.risk, r.rule_name AS reason, a.status AS alert_status, a.detected_at
FROM fraud_alerts a JOIN fraud_rules r ON r.rule_code=a.rule_code
JOIN v_transaction_summary s ON s.transaction_id=a.transaction_id;
