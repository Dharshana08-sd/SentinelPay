DROP DATABASE IF EXISTS sentinelpay;  -- WARNING: resets the project database
CREATE DATABASE sentinelpay CHARACTER SET utf8mb4;
USE sentinelpay;
CREATE TABLE admins(admin_id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(40) NOT NULL UNIQUE,
 password_hash VARCHAR(255) NOT NULL, created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE customers(customer_id INT AUTO_INCREMENT PRIMARY KEY, full_name VARCHAR(100) NOT NULL,
 email VARCHAR(120) NOT NULL UNIQUE, phone VARCHAR(15) NOT NULL UNIQUE, city VARCHAR(60) NOT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, CHECK (CHAR_LENGTH(phone)>=10));
CREATE TABLE accounts(account_id INT AUTO_INCREMENT PRIMARY KEY, account_no VARCHAR(16) NOT NULL UNIQUE,
 customer_id INT NOT NULL, account_type VARCHAR(10) NOT NULL DEFAULT 'SAVINGS',
 balance DECIMAL(14,2) NOT NULL DEFAULT 0, daily_limit DECIMAL(14,2) NOT NULL DEFAULT 200000,
 status VARCHAR(8) NOT NULL DEFAULT 'ACTIVE', opened_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(customer_id) REFERENCES customers(customer_id),
 CHECK (balance>=0), CHECK (daily_limit>0),
 CHECK (account_type IN('SAVINGS','CURRENT')), CHECK (status IN('ACTIVE','INACTIVE')));
CREATE TABLE transaction_types(type_code VARCHAR(10) PRIMARY KEY, description VARCHAR(60) NOT NULL);
CREATE TABLE transactions(transaction_id INT AUTO_INCREMENT PRIMARY KEY, type_code VARCHAR(10) NOT NULL,
 from_account_id INT NULL, to_account_id INT NULL, amount DECIMAL(14,2) NOT NULL,
 status VARCHAR(8) NOT NULL DEFAULT 'SUCCESS', remarks VARCHAR(150), admin_id INT NULL,
 created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
 FOREIGN KEY(type_code) REFERENCES transaction_types(type_code),
 FOREIGN KEY(from_account_id) REFERENCES accounts(account_id),
 FOREIGN KEY(to_account_id) REFERENCES accounts(account_id),
 FOREIGN KEY(admin_id) REFERENCES admins(admin_id),
 CHECK (amount>0), CHECK (status IN('SUCCESS','FAILED')),
 CHECK (from_account_id IS NOT NULL OR to_account_id IS NOT NULL), INDEX(created_at));
CREATE TABLE fraud_rules(rule_code VARCHAR(12) PRIMARY KEY, rule_name VARCHAR(80) NOT NULL,
 risk VARCHAR(6) NOT NULL, threshold DECIMAL(14,2) NOT NULL, window_minutes INT NOT NULL DEFAULT 0,
 is_active BOOLEAN NOT NULL DEFAULT TRUE, CHECK (risk IN('LOW','MEDIUM','HIGH')));
CREATE TABLE fraud_alerts(alert_id INT AUTO_INCREMENT PRIMARY KEY, transaction_id INT NOT NULL,
 rule_code VARCHAR(12) NOT NULL, status VARCHAR(10) NOT NULL DEFAULT 'OPEN',
 detected_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, UNIQUE(transaction_id,rule_code),
 FOREIGN KEY(transaction_id) REFERENCES transactions(transaction_id),
 FOREIGN KEY(rule_code) REFERENCES fraud_rules(rule_code),
 CHECK (status IN('OPEN','REVIEWING','CLEARED','CONFIRMED')));
CREATE TABLE audit_logs(log_id INT AUTO_INCREMENT PRIMARY KEY, admin_id INT NULL, action VARCHAR(200) NOT NULL,
 logged_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(admin_id) REFERENCES admins(admin_id));
INSERT INTO transaction_types VALUES('DEPOSIT','Money in'),('WITHDRAWAL','Money out'),('TRANSFER','Between accounts');
INSERT INTO fraud_rules(rule_code,rule_name,risk,threshold,window_minutes) VALUES
('HIGH_VALUE','Unusually high-value transaction','HIGH',100000,0),
('VELOCITY','Many transactions in a short period','MEDIUM',4,10),
('FAILED','Repeated failed transactions','MEDIUM',3,60),
('LIMIT','Daily outgoing limit exceeded','HIGH',1,0),
('UNUSUAL','Amount far above this account''s average','LOW',5,0);
