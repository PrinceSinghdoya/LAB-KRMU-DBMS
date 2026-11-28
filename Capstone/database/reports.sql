-- =====================================================================
-- Phase 3 - SQL reports
-- Set the filters once, then run any report below:
--   SET @report_year = 2026, @report_month = 10;
-- The Flask application executes equivalent parameterized queries from
-- services/report_service.py (never string-concatenated user input).
-- =====================================================================

USE payroll_attendance_db;

SET @report_year = 2026;
SET @report_month = 10;

-- ---------------------------------------------------------------------
-- REPORT 1: Monthly Attendance Report
-- ---------------------------------------------------------------------
SELECT
    e.employee_id,
    e.employee_name,
    e.department,
    COUNT(DISTINCT a.attendance_date) AS total_working_days_recorded,
    SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_days,
    SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_days,
    SUM(CASE WHEN a.status = 'Leave' THEN 1 ELSE 0 END) AS leave_days,
    SUM(CASE WHEN a.status IN ('Present', 'HalfDay') AND a.late_minutes > 0 THEN 1 ELSE 0 END) AS late_days,
    COALESCE(SUM(a.late_minutes), 0) AS total_late_minutes
FROM Employee e
LEFT JOIN Attendance a
       ON a.employee_id = e.employee_id
      AND a.attendance_date BETWEEN
          STR_TO_DATE(CONCAT(@report_year, '-', LPAD(@report_month, 2, '0'), '-01'), '%Y-%m-%d')
      AND LAST_DAY(STR_TO_DATE(CONCAT(@report_year, '-', LPAD(@report_month, 2, '0'), '-01'), '%Y-%m-%d'))
WHERE e.employment_status = 'Active'
GROUP BY e.employee_id, e.employee_name, e.department
ORDER BY e.department, e.employee_name;

-- ---------------------------------------------------------------------
-- REPORT 2: Employee Salary Slip (one employee, one month)
-- Set @slip_employee_id before running.
-- ---------------------------------------------------------------------
SET @slip_employee_id = 2;
SELECT
    e.employee_name,
    e.employee_id,
    e.department,
    e.designation,
    p.month AS payroll_month,
    p.year AS payroll_year,
    s.basic_salary,
    s.allowances,
    p.gross_salary,
    p.tax_amount,
    p.total_deductions AS deductions,
    p.net_salary,
    p.payment_status,
    p.generated_at
FROM Payroll p
JOIN Employee e ON e.employee_id = p.employee_id
JOIN Salary s ON s.salary_id = p.salary_id
WHERE p.employee_id = @slip_employee_id
  AND p.year = @report_year
  AND p.month = @report_month;

-- ---------------------------------------------------------------------
-- REPORT 3: Late Marks Report
-- ---------------------------------------------------------------------
SELECT
    e.employee_name,
    e.employee_id,
    a.attendance_date,
    a.check_in,
    a.late_minutes,
    e.department
FROM Attendance a
JOIN Employee e ON e.employee_id = a.employee_id
WHERE a.late_minutes > 0
  AND a.attendance_date BETWEEN
      STR_TO_DATE(CONCAT(@report_year, '-', LPAD(@report_month, 2, '0'), '-01'), '%Y-%m-%d')
  AND LAST_DAY(STR_TO_DATE(CONCAT(@report_year, '-', LPAD(@report_month, 2, '0'), '-01'), '%Y-%m-%d'))
ORDER BY a.late_minutes DESC, a.attendance_date;

-- ---------------------------------------------------------------------
-- REPORT 4: Payroll Summary
-- ---------------------------------------------------------------------
SELECT
    COUNT(*) AS total_employees_in_payroll,
    SUM(payment_status = 'Paid') AS total_employees_paid,
    COALESCE(SUM(gross_salary), 0) AS total_gross_payroll,
    COALESCE(SUM(tax_amount), 0) AS total_taxes,
    COALESCE(SUM(total_deductions), 0) AS total_deductions,
    COALESCE(SUM(net_salary), 0) AS total_net_payroll
FROM Payroll
WHERE year = @report_year AND month = @report_month;

-- ---------------------------------------------------------------------
-- REPORT 5: Department Payroll Report
-- ---------------------------------------------------------------------
SELECT
    e.department,
    COUNT(DISTINCT e.employee_id) AS employee_count,
    COALESCE(SUM(p.gross_salary), 0) AS total_gross_salary,
    COALESCE(SUM(p.tax_amount), 0) AS total_tax,
    COALESCE(SUM(p.total_deductions), 0) AS total_deductions,
    COALESCE(SUM(p.net_salary), 0) AS total_net_salary
FROM Payroll p
JOIN Employee e ON e.employee_id = p.employee_id
WHERE p.year = @report_year AND p.month = @report_month
GROUP BY e.department
ORDER BY e.department;
