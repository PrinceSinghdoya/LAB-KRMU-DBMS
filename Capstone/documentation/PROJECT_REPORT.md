# DBMS Capstone Project Report

# **Prince (2501010187)**
## B. Tech CSE Sec. C 

## Payroll & Attendance Management System

**A complete five-phase database-centric web application**
**Fictional organisation:** NovaTech Solutions · **Database:** MySQL 8.4.9 · **Frontend/backend:** Flask 3 + Bootstrap 5

> Every number, command and result in this report comes from the actual project in this repository. The people, emails and tax rules are fictional; the tax rule is educational, not statutory.

---

## 1. Title and project metadata

| Field | Value |
|---|---|
| Project title | Payroll & Attendance Management System |
| Course context | Database Management Systems capstone |
| Phases covered | 1 Schema → 2 RDBMS objects → 3 Reports/indexes → 4 Security → 5 Web application |
| Database | `payroll_attendance_db` (MySQL 8.0+, tested on 8.4.9) |
| Application | Flask 3.x, Python 3.10+ (tested on 3.14) |
| Repository root | `payroll_attendance_system/` |
| Demo users | `admin` / `Admin@123` (HR), `employee` / `Emp@123` (Employee) |
| Status | Implemented, executed and tested; 20 automated test methods (21 documented cases) + 25 route checks passing |

## 2. Abstract

Organisations that track attendance in spreadsheets, leave in email threads and salary in separate files suffer from duplicate records, inconsistent calculations, weak access control and no audit trail. This project designs and implements a normalized relational database with a role-based web front end for a fictional IT firm. The five mandatory entities — Employee, Attendance, Leave, Salary and Payroll — are supported by Users, Audit_Log and Tax_Config. Business rules are enforced at several layers: MySQL constraints, stored functions and procedures, BEFORE triggers, Flask validation and transactions. Five SQL reports and purpose-built indexes demonstrate reporting and query optimization with real `EXPLAIN` output. Security includes hashed passwords, server-side RBAC, CSRF tokens, parameterized SQL, session hardening and an audit log. The system was validated with 20 automated test methods covering 21 documented cases and 25 route smoke checks, all passing, plus 18 genuine browser screenshots covering both themes.

**Keywords:** DBMS, MySQL, normalization, stored procedure, trigger, transaction, RBAC, CSRF, Flask, payroll, attendance, query optimization.

## 3. Introduction

Payroll and attendance data are sensitive, relational and rule-heavy: one employee has many attendance days, many leave applications, a history of salary structures and one payroll row per month. Such structure is a natural fit for a relational database. This project treats the database as the centre of the system rather than a storage afterthought: calculations live in MySQL functions, month-end generation lives in a stored procedure with a single transaction, and triggers prevent invalid states even if a user bypasses the web form.

The deliverable is one integrated application, not five disconnected assignments. The Phase 1 schema is the single source of truth; later phases add routines, data, indexes, reports, security and a UI without changing those five table structures.

## 4. Problem statement

The fictional company NovaTech Solutions faced these concrete problems:

1. Attendance duplicates and missing check-out times in spreadsheets.
2. Leave approvals communicated by email with no overlap check.
3. Salary revisions overwritten instead of kept as history.
4. Payroll sometimes generated twice for the same month, and tax deductions calculated inconsistently.
5. Any employee could open a shared spreadsheet containing everyone's salary.
6. No monthly reports and no record of who changed what.

The project replaces these files with one MySQL database plus a Flask interface that enforces the rules consistently.

## 5. Objectives

- Model the domain to at least Third Normal Form and document the reasoning.
- Implement all five core entities with primary keys, foreign keys, unique constraints and checks.
- Use stored functions for gross salary, educational tax and net salary.
- Use stored procedures for single-employee and monthly payroll generation and for leave decisions.
- Use triggers to reject invalid salary, attendance, leave and payroll states.
- Generate payroll atomically (`START TRANSACTION` / `COMMIT` / `ROLLBACK`).
- Produce five SQL reports and prove index usefulness with genuine `EXPLAIN` plans.
- Implement authentication, RBAC, CSRF, hashing, parameterized SQL and audit logging.
- Build HR/Admin and Employee portals wired to real MySQL data.
- Test the system and record honest results, including bugs found and fixed.

## 6. Scope

**In scope:** employee master data, daily attendance, leave application and approval, salary history, monthly payroll, educational tax configuration, five reports, two dashboards, printable salary slip, indexes, security and tests.

**Out of scope:** statutory tax compliance, bank transfers, biometric hardware integration, HR policy workflows beyond the described rules, multi-company tenancy, mobile app, production deployment, load testing. These are listed honestly rather than claimed as features.

## 7. Existing system and gap analysis

| Existing manual approach | Gap | Project response |
|---|---|---|
| One attendance spreadsheet | Duplicate dates, no time validation | `UNIQUE(employee_id, attendance_date)` + trigger + CHECK |
| Leave requests by email | No status history, overlapping approvals | `Leave` table + `sp_ApproveLeave` + overlap trigger |
| Salary in a file | Old structures lost | `Salary` history with `effective_from` / `effective_to` |
| Payroll in a spreadsheet | Double payment, inconsistent tax | `UNIQUE(employee_id, year, month)` + stored calculation + transaction |
| Shared file access | Salary visible to all | Login, role checks, per-employee SQL filters |
| No reporting | Manual month-end work | Five reports plus live dashboards |

## 8. Proposed system

The proposed system has three layers:

1. **Data layer:** MySQL tables, functions, procedures, triggers, indexes, reports and roles.
2. **Service layer:** Python modules for authentication, validation, payroll transactions, leave decisions and report queries.
3. **Presentation layer:** Jinja2 templates with Bootstrap 5, Chart.js charts and a print-friendly salary slip.

Both portals use the same database and the same validation rules. HR manages everyone; employees manage only themselves.

## 9. Functional requirements

| ID | Requirement |
|---|---|
| FR-01 | HR can add, edit, view, search, filter and deactivate employees. |
| FR-02 | HR can add and delete attendance records; one record per employee per day. |
| FR-03 | Employees can apply for leave; HR can approve or reject pending leave. |
| FR-04 | Approved leaves for the same employee must not overlap. |
| FR-05 | HR can add and edit salary structures with effective dates. |
| FR-06 | HR can generate payroll for one employee or for all active employees in a month. |
| FR-07 | Payroll already generated for a period cannot be generated again. |
| FR-08 | HR can mark payroll as paid and open a printable salary slip. |
| FR-09 | Employees can view their own dashboard, attendance, leave, salary and slips. |
| FR-10 | The system provides monthly attendance, salary slip, late marks, payroll summary and department payroll reports. |

## 10. Non-functional requirements

- **Security:** PBKDF2 password hashes, CSRF on all POST/PUT/PATCH/DELETE, server-side RBAC, parameterized SQL.
- **Integrity:** no partial payroll rows after a failure; constraints enforced in the database as well as the app.
- **Usability:** responsive Bootstrap layout, clear flash messages and readable error text from triggers.
- **Maintainability:** SQL files ordered by phase; service functions separated from routes; documentation linked from README.
- **Performance:** indexes on filters used by real reports; `EXPLAIN` evidence recorded.
- **Reproducibility:** `setup_db.py` rebuilds the complete database deterministically.
- **Privacy:** employees cannot see another employee's data even by editing a URL.

## 11. Hardware and software requirements

| Item | Requirement in this project |
|---|---|
| OS | Windows 10/11 (developed on Windows) |
| Python | 3.10+ (tested 3.14) |
| MySQL | 8.0+ (tested 8.4.9) |
| Python packages | Flask, mysql-connector-python, python-dotenv, Werkzeug (see `requirements.txt`) |
| Browser | Chrome/Edge (Bootstrap 5 + Chart.js); headless Chrome used for screenshots |
| Editor | VS Code recommended |
| Ports | Flask 5000, local MySQL instance used port 3307 in this environment |

## 12. System architecture

```
Browser
  │  GET/POST + CSRF token
  ▼
Flask routes (routes/auth.py, admin.py, employee.py)
  │  role decorators, form validation
  ▼
Services (auth_service, payroll_service, leave_service, report_service, validation)
  │  database.py: per-request MySQL connection, parameterized queries
  ▼
MySQL 8
  │  tables + constraints + functions + procedures + triggers + indexes
  ▼
Reports / dashboards / audit trail
```

The application factory in `app.py` registers the three blueprints, issues and verifies CSRF tokens, injects template globals, registers the `money` filter, exposes `/health` and installs 403/404/500 error pages.

## 13. Methodology

A simplified incremental lifecycle was used:

1. Requirements and domain analysis.
2. ER modelling and schema design (Phase 1).
3. Routine and trigger implementation (Phase 2).
4. Sample data, reports, indexes and `EXPLAIN` (Phase 3).
5. Security and application implementation (Phases 4–5).
6. Testing, bug fixing and documentation.

Each phase produced files that are retained in the repository, so the evolution is visible.

## 14. Actors and use cases

**Actors:** HR/Admin, Employee, unauthenticated visitor.

Primary use cases: login/logout; manage employee master data; record attendance; apply for leave; decide leave; manage salary; generate payroll; mark paid; view reports; view own data; print slip. Unauthenticated visitors can only reach the login page; protected routes redirect them there.

## 15. ER model

The ER source is `diagrams/ER_Diagram.mmd` and the rendered image is `diagrams/ER_Diagram.png` (generated by `diagrams/generate_er_diagram.py`).

Cardinalities:

- Employee **1 : N** Attendance
- Employee **1 : N** Leave
- Employee **1 : N** Salary
- Employee **1 : N** Payroll
- Salary **1 : N** Payroll (a payroll row records which salary structure was used)
- Users **1 : 1** Employee
- Users **1 : N** Audit_Log
- Users **1 : N** Leave (as decision maker, nullable)

## 16. Relational schema

```
Employee(employee_id PK, employee_name, email UQ, phone, department,
         designation, joining_date, employment_status, created_at, updated_at)

Attendance(attendance_id PK, employee_id FK, attendance_date, check_in,
           check_out, status, late_minutes, remarks, UQ(employee_id, attendance_date))

Leave(leave_id PK, employee_id FK, start_date, end_date, leave_type,
      leave_status, reason, applied_at, decided_at, decided_by FK)

Salary(salary_id PK, employee_id FK, basic_salary, allowances, deductions,
       effective_from, effective_to, UQ(employee_id, effective_from))

Payroll(payroll_id PK, employee_id FK, salary_id FK, month, year,
        gross_salary, tax_amount, total_deductions, net_salary,
        payment_status, generated_at, UQ(employee_id, year, month))

Users(user_id PK, employee_id FK/UQ, username UQ, password_hash, role,
      is_active, last_login, created_at)

Audit_Log(log_id PK, user_id FK, action, entity_type, entity_id, details, created_at)

Tax_Config(config_id PK, standard_deduction_percent, tax_free_limit,
           tax_rate_percent, updated_at)
```

`Leave` is a reserved word in MySQL and is always written with backticks.

## 17. Core tables

| Table | Rows in seeded demo | Purpose | Important business key |
|---|---:|---|---|
| Employee | 10 | Master employee records | `email` unique |
| Attendance | 650 | Three months of weekday records | `(employee_id, attendance_date)` unique |
| Leave | 10 | Approved, rejected and pending applications | one row per application |
| Salary | 11 | Salary structures including a revision | `(employee_id, effective_from)` unique |
| Payroll | 30 | Three months for ten employees | `(employee_id, year, month)` unique |

## 18. Supporting tables

- `Users` — two demo accounts with Werkzeug PBKDF2-HMAC-SHA256 hashes and roles `HR` / `Employee`.
- `Audit_Log` — seeded entries plus runtime entries for leave decisions and payroll runs; `ON DELETE SET NULL` preserves history. Login and employee CRUD are not currently audited (see limitations).
- `Tax_Config` — exactly one row (`config_id = 1`) holding the educational deduction percent (10), tax-free limit (50,000) and tax rate (10). Changing these values changes `fn_CalculateTax` output without editing code.

## 19. Data types and domains

- Money: `DECIMAL(12,2)`, never `FLOAT`, so cents are exact.
- Dates: `DATE`; times: `TIME`; status fields: `ENUM` so invalid values are rejected by MySQL.
- `month` is `TINYINT UNSIGNED` checked to 1–12; `year` is `SMALLINT UNSIGNED` checked to 2000–2100.
- Text lengths are bounded (`VARCHAR(100)` name, `VARCHAR(500)` reason, `VARCHAR(255)` hash).
- UTF-8 (`utf8mb4` / `utf8mb4_unicode_ci`) supports international names.

## 20. Keys, constraints and referential integrity

- Every table has a surrogate `INT` primary key.
- Foreign keys use `ON DELETE RESTRICT ON UPDATE CASCADE` so an employee with history cannot be deleted accidentally; `Audit_Log.user_id` uses `SET NULL`.
- `UNIQUE` constraints implement the three critical business keys: email, one attendance per day, one salary per effective date, one payroll per period.
- `CHECK` constraints cover non-negative amounts, valid time pairs, valid date order and non-empty names/reasons.
- MySQL 8 does not allow `CURDATE()` inside `CHECK`; future-date checks are therefore performed in the Flask validator and BEFORE triggers instead.
- `Ledger`-style consistency is guarded by a trigger asserting `net_salary = gross - tax - deductions` within a 0.01 tolerance.

## 21. Normalization

- **UNF:** a spreadsheet with repeating attendance columns and mixed employee/salary data.
- **1NF:** atomic columns; each row uniquely identified; no repeating groups. Attendance becomes one row per day.
- **2NF:** all non-key attributes depend on the whole candidate key. Surrogate keys remove partial dependencies that would exist with composite natural keys.
- **3NF:** no transitive dependencies. Department and designation are single-valued attributes of Employee; tax parameters are isolated in `Tax_Config`; `Users` holds credentials separately from personal data.
- **Documented exception:** `Payroll.gross_salary`, `tax_amount` and `net_salary` are snapshots of a calculation at generation time. They intentionally duplicate values derivable from `Salary` and `Tax_Config` because a later salary revision or tax change must not rewrite a historical payslip. This is a deliberate time-variance decision, not accidental redundancy.

Table-by-table reasoning is in `documentation/Schema_Documentation.md`.

## 22. Database creation and setup

```powershell
python setup_db.py
```

`setup_db.py` reads the SQL files in dependency order: `schema.sql`, `functions.sql`, `procedures.sql`, `triggers.sql`, `indexes.sql`, `sample_data.sql`, `security.sql`. It understands `DELIMITER` blocks and is idempotent. Connection settings come from `.env` (gitignored). To apply one file only:

```powershell
python setup_db.py --only database/indexes.sql
```

## 23. Stored functions

| Function | Behaviour | Notes |
|---|---|---|
| `fn_CalculateGrossSalary(basic, allowances)` | `ROUND(basic + allowances, 2)` | `DETERMINISTIC`, `NO SQL`, rejects NULL/negative |
| `fn_CalculateTax(gross)` | deduction % → taxable amount → `GREATEST(taxable,0) * rate` | reads `Tax_Config` row 1; educational only |
| `fn_CalculateNetSalary(gross, tax, deductions)` | `GREATEST(gross - tax - deductions, 0)` | never returns a negative salary |

Verified example: `fn_CalculateGrossSalary(60000,9000) = 69000.00`, `fn_CalculateTax(69000) = 1215.00`, `fn_CalculateNetSalary(69000,1215,1200) = 66585.00` with the default config.

## 24. Stored procedures

| Procedure | Purpose |
|---|---|
| `sp_CalculatePayroll(employee_id, month, year, OUT id, OUT message)` | Validates period and employee, checks duplicates, finds the salary structure effective on the first day of the month, calls the three functions and inserts one payroll row |
| `sp_GenerateMonthlyPayroll(month, year, OUT generated, OUT skipped, OUT message)` | Cursor over all active employees; one transaction for the entire run; exit handler rolls back on any SQL exception |
| `sp_ApproveLeave(leave_id, decided_by, OUT message)` | Changes a pending leave to Approved; trigger rejects overlaps |
| `sp_RejectLeave(leave_id, decided_by, OUT message)` | Changes a pending leave to Rejected with decision metadata |

`sp_CalculatePayroll` deliberately does not open its own transaction: MySQL has no nested transactions, so the Flask service or `sp_GenerateMonthlyPayroll` owns the single commit boundary.

## 25. Triggers

Eight BEFORE triggers enforce rules directly in MySQL:

- `trg_salary_before_insert`, `trg_salary_before_update` — positive basic salary, non-negative allowances/deductions.
- `trg_attendance_before_insert`, `trg_attendance_before_update` — no future dates, duplicate prevention, valid time order, status/time consistency, late minutes 0–1440.
- `trg_leave_before_insert`, `trg_leave_before_update` — valid date range, non-empty reason, and no overlap with another **approved** leave on update to Approved.
- `trg_payroll_before_insert`, `trg_payroll_before_update` — valid period, non-negative amounts, net-salary consistency, and salary row must belong to the same employee.

All use `SIGNAL SQLSTATE '45000'` with readable messages; the Flask layer surfaces the real message in a flash notification.

## 26. SQL reports

Five standalone reports live in `database/reports.sql`; the Flask app executes equivalent parameterized queries from `services/report_service.py`.

1. **Monthly Attendance Report** — per employee: present, absent, leave, half-day and late-day counts for a month, with leave days derived from approved leave ranges.
2. **Employee Salary Slip** — one employee and one month: employee identity, salary components, tax, deductions, net pay and payment status.
3. **Late Marks Report** — attendance rows with `late_minutes > 0` in a date window, ordered by late minutes descending.
4. **Payroll Summary** — totals of gross, tax, deductions and net pay for a period.
5. **Department Payroll Report** — the same totals grouped by department.

The Reports page also handles genuinely empty results with an empty-state message (TC-20).

## 27. Index design

Indexes are in `database/indexes.sql`, intentionally separate from `schema.sql` so a before/after `EXPLAIN` demonstration is reproducible.

| Index | Supports |
|---|---|
| `idx_attendance_date` | monthly attendance and late-marks date-window filters |
| `idx_leave_employee_dates` | approved-leave overlap check |
| `idx_leave_status` | HR pending-leave queue |
| `idx_salary_employee` | effective salary lookup |
| `idx_payroll_employee_period` | duplicate check and employee slip history |
| `idx_payroll_period` | payroll summary and department report |
| `idx_audit_created` | recent activity |

Low-cardinality columns on small tables are deliberately left unindexed; an index is not free.

## 28. Query optimization evidence

Real `EXPLAIN` output is saved verbatim in `documentation/explain_actual_output.txt` and interpreted in `documentation/query_optimization.md`.

Late-marks query on the 650-row attendance table:

- **Before** (index dropped): `type=ALL`, `key=NULL`, `rows=650`, `Extra=Using where` — full scan.
- **After** (`idx_attendance_date` created): `type=range`, `key=idx_attendance_date`, `rows=50`, `Extra=Using index condition; Using where`.

The leave-overlap query uses a covering index (`Extra=Using index`), and the payroll summary uses `idx_payroll_period` with `type=ref` to read only the ten rows of the requested month. `rows` is MySQL's estimate; no runtime milliseconds or improvement percentages are claimed.

## 29. Security design

- **Authentication:** active-user lookup + PBKDF2 hash verification + generic failure message; `last_login` updated.
- **RBAC:** `hr_required` / `employee_required` decorators on every protected route; role checks on the server, never only in templates.
- **Object-level isolation:** employee routes derive `employee_id` from the session; slip ownership is checked in SQL.
- **CSRF:** global before_request check with a 256-bit session token and constant-time comparison.
- **Injection:** all user values are `%s` parameters; no concatenation of request data into SQL.
- **Sessions:** HttpOnly, SameSite=Lax, one-hour lifetime, random secret key fallback, clear on login/logout.
- **Database roles:** read/write/HR roles in `database/security.sql` for defence in depth.
- **Audit:** privileged actions recorded in `Audit_Log`.
- **Secrets:** `.env` gitignored; hashes, not plaintext, in SQL.

Full detail and limitations are in `documentation/SECURITY_DOCUMENTATION.md`.

## 30. Frontend implementation

Nineteen Jinja2 templates share a base layout with a sidebar, header, flash messages and responsive cards. HR pages include dashboard charts, employee/attendance/leave/salary/payroll tables, filters, forms and report views. Employee pages show a personal dashboard, attendance summary, leave history/application, salary history and payslips. Chart.js renders attendance trend, payroll trend and department distribution from live query results. `static/css/style.css` defines light and dark palettes with CSS variables; `static/js/app.js` persists the choice in `localStorage`, applies it before stylesheets load to avoid a flash, and redraws charts with theme-aware text, grid and series colours. Bootstrap 5 and Bootstrap Icons provide components and consistent icons. The off-canvas sidebar, table filters, confirmation dialogs and printable slip behaviour remain small, readable UI behaviours rather than a framework layer.

## 31. Payroll calculation workflow

1. HR opens Generate Payroll and chooses month/year or clicks "Generate for all".
2. Flask calls the payroll service with parameters from the validated form.
3. A transaction begins; the procedure validates employee status and duplicate period.
4. The salary structure effective on the first day of the month is selected.
5. Gross → tax → net are computed by the three functions.
6. A payroll row is inserted with `Payment_status = 'Pending'`.
7. An audit row is written, then the transaction commits. On error, everything rolls back.
8. HR can open the slip and mark a row as Paid.

## 32. Sample data and demo scenario

`database/sample_data.sql` seeds 10 employees across six departments, 11 salary structures (including employee 4's revision), 650 weekday attendance rows for three months, 10 leave applications in all three statuses, 30 payroll rows, 2 users and audit entries. All names/emails are fictional and use the reserved `.example` domain.

Suggested demo sequence: log in as HR → show dashboard charts → add an employee → record attendance → reject/approve a leave → add a salary revision → generate a month's payroll → open the payroll summary → print a slip → log out → log in as Employee → apply for leave → view own attendance and salary → try to open an HR URL to see access denied.

## 33. Testing

Command: `python -m unittest tests.test_app -v`
Result: **Ran 20 tests — OK** (20 test methods covering the 21 documented cases; TC-11 and TC-12 share one method). Route smoke test: `python -m tests.smoke_routes` → **25/25 passed**. Raw output is in `documentation/test_run_output.txt` and `documentation/smoke_route_output.txt`; the case-by-case table is `documentation/test_cases.md`.

Coverage includes valid/invalid employee creation, duplicate email, attendance validation, invalid salary, all three functions, invalid leave range, overlapping approved leave, duplicate payroll, successful payroll, own-data access, cross-employee slip denial, HR route denial, HR dashboard, invalid login, logout, transaction rollback and empty reports.

Bugs found and fixed during testing: undefined `money()` Jinja helper; invalid forms returning 200 instead of redirecting; test-session leakage; unread MySQL result in `/health`; reserved word `Leave` without backticks; illegal `CHECK` using `CURDATE()`.

## 34. Screenshots and evidence

Eighteen genuine headless-Chrome screenshots are in `screenshots/` (`01_login.png` through `18_employee_dashboard_dark.png`). Files 01–14 cover the login page, HR dashboard, employee management, attendance, leave, salary, payroll generation, salary slip, reports, payroll summary, employee dashboard, attendance, leave and salary in the default light theme. Files 15–18 show the login page, HR dashboard, reports and employee dashboard in the persisted dark theme. `screenshots/README.md` lists each file and explains how to capture the remaining database/ER/EXPLAIN evidence yourself. No screenshot is fabricated.

## 35. Results, limitations and future scope

**Results:** all required entities, routines, triggers, indexes, reports and both portals work against a real MySQL database. Tests and smoke checks pass, and the UI was exercised in a real browser in both light and dark themes, including theme persistence, chart recolouring, role switching and the mobile sidebar.

**Honest limitations:** no HTTPS locally; no rate limiting or MFA; coarse two-role model; tax rule is educational; browser print is used instead of a server-side PDF library; no load/stress benchmark; audit log is trusted at the application layer.

**Future scope:** statutory tax rules with effective dates, manager role and department-level approvals, email notifications, password reset, CSV/PDF export server-side, attendance import from a biometric device, API for mobile clients, dashboards with year-over-year comparisons.

## 36. Conclusion and references

The project demonstrates that a well-designed relational database can carry most of an application's correctness burden. Constraints, routines and triggers keep data valid regardless of which client touches it; Flask adds usable interfaces, authentication and authorization; indexes and `EXPLAIN` provide evidence-based performance work; tests and screenshots provide verifiable results. The five phases form one coherent, reproducible system suitable for a DBMS capstone demonstration.

**Repository references**

- `README.md` — setup, run, demo and submission guide
- `database/schema.sql` — Phase 1 canonical schema
- `database/functions.sql`, `procedures.sql`, `triggers.sql` — Phase 2 logic
- `database/sample_data.sql`, `reports.sql`, `indexes.sql` — Phase 3 data, reports, performance
- `database/security.sql`, `documentation/SECURITY_DOCUMENTATION.md` — Phase 4
- `app.py`, `routes/`, `services/`, `templates/`, `static/` — Phase 5
- `documentation/test_cases.md`, `TESTING_DOCUMENTATION.md`, `query_optimization.md`, `VIVA_QUESTIONS.md`, `PRESENTATION_SCRIPT.md`
- `diagrams/ER_Diagram.png`, `screenshots/README.md`

---
