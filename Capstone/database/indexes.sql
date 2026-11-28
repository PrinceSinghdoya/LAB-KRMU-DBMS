-- =====================================================================
-- Phase 3 - Performance indexes
--
-- These indexes are intentionally kept out of schema.sql so that the
-- before/after EXPLAIN demonstration documented in
-- documentation/query_optimization.md can be reproduced on a fresh DB.
-- Every index below supports a real query used by the application.
-- =====================================================================

USE payroll_attendance_db;

-- Report 1 / Attendance page: filter attendance by a date range for all
-- employees (monthly attendance report). Without this index MySQL must
-- scan the whole Attendance table.
CREATE INDEX idx_attendance_date ON Attendance (attendance_date);

-- Employee attendance history and duplicate lookup. The UNIQUE constraint
-- uq_attendance_employee_date already provides (employee_id,
-- attendance_date); this composite index is added here for clarity of the
-- optimisation story and is skipped by setup_db.py if it already exists.
-- (see setup script's "duplicate index" tolerance)

-- Report 1 / leave-day calculation: find overlapping leave rows quickly.
CREATE INDEX idx_leave_employee_dates ON `Leave` (employee_id, start_date, end_date);

-- Leave management page: pending-queue filtering by status.
CREATE INDEX idx_leave_status ON `Leave` (leave_status);

-- Salary page: fetch the structure effective on a given date.
CREATE INDEX idx_salary_employee ON Salary (employee_id, effective_from);

-- Report 4/5 and payroll list: employee payroll history.
CREATE INDEX idx_payroll_employee_period ON Payroll (employee_id, year, month);

-- Payroll summary / payroll trends: group by period across employees.
CREATE INDEX idx_payroll_period ON Payroll (year, month);

-- Audit page / troubleshooting: recent activity by time.
CREATE INDEX idx_audit_created ON Audit_Log (created_at);
