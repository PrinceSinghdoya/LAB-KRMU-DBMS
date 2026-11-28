-- =====================================================================
-- Phase 4 - Database-level access control (defence in depth)
--
-- The Flask app enforces RBAC server-side; these MySQL roles provide a
-- second layer for people who connect directly with a DB client.
-- No passwords are stored in this file. Create application users with
-- your own strong password outside version control, for example:
--
--   CREATE USER 'payroll_app'@'localhost' IDENTIFIED BY '<strong-password>';
--   GRANT 'payroll_read_role', 'payroll_write_role' TO 'payroll_app'@'localhost';
--   SET DEFAULT ROLE ALL TO 'payroll_app'@'localhost';
-- =====================================================================

USE payroll_attendance_db;

CREATE ROLE IF NOT EXISTS 'payroll_read_role';
CREATE ROLE IF NOT EXISTS 'payroll_write_role';
CREATE ROLE IF NOT EXISTS 'payroll_hr_role';

-- Read-only role: reports and reference data.
GRANT SELECT ON payroll_attendance_db.Employee TO 'payroll_read_role';
GRANT SELECT ON payroll_attendance_db.Attendance TO 'payroll_read_role';
GRANT SELECT ON payroll_attendance_db.`Leave` TO 'payroll_read_role';
GRANT SELECT ON payroll_attendance_db.Salary TO 'payroll_read_role';
GRANT SELECT ON payroll_attendance_db.Payroll TO 'payroll_read_role';
GRANT SELECT ON payroll_attendance_db.Tax_Config TO 'payroll_read_role';

-- Write role: day-to-day attendance and leave operations.
GRANT SELECT, INSERT, UPDATE ON payroll_attendance_db.Attendance TO 'payroll_write_role';
GRANT SELECT, INSERT, UPDATE ON payroll_attendance_db.`Leave` TO 'payroll_write_role';
GRANT EXECUTE ON PROCEDURE payroll_attendance_db.sp_ApproveLeave TO 'payroll_write_role';
GRANT EXECUTE ON PROCEDURE payroll_attendance_db.sp_RejectLeave TO 'payroll_write_role';

-- HR role: employee/salary management, payroll generation and audit.
GRANT SELECT, INSERT, UPDATE ON payroll_attendance_db.Employee TO 'payroll_hr_role';
GRANT SELECT, INSERT, UPDATE ON payroll_attendance_db.Salary TO 'payroll_hr_role';
GRANT SELECT, UPDATE ON payroll_attendance_db.Payroll TO 'payroll_hr_role';
GRANT SELECT, INSERT, UPDATE ON payroll_attendance_db.Users TO 'payroll_hr_role';
GRANT SELECT ON payroll_attendance_db.Audit_Log TO 'payroll_hr_role';
GRANT EXECUTE ON PROCEDURE payroll_attendance_db.sp_CalculatePayroll TO 'payroll_hr_role';
GRANT EXECUTE ON PROCEDURE payroll_attendance_db.sp_GenerateMonthlyPayroll TO 'payroll_hr_role';

-- Useful verification:
-- SHOW GRANTS FOR 'payroll_hr_role';
-- SELECT CURRENT_ROLE();
