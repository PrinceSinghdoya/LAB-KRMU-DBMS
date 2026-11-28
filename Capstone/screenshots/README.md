# Screenshots

All 18 PNG files in this folder were captured with **Selenium + headless Chrome** against the running Flask application at `http://127.0.0.1:5000`. They are real UI states, not mock-ups. Files 01–14 show the default light theme; files 15–18 show the persisted dark theme. The login page intentionally displays the demo credentials because this is a local college demonstration.

| # | File | What it shows |
|---:|---|---|
| 01 | `01_login.png` | Login page with HR/Employee demo credentials |
| 02 | `02_admin_dashboard.png` | HR dashboard: live counts, attendance trend, payroll trend, department chart |
| 03 | `03_employee_management.png` | Employee list with search, department filter and actions |
| 04 | `04_attendance_management.png` | Attendance list with date/status filters |
| 05 | `05_leave_management.png` | HR leave queue with approve/reject actions |
| 06 | `06_salary_management.png` | Salary structure history and edit form |
| 07 | `07_payroll_generation.png` | Payroll page with month/year selection and generation result |
| 08 | `08_salary_slip.png` | Printable salary slip for one employee and month |
| 09 | `09_reports.png` | Reports page with the five report views |
| 10 | `10_payroll_summary.png` | Payroll summary report totals for a period |
| 11 | `11_employee_dashboard.png` | Employee self-service dashboard with personal statistics |
| 12 | `12_employee_attendance.png` | Employee's own attendance history and summary |
| 13 | `13_employee_leaves.png` | Employee's own leave applications |
| 14 | `14_employee_salary.png` | Employee's own salary history and payslip list |
| 15 | `15_login_dark.png` | Login page in the persisted dark theme |
| 16 | `16_admin_dashboard_dark.png` | HR dashboard charts, tables and sidebar in dark theme |
| 17 | `17_reports_dark.png` | SQL report view in dark theme |
| 18 | `18_employee_dashboard_dark.png` | Employee dashboard with the theme preference retained after role switch |

## Capturing more UI screenshots yourself

1. Start MySQL and the Flask app (`python setup_db.py`, then `python app.py`).
2. Open Chrome/Edge at `http://127.0.0.1:5000`.
3. Log in with `admin / Admin@123` or `employee / Emp@123`.
4. Use the sun/moon button in the page header (or on the login card) to switch themes. The choice is saved in `localStorage` and survives a refresh or logout.
5. Use **Win + Shift + S** (Windows Snipping Tool) or browser devtools screenshot to save a PNG here.

No further UI screenshots are required for submission, but the following evidence is often requested separately and has **not** been captured automatically, so you can add it if your college asks.

## Optional evidence: database tables

In MySQL Workbench (or `mysql` CLI) run:

```sql
USE payroll_attendance_db;
SHOW TABLES;
DESCRIBE Employee;
DESCRIBE Attendance;
DESCRIBE `Leave`;
DESCRIBE Salary;
DESCRIBE Payroll;
SELECT COUNT(*) AS employees FROM Employee;          -- 10
SELECT COUNT(*) AS attendance_rows FROM Attendance;  -- 650
SELECT COUNT(*) AS leave_rows FROM `Leave`;          -- 10
SELECT COUNT(*) AS salary_rows FROM Salary;          -- 11
SELECT COUNT(*) AS payroll_rows FROM Payroll;        -- 30
```

Take a screenshot showing the table list and another showing the row counts. The counts above are from the seeded database produced by `python setup_db.py`.

## Optional evidence: ER diagram

Open `diagrams/ER_Diagram.png` directly and screenshot it, or export it to PDF from your image viewer. The editable source is `diagrams/ER_Diagram.mmd`; regenerate the PNG with:

```powershell
python diagrams/generate_er_diagram.py
```

## Optional evidence: EXPLAIN before/after

The plans were actually executed and saved as text in `documentation/explain_actual_output.txt`. To capture them visually:

```sql
USE payroll_attendance_db;

-- BEFORE: remove the performance index
DROP INDEX idx_attendance_date ON Attendance;
EXPLAIN SELECT a.attendance_id, a.employee_id, a.attendance_date, a.late_minutes
FROM Attendance a
WHERE a.attendance_date BETWEEN '2026-10-05' AND '2026-10-09'
  AND a.late_minutes > 0;

-- AFTER: restore it from the project file
-- PowerShell: python setup_db.py --only database/indexes.sql
EXPLAIN SELECT a.attendance_id, a.employee_id, a.attendance_date, a.late_minutes
FROM Attendance a
WHERE a.attendance_date BETWEEN '2026-10-05' AND '2026-10-09'
  AND a.late_minutes > 0;
```

Screenshot the two result grids side by side. Expected qualitative difference: `type=ALL` / `key=NULL` before versus `type=range` / `key=idx_attendance_date` after. Full interpretation is in `documentation/query_optimization.md`.

## Optional evidence: test output

```powershell
python -m unittest tests.test_app -v
python -m tests.smoke_routes
```

Screenshot the terminal output showing `OK` and `25/25`. Raw saved output already exists in `documentation/test_run_output.txt` and `documentation/smoke_route_output.txt`.
