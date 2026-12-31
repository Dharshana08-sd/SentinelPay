# SentinelPay: design notes
## Problem statement
Banks must keep balances consistent while spotting unusual activity. SentinelPay manages customers, accounts and transactions, and flags patterns with explainable SQL rules (academic simulation).
## Objectives and requirements
Admin login; customer and account management; atomic deposit, withdrawal and transfer; rule-based alerts with review status; dashboard, reports and CSV export. Needs Python 3.10+, MySQL 8, a modern browser.
## ER diagram
```mermaid
erDiagram
 customers ||--o{ accounts : owns
 accounts ||--o{ transactions : "from / to"
 transaction_types ||--o{ transactions : classifies
 transactions ||--o{ fraud_alerts : raises
 fraud_rules ||--o{ fraud_alerts : explains
 admins ||--o{ transactions : records
 admins ||--o{ audit_logs : performs
```
## Relational schema (3NF)
- admins(**admin_id**, username, password_hash, created_at)
- customers(**customer_id**, full_name, email, phone, city, created_at)
- accounts(**account_id**, account_no, *customer_id*, account_type, balance, daily_limit, status, opened_at)
- transaction_types(**type_code**, description)
- transactions(**transaction_id**, *type_code*, *from_account_id*, *to_account_id*, amount, status, remarks, *admin_id*, created_at)
- fraud_rules(**rule_code**, rule_name, risk, threshold, window_minutes, is_active)
- fraud_alerts(**alert_id**, *transaction_id*, *rule_code*, status, detected_at)
- audit_logs(**log_id**, *admin_id*, action, logged_at)

`balance` is derived from the ledger but stored for fast validation; only the trigger changes it.
## Transaction handling
`sp_process_transaction` uses START TRANSACTION, locks account rows, validates, inserts, and COMMITs. The trigger updates balances. Any SQL error runs ROLLBACK. Business failures (e.g. insufficient balance) are saved as FAILED without moving money.
