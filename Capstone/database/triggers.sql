-- =====================================================================
-- Phase 2 - Triggers (business-rule enforcement inside MySQL)
-- Every trigger uses SIGNAL SQLSTATE '45000' with a readable message so
-- the Flask layer can display the real reason to the user.
-- =====================================================================

USE payroll_attendance_db;

DELIMITER $$

-- ---------------------------------------------------------------------
-- 1. Reject negative / zero salary values (insert and update).
--    CHECK constraints also exist; triggers provide friendlier errors.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_salary_before_insert
BEFORE INSERT ON Salary FOR EACH ROW
BEGIN
    IF NEW.basic_salary IS NULL OR NEW.basic_salary <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Basic salary must be greater than zero';
    END IF;
    IF NEW.allowances IS NULL OR NEW.allowances < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Allowances cannot be negative';
    END IF;
    IF NEW.deductions IS NULL OR NEW.deductions < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Deductions cannot be negative';
    END IF;
    IF NEW.effective_to IS NOT NULL AND NEW.effective_to < NEW.effective_from THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Salary effective_to must not precede effective_from';
    END IF;
END$$

CREATE TRIGGER trg_salary_before_update
BEFORE UPDATE ON Salary FOR EACH ROW
BEGIN
    IF NEW.basic_salary IS NULL OR NEW.basic_salary <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Basic salary must be greater than zero';
    END IF;
    IF NEW.allowances IS NULL OR NEW.allowances < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Allowances cannot be negative';
    END IF;
    IF NEW.deductions IS NULL OR NEW.deductions < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Deductions cannot be negative';
    END IF;
    IF NEW.effective_to IS NOT NULL AND NEW.effective_to < NEW.effective_from THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Salary effective_to must not precede effective_from';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 2-4. Attendance validation:
--      * no future dates
--      * no duplicate (employee, date)
--      * check-out not earlier than check-in
--      * Present/HalfDay require a check-in; Absent/Leave must not have
--        attendance times recorded
--      * late_minutes within 0..1440
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_attendance_before_insert
BEFORE INSERT ON Attendance FOR EACH ROW
BEGIN
    DECLARE v_count INT DEFAULT 0;

    IF NEW.attendance_date IS NULL OR NEW.attendance_date > CURDATE() THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Attendance date must be today or earlier';
    END IF;

    SELECT COUNT(*) INTO v_count
      FROM Attendance
     WHERE employee_id = NEW.employee_id AND attendance_date = NEW.attendance_date;
    IF v_count > 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Duplicate attendance entry for this employee and date';
    END IF;

    IF NEW.check_in IS NOT NULL AND NEW.check_out IS NOT NULL AND NEW.check_out < NEW.check_in THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Check-out time cannot be earlier than check-in time';
    END IF;

    IF NEW.status IN ('Present', 'HalfDay') AND NEW.check_in IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Present or HalfDay attendance requires a check-in time';
    END IF;

    IF NEW.status IN ('Absent', 'Leave') AND (NEW.check_in IS NOT NULL OR NEW.check_out IS NOT NULL) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Absent or Leave attendance cannot have check-in/check-out times';
    END IF;

    IF NEW.late_minutes IS NULL OR NEW.late_minutes < 0 OR NEW.late_minutes > 1440 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Late minutes must be between 0 and 1440';
    END IF;
END$$

CREATE TRIGGER trg_attendance_before_update
BEFORE UPDATE ON Attendance FOR EACH ROW
BEGIN
    DECLARE v_count INT DEFAULT 0;

    IF NEW.attendance_date IS NULL OR NEW.attendance_date > CURDATE() THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Attendance date must be today or earlier';
    END IF;

    SELECT COUNT(*) INTO v_count
      FROM Attendance
     WHERE employee_id = NEW.employee_id
       AND attendance_date = NEW.attendance_date
       AND attendance_id <> NEW.attendance_id;
    IF v_count > 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Duplicate attendance entry for this employee and date';
    END IF;

    IF NEW.check_in IS NOT NULL AND NEW.check_out IS NOT NULL AND NEW.check_out < NEW.check_in THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Check-out time cannot be earlier than check-in time';
    END IF;

    IF NEW.status IN ('Present', 'HalfDay') AND NEW.check_in IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Present or HalfDay attendance requires a check-in time';
    END IF;

    IF NEW.status IN ('Absent', 'Leave') AND (NEW.check_in IS NOT NULL OR NEW.check_out IS NOT NULL) THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Absent or Leave attendance cannot have check-in/check-out times';
    END IF;

    IF NEW.late_minutes IS NULL OR NEW.late_minutes < 0 OR NEW.late_minutes > 1440 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Late minutes must be between 0 and 1440';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 5. Leave date ranges must be valid and not absurdly far in the past.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_leave_before_insert
BEFORE INSERT ON `Leave` FOR EACH ROW
BEGIN
    IF NEW.start_date IS NULL OR NEW.end_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave start and end dates are required';
    END IF;
    IF NEW.end_date < NEW.start_date THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave end date cannot be before the start date';
    END IF;
    IF NEW.start_date < '2000-01-01' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave start date is outside the supported range';
    END IF;
    IF NEW.reason IS NULL OR CHAR_LENGTH(TRIM(NEW.reason)) = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A leave reason is required';
    END IF;
END$$

CREATE TRIGGER trg_leave_before_update
BEFORE UPDATE ON `Leave` FOR EACH ROW
BEGIN
    DECLARE v_overlap INT DEFAULT 0;

    IF NEW.start_date IS NULL OR NEW.end_date IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave start and end dates are required';
    END IF;
    IF NEW.end_date < NEW.start_date THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave end date cannot be before the start date';
    END IF;
    IF NEW.start_date < '2000-01-01' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Leave start date is outside the supported range';
    END IF;
    IF NEW.reason IS NULL OR CHAR_LENGTH(TRIM(NEW.reason)) = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'A leave reason is required';
    END IF;

    -- 6. No overlapping APPROVED leave for the same employee.
    IF NEW.leave_status = 'Approved' THEN
        SELECT COUNT(*) INTO v_overlap
          FROM `Leave`
         WHERE employee_id = NEW.employee_id
           AND leave_status = 'Approved'
           AND leave_id <> NEW.leave_id
           AND NOT (end_date < NEW.start_date OR start_date > NEW.end_date);
        IF v_overlap > 0 THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Overlapping approved leave already exists for this employee';
        END IF;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 7. Payroll validation: amounts consistent, period valid, salary record
--    belongs to the same employee.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_payroll_before_insert
BEFORE INSERT ON Payroll FOR EACH ROW
BEGIN
    DECLARE v_salary_employee INT;

    IF NEW.month < 1 OR NEW.month > 12 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payroll month must be 1-12';
    END IF;
    IF NEW.year < 2000 OR NEW.year > 2100 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payroll year is outside the supported range';
    END IF;
    IF NEW.gross_salary IS NULL OR NEW.gross_salary < 0
       OR NEW.tax_amount IS NULL OR NEW.tax_amount < 0
       OR NEW.total_deductions IS NULL OR NEW.total_deductions < 0
       OR NEW.net_salary IS NULL OR NEW.net_salary < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payroll amounts cannot be negative or NULL';
    END IF;
    IF ABS(ROUND(NEW.net_salary - (NEW.gross_salary - NEW.tax_amount - NEW.total_deductions), 2)) > 0.01 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Net salary does not match gross - tax - deductions';
    END IF;

    SELECT employee_id INTO v_salary_employee FROM Salary WHERE salary_id = NEW.salary_id;
    IF v_salary_employee IS NULL OR v_salary_employee <> NEW.employee_id THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Salary record does not belong to this employee';
    END IF;
END$$

CREATE TRIGGER trg_payroll_before_update
BEFORE UPDATE ON Payroll FOR EACH ROW
BEGIN
    IF NEW.gross_salary < 0 OR NEW.tax_amount < 0
       OR NEW.total_deductions < 0 OR NEW.net_salary < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Payroll amounts cannot be negative';
    END IF;
    IF ABS(ROUND(NEW.net_salary - (NEW.gross_salary - NEW.tax_amount - NEW.total_deductions), 2)) > 0.01 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Net salary does not match gross - tax - deductions';
    END IF;
END$$

DELIMITER ;
