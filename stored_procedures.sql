USE sentinelpay;
DROP PROCEDURE IF EXISTS sp_detect_suspicious;
DROP PROCEDURE IF EXISTS sp_process_transaction;
DELIMITER $$
-- p_txn NULL scans every transaction. UNIQUE key + INSERT IGNORE prevents duplicate alerts.
CREATE PROCEDURE sp_detect_suspicious(IN p_txn INT)
BEGIN
 INSERT IGNORE INTO fraud_alerts(transaction_id,rule_code,detected_at)
 SELECT t.transaction_id,r.rule_code,t.created_at
 FROM transactions t JOIN fraud_rules r ON r.is_active
 JOIN accounts a ON a.account_id=COALESCE(t.from_account_id,t.to_account_id)
 WHERE (p_txn IS NULL OR t.transaction_id=p_txn) AND (
  (r.rule_code='HIGH_VALUE' AND t.status='SUCCESS' AND t.amount>=r.threshold)
  OR (r.rule_code IN('VELOCITY','FAILED') AND (r.rule_code='VELOCITY' OR t.status='FAILED') AND
   (SELECT COUNT(*) FROM transactions x WHERE COALESCE(x.from_account_id,x.to_account_id)=a.account_id
     AND x.transaction_id<=t.transaction_id AND x.created_at>=t.created_at - INTERVAL r.window_minutes MINUTE
     AND (r.rule_code='VELOCITY' OR x.status='FAILED'))>=r.threshold)
  OR (r.rule_code='LIMIT' AND t.from_account_id IS NOT NULL AND
   (SELECT COALESCE(SUM(x.amount),0) FROM transactions x WHERE x.from_account_id=t.from_account_id
     AND x.transaction_id<=t.transaction_id AND DATE(x.created_at)=DATE(t.created_at)
     AND (x.status='SUCCESS' OR x.transaction_id=t.transaction_id))>a.daily_limit)
  OR (r.rule_code='UNUSUAL' AND t.status='SUCCESS' AND t.amount > r.threshold *
   (SELECT CASE WHEN COUNT(*)>=3 THEN AVG(x.amount) END FROM transactions x
     WHERE COALESCE(x.from_account_id,x.to_account_id)=a.account_id AND x.status='SUCCESS'
     AND x.transaction_id<t.transaction_id)));
END$$
-- Validates and records one transaction atomically. Balances are changed ONLY by trigger.
CREATE PROCEDURE sp_process_transaction(IN p_type VARCHAR(10), IN p_from VARCHAR(16), IN p_to VARCHAR(16),
 IN p_amount DECIMAL(14,2), IN p_note VARCHAR(150), IN p_admin INT,
 OUT p_id INT, OUT p_status VARCHAR(8), OUT p_msg VARCHAR(100))
BEGIN
 DECLARE v_from, v_to, v_locked INT DEFAULT NULL;
 DECLARE v_bal DECIMAL(14,2);
 DECLARE v_fs, v_ts VARCHAR(8);
 DECLARE EXIT HANDLER FOR SQLEXCEPTION BEGIN ROLLBACK; RESIGNAL; END;
 SET p_id=NULL, p_status='REJECTED', p_msg=NULL;
 START TRANSACTION;
 SELECT COUNT(*) INTO v_locked FROM accounts WHERE account_no IN(p_from,p_to) FOR UPDATE;
 IF p_type<>'DEPOSIT' THEN SELECT account_id,balance,status INTO v_from,v_bal,v_fs FROM accounts WHERE account_no=p_from; END IF;
 IF p_type<>'WITHDRAWAL' THEN SELECT account_id,status INTO v_to,v_ts FROM accounts WHERE account_no=p_to; END IF;
 IF p_type NOT IN('DEPOSIT','WITHDRAWAL','TRANSFER') THEN SET p_msg='Unknown transaction type';
 ELSEIF p_amount IS NULL OR p_amount<=0 THEN SET p_msg='Amount must be greater than zero';
 ELSEIF (p_type<>'DEPOSIT' AND v_from IS NULL) OR (p_type<>'WITHDRAWAL' AND v_to IS NULL) THEN SET p_msg='Account not found';
 ELSEIF p_type='TRANSFER' AND v_from=v_to THEN SET p_msg='Choose two different accounts';
 ELSE
  SET p_status='SUCCESS', p_msg='Transaction completed';
  IF v_fs='INACTIVE' OR v_ts='INACTIVE' THEN SET p_status='FAILED', p_msg='Account is inactive';
  ELSEIF v_from IS NOT NULL AND v_bal<p_amount THEN SET p_status='FAILED', p_msg='Insufficient balance';
  END IF;
  INSERT INTO transactions(type_code,from_account_id,to_account_id,amount,status,remarks,admin_id)
   VALUES(p_type,v_from,v_to,p_amount,p_status,p_note,p_admin);
  SET p_id=LAST_INSERT_ID();
 END IF;
 COMMIT;
END$$
DELIMITER ;
