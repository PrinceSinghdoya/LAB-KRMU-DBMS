-- =====================================================================
-- Phase 2 - Stored procedures
-- Transactions: sp_CalculatePayroll is deliberately called inside a
-- transaction owned by its caller (Flask service or sp_GenerateMonthly-
-- Payroll). MySQL does not support nested transactions, so this design
-- guarantees one COMMIT / ROLLBACK boundary for a whole payroll run.
-- =====================================================================

USE payroll_attendance_db;

DROP PROCEDURE IF EXISTS sp_CalculatePayroll;
DROP PROCEDURE IF EXISTS sp_GenerateMonthlyPayroll;
DROP PROCEDURE IF EXISTS sp_ApproveLeave;
DROP PROCEDURE IF EXISTS sp_RejectLeave;

DELIMITER $$

-- ---------------------------------------------------------------------
-- Calculate payroll for ONE employee and ONE month.
-- OUT p_payroll_id: new payroll id, or NULL when duplicate / error.
-- OUT p_message:   human readable result.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_CalculatePayroll(
    IN  p_employee_id INT,
    IN  p_month       INT,
    IN  p_year        INT,
    OUT p_payroll_id  INT,
    OUT p_message     VARCHAR(255)
)
proc_calc: BEGIN
    DECLARE v_status       VARCHAR(20);
    DECLARE v_salary_id    INT;
    DECLARE v_basic        DECIMAL(12,2);
    DECLARE v_allowances   DECIMAL(12,2);
    DECLARE v_deductions   DECIMAL(12,2);
    DECLARE v_gross        DECIMAL(12,2);
    DECLARE v_tax          DECIMAL(12,2);
    DECLARE v_net          DECIMAL(12,2);
    DECLARE v_duplicate    INT DEFAULT 0;
    DECLARE v_first_day    DATE;
    DECLARE v_error_text   VARCHAR(255);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error_text = MESSAGE_TEXT;
        SET p_payroll_id = NULL;
        SET p_message = CONCAT('Payroll generation failed: ', v_error_text);
        RESIGNAL;
    END;

    SET p_payroll_id = NULL;
    SET p_message = '';

    -- 1. Input validation -------------------------------------------------
    IF p_employee_id IS NULL OR p_month IS NULL OR p_year IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Employee, month and year are required';
    END IF;
    IF p_month < 1 OR p_month > 12 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Month must be between 1 and 12';
    END IF;
    IF p_year < 2000 OR p_year > 2100 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Year is outside the supported range';
    END IF;

    -- 2. Employee eligibility --------------------------------------------
    SELECT employment_status INTO v_status
      FROM Employee WHERE employee_id = p_employee_id;
    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Employee does not exist';
    END IF;
    IF v_status <> 'Active' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Employee is inactive and not eligible for payroll';
    END IF;

    -- 3. Duplicate protection --------------------------------------------
    SELECT COUNT(*) INTO v_duplicate
      FROM Payroll
     WHERE employee_id = p_employee_id AND year = p_year AND month = p_month;
    IF v_duplicate > 0 THEN
        SET p_message = CONCAT('Payroll already generated for employee ', p_employee_id,
                               ' in ', p_month, '/', p_year);
        LEAVE proc_calc;
    END IF;

    -- 4. Salary structure effective in the selected month ----------------
    SET v_first_day = STR_TO_DATE(CONCAT(p_year, '-', LPAD(p_month, 2, '0'), '-01'), '%Y-%m-%d');
    SELECT salary_id, basic_salary, allowances, deductions
      INTO v_salary_id, v_basic, v_allowances, v_deductions
      FROM Salary
     WHERE employee_id = p_employee_id
       AND effective_from <= v_first_day
       AND (effective_to IS NULL OR effective_to >= v_first_day)
     ORDER BY effective_from DESC
     LIMIT 1;
    IF v_salary_id IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'No active salary structure for the selected month';
    END IF;

    -- 5. Calculate and store ----------------------------------------------
    SET v_gross = fn_CalculateGrossSalary(v_basic, v_allowances);
    SET v_tax   = fn_CalculateTax(v_gross);
    SET v_net   = fn_CalculateNetSalary(v_gross, v_tax, v_deductions);

    INSERT INTO Payroll
        (employee_id, salary_id, month, year, gross_salary,
         tax_amount, total_deductions, net_salary, payment_status)
    VALUES
        (p_employee_id, v_salary_id, p_month, p_year, v_gross,
         v_tax, v_deductions, v_net, 'Pending');

    SET p_payroll_id = LAST_INSERT_ID();
    SET p_message = CONCAT('Payroll generated successfully for employee ', p_employee_id,
                           ' (', p_month, '/', p_year, ')');
END proc_calc$$

-- ---------------------------------------------------------------------
-- Generate payroll for all active employees of one month.
-- One transaction: a single failure rolls back every inserted row.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_GenerateMonthlyPayroll(
    IN  p_month INT,
    IN  p_year  INT,
    OUT p_generated_count INT,
    OUT p_skipped_count   INT,
    OUT p_message         VARCHAR(255)
)
BEGIN
    DECLARE v_done       INT DEFAULT 0;
    DECLARE v_employee_id INT;
    DECLARE v_new_id     INT;
    DECLARE v_msg        VARCHAR(255);

    DECLARE cur_employees CURSOR FOR
        SELECT employee_id FROM Employee
         WHERE employment_status = 'Active'
         ORDER BY employee_id;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_done = 1;
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        SET p_generated_count = 0;
        SET p_skipped_count = 0;
        SET p_message = 'Monthly payroll generation failed; all changes rolled back';
        RESIGNAL;
    END;

    SET p_generated_count = 0;
    SET p_skipped_count = 0;
    SET p_message = '';

    IF p_month < 1 OR p_month > 12 OR p_year < 2000 OR p_year > 2100 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid month or year';
    END IF;

    START TRANSACTION;

    OPEN cur_employees;
    emp_loop: LOOP
        FETCH cur_employees INTO v_employee_id;
        IF v_done = 1 THEN
            LEAVE emp_loop;
        END IF;

        CALL sp_CalculatePayroll(v_employee_id, p_month, p_year, v_new_id, v_msg);
        IF v_new_id IS NULL THEN
            SET p_skipped_count = p_skipped_count + 1;
        ELSE
            SET p_generated_count = p_generated_count + 1;
        END IF;
    END LOOP;
    CLOSE cur_employees;

    COMMIT;
    SET p_message = CONCAT('Payroll run complete: ', p_generated_count,
                           ' generated, ', p_skipped_count, ' skipped');
END$$

-- ---------------------------------------------------------------------
-- Approve a pending leave request (HR/Admin only at the application
-- layer; this procedure is the database-level business rule).
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_ApproveLeave(
    IN  p_leave_id   INT,
    IN  p_decided_by INT,
    OUT p_message    VARCHAR(255)
)
BEGIN
    DECLARE v_employee_id INT;
    DECLARE v_start       DATE;
    DECLARE v_end         DATE;
    DECLARE v_status      VARCHAR(20);
    DECLARE v_overlap     INT DEFAULT 0;
    DECLARE v_error_text  VARCHAR(255);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error_text = MESSAGE_TEXT;
        SET p_message = CONCAT('Approval failed: ', v_error_text);
        RESIGNAL;
    END;

    SET p_message = '';

    SELECT employee_id, start_date, end_date, leave_status
      INTO v_employee_id, v_start, v_end, v_status
      FROM `Leave` WHERE leave_id = p_leave_id;

    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave request does not exist';
    END IF;
    IF v_status <> 'Pending' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only pending leave requests can be approved';
    END IF;

    SELECT COUNT(*) INTO v_overlap
      FROM `Leave`
     WHERE employee_id = v_employee_id
       AND leave_status = 'Approved'
       AND NOT (end_date < v_start OR start_date > v_end);

    IF v_overlap > 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'An overlapping approved leave already exists for this employee';
    END IF;

    UPDATE `Leave`
       SET leave_status = 'Approved', decided_at = NOW(), decided_by = p_decided_by
     WHERE leave_id = p_leave_id;

    INSERT INTO Audit_Log (user_id, action, entity_type, entity_id, details)
    VALUES (p_decided_by, 'LEAVE_APPROVED', 'Leave', p_leave_id,
            CONCAT('Approved leave ', p_leave_id));

    SET p_message = CONCAT('Leave request ', p_leave_id, ' approved');
END$$

-- ---------------------------------------------------------------------
-- Reject a pending leave request.
-- ---------------------------------------------------------------------
CREATE PROCEDURE sp_RejectLeave(
    IN  p_leave_id   INT,
    IN  p_decided_by INT,
    OUT p_message    VARCHAR(255)
)
BEGIN
    DECLARE v_status     VARCHAR(20);
    DECLARE v_error_text VARCHAR(255);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error_text = MESSAGE_TEXT;
        SET p_message = CONCAT('Rejection failed: ', v_error_text);
        RESIGNAL;
    END;

    SET p_message = '';
    SELECT leave_status INTO v_status FROM `Leave` WHERE leave_id = p_leave_id;

    IF v_status IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave request does not exist';
    END IF;
    IF v_status <> 'Pending' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Only pending leave requests can be rejected';
    END IF;

    UPDATE `Leave`
       SET leave_status = 'Rejected', decided_at = NOW(), decided_by = p_decided_by
     WHERE leave_id = p_leave_id;

    INSERT INTO Audit_Log (user_id, action, entity_type, entity_id, details)
    VALUES (p_decided_by, 'LEAVE_REJECTED', 'Leave', p_leave_id,
            CONCAT('Rejected leave ', p_leave_id));

    SET p_message = CONCAT('Leave request ', p_leave_id, ' rejected');
END$$

DELIMITER ;
