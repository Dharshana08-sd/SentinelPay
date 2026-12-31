USE sentinelpay;
-- 1 SELECT, ORDER BY
SELECT full_name, city FROM customers ORDER BY full_name;
-- 2 INSERT, 3 UPDATE, 4 DELETE (rolled back so demo data stays unchanged)
START TRANSACTION;
INSERT INTO customers(full_name,email,phone,city) VALUES('Temp User','temp@example.com','9111111111','Erode');
UPDATE customers SET city='Trichy' WHERE email='temp@example.com';
DELETE FROM customers WHERE email='temp@example.com';
ROLLBACK;
-- 5 INNER JOIN
SELECT c.full_name, a.account_no, a.balance FROM customers c INNER JOIN accounts a ON a.customer_id=c.customer_id;
-- 6 LEFT JOIN
SELECT c.full_name, COUNT(a.account_id) AS accounts FROM customers c LEFT JOIN accounts a ON a.customer_id=c.customer_id GROUP BY c.customer_id, c.full_name;
-- 7 RIGHT JOIN
SELECT r.rule_name, COUNT(f.alert_id) AS alerts FROM fraud_alerts f RIGHT JOIN fraud_rules r ON r.rule_code=f.rule_code GROUP BY r.rule_code, r.rule_name;
-- 8 GROUP BY with aggregates
SELECT type_code, COUNT(*) AS n, SUM(amount) AS total, AVG(amount) AS average, MIN(amount) AS smallest, MAX(amount) AS largest FROM transactions GROUP BY type_code;
-- 9 HAVING
SELECT customer, SUM(amount) AS total FROM v_transaction_summary GROUP BY customer_id, customer HAVING SUM(amount)>100000;
-- 10 Subquery
SELECT * FROM transactions WHERE amount > (SELECT AVG(amount) FROM transactions);
-- 11 Correlated subquery
SELECT c.full_name FROM customers c WHERE EXISTS (SELECT 1 FROM accounts a JOIN v_fraud_monitoring f ON f.account_no=a.account_no WHERE a.customer_id=c.customer_id);
-- 12 NOT IN subquery
SELECT account_no FROM accounts WHERE account_id NOT IN (SELECT from_account_id FROM transactions WHERE from_account_id IS NOT NULL);
-- 13 Date function
SELECT DATE_FORMAT(created_at,'%Y-%m') AS mth, SUM(amount) AS total FROM transactions WHERE status='SUCCESS' GROUP BY DATE_FORMAT(created_at,'%Y-%m') ORDER BY mth;
-- 14 Date interval
SELECT * FROM transactions WHERE created_at >= CURDATE() - INTERVAL 30 DAY ORDER BY created_at DESC;
-- 15 CASE
SELECT transaction_id, amount, CASE WHEN amount>=100000 THEN 'HIGH' WHEN amount>=25000 THEN 'MEDIUM' ELSE 'LOW' END AS band FROM transactions;
-- 16 CTE
WITH totals AS (SELECT customer, SUM(amount) AS total FROM v_transaction_summary WHERE status='SUCCESS' GROUP BY customer_id, customer)
SELECT * FROM totals WHERE total >= (SELECT AVG(total) FROM totals);
-- 17 Window: ranking
SELECT account_no, balance, RANK() OVER (ORDER BY balance DESC) AS rnk FROM accounts;
-- 18 Window: running total
SELECT transaction_id, to_account_id, amount, SUM(amount) OVER (PARTITION BY to_account_id ORDER BY transaction_id) AS running_total FROM transactions WHERE type_code='DEPOSIT' AND status='SUCCESS';
-- 19 View
SELECT risk, alert_status, COUNT(*) AS n FROM v_fraud_monitoring GROUP BY risk, alert_status;
-- 20 Conditional aggregation
SELECT DATE(created_at) AS txn_day, SUM(CASE WHEN type_code='DEPOSIT' THEN amount ELSE 0 END) AS deposits, SUM(CASE WHEN type_code='WITHDRAWAL' THEN amount ELSE 0 END) AS withdrawals FROM transactions WHERE status='SUCCESS' GROUP BY DATE(created_at);
