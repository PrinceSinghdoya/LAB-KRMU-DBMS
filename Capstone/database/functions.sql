-- =====================================================================
-- Phase 2 - Stored functions
-- Tax calculation is an EDUCATIONAL EXAMPLE for a college DBMS project.
-- It is NOT real statutory tax advice and must not be used for payroll
-- compliance. All parameters live in Tax_Config so the rule is
-- configurable without changing the function body.
--
-- Example rule (monthly):
--   standard_deduction = gross * standard_deduction_percent / 100
--   taxable            = gross - standard_deduction - tax_free_limit
--   tax                = GREATEST(taxable, 0) * tax_rate_percent / 100
-- =====================================================================

USE payroll_attendance_db;

DROP FUNCTION IF EXISTS fn_CalculateGrossSalary;
DROP FUNCTION IF EXISTS fn_CalculateTax;
DROP FUNCTION IF EXISTS fn_CalculateNetSalary;

DELIMITER $$

-- Gross salary = basic + allowances.
CREATE FUNCTION fn_CalculateGrossSalary(
    p_basic DECIMAL(12,2),
    p_allowances DECIMAL(12,2)
)
RETURNS DECIMAL(12,2)
DETERMINISTIC
NO SQL
BEGIN
    IF p_basic IS NULL OR p_allowances IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Gross salary calculation received NULL values';
    END IF;
    IF p_basic < 0 OR p_allowances < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Gross salary calculation received negative values';
    END IF;
    RETURN ROUND(p_basic + p_allowances, 2);
END$$

-- Configurable educational tax calculation. Reads Tax_Config row 1.
CREATE FUNCTION fn_CalculateTax(p_gross DECIMAL(12,2))
RETURNS DECIMAL(12,2)
NOT DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_deduction_pct DECIMAL(5,2);
    DECLARE v_free_limit    DECIMAL(12,2);
    DECLARE v_rate_pct      DECIMAL(5,2);
    DECLARE v_taxable       DECIMAL(12,2);
    DECLARE v_tax           DECIMAL(12,2);

    IF p_gross IS NULL OR p_gross < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Tax calculation requires a non-negative gross salary';
    END IF;

    SELECT standard_deduction_percent, tax_free_limit, tax_rate_percent
      INTO v_deduction_pct, v_free_limit, v_rate_pct
      FROM Tax_Config
     WHERE config_id = 1;

    IF v_deduction_pct IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Tax_Config row 1 is missing';
    END IF;

    SET v_taxable = GREATEST(
        p_gross - ROUND(p_gross * v_deduction_pct / 100, 2) - v_free_limit, 0
    );
    SET v_tax = ROUND(v_taxable * v_rate_pct / 100, 2);
    RETURN v_tax;
END$$

-- Net salary = gross - tax - other deductions (never below zero).
CREATE FUNCTION fn_CalculateNetSalary(
    p_gross DECIMAL(12,2),
    p_tax DECIMAL(12,2),
    p_deductions DECIMAL(12,2)
)
RETURNS DECIMAL(12,2)
DETERMINISTIC
NO SQL
BEGIN
    IF p_gross IS NULL OR p_tax IS NULL OR p_deductions IS NULL THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Net salary calculation received NULL values';
    END IF;
    IF p_tax < 0 OR p_deductions < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Net salary calculation received negative deductions';
    END IF;
    RETURN GREATEST(ROUND(p_gross - p_tax - p_deductions, 2), 0.00);
END$$

DELIMITER ;

-- Quick verification examples (run manually to inspect results):
-- SELECT fn_CalculateGrossSalary(60000, 9000);  -- 69000.00
-- SELECT fn_CalculateTax(69000);                -- uses Tax_Config row 1
-- SELECT fn_CalculateNetSalary(69000, 1215, 1200);
