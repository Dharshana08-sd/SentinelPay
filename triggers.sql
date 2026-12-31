USE sentinelpay;
DROP TRIGGER IF EXISTS trg_apply_balance;
DROP TRIGGER IF EXISTS trg_flag_suspicious;
DELIMITER $$
CREATE TRIGGER trg_apply_balance AFTER INSERT ON transactions FOR EACH ROW
BEGIN
 IF NEW.status='SUCCESS' THEN
  UPDATE accounts SET balance=balance-NEW.amount WHERE account_id=NEW.from_account_id;
  UPDATE accounts SET balance=balance+NEW.amount WHERE account_id=NEW.to_account_id;
 END IF;
 INSERT INTO audit_logs(admin_id,action) VALUES(NEW.admin_id,
  CONCAT(NEW.type_code,' #',NEW.transaction_id,' ',NEW.status,' amount ',NEW.amount));
END$$
CREATE TRIGGER trg_flag_suspicious AFTER INSERT ON transactions FOR EACH ROW FOLLOWS trg_apply_balance
BEGIN
 CALL sp_detect_suspicious(NEW.transaction_id);
END$$
DELIMITER ;
