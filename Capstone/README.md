# Payroll & Attendance Management System

**Complete DBMS Capstone Project — all five phases, one integrated application**

A MySQL 8 + Flask web system for a fictional mid-sized IT firm (*NovaTech Solutions*). It manages employees, attendance, leave, salary structures and payroll, with HR/Admin and Employee portals, stored procedures, functions, triggers, reports, indexes, transactions, RBAC, CSRF protection and a responsive dashboard with persistent light and dark themes.

> All sample people, emails (`@novatech.example`) and tax rules are fictional. The tax calculation is an **educational example**, not statutory advice. Demo credentials are for local college demonstration only.

---

## Table of contents

1. [Overview](#overview)
2. [Problem statement](#problem-statement)
3. [Objectives](#objectives)
4. [Features](#features)
5. [Technology stack](#technology-stack)
6. [Architecture](#architecture)
7. [Database design](#database-design)
8. [Normalization](#normalization)
9. [Installation on Windows](#installation-on-windows)
10. [Database setup](#database-setup)
11. [Environment configuration](#environment-configuration)
12. [Running the application](#running-the-application)
13. [Demo credentials](#demo-credentials)
14. [Testing](#testing)
15. [Reports and query optimization](#reports-and-query-optimization)
16. [Security implementation](#security-implementation)
17. [Screenshots](#screenshots)
18. [GitHub upload](#github-upload)
19. [Future scope](#future-scope)
20. [Project structure](#project-structure)

---

## Overview

The system replaces error-prone spreadsheets with a normalized relational database and a role-based web interface. HR records employees, attendance, leave decisions, salary revisions and monthly payroll; employees view only their own data and submit leave applications. Payroll is calculated inside MySQL by stored functions and procedures, protected by triggers and wrapped in transactions so a failed run never leaves partial records.

## Problem statement

Mid-sized firms often track attendance in one spreadsheet, leave in email and salary in another file. This causes:

- duplicate or missing attendance entries,
- inconsistent salary calculations and tax deductions,
- duplicate payroll for the same month,
- weak access control over sensitive salary information,
- no reliable monthly reports or audit trail.

## Objectives

- Model and normalize the data to at least 3NF.
- Enforce business rules with primary/foreign keys, `UNIQUE`, `CHECK`, triggers and procedures.
- Calculate gross salary, educational tax and net salary in the database.
- Generate monthly payroll atomically with `START TRANSACTION` / `COMMIT` / `ROLLBACK`.
- Provide five SQL reports and optimize them with purposeful indexes.
- Implement server-side RBAC, hashed passwords, CSRF tokens, protected routes and parameterized SQL.
- Build a practical responsive dashboard connected to real MySQL data, with a persistent light/dark theme.

## Features

| Area | What works |
|---|---|
| Employees | list, search, department filter, pagination, add, edit, view detail, deactivate |
| Attendance | filtered list, add record, delete record, status/late display, duplicate prevention |
| Leave | employee application, HR approve/reject, history, status filters, overlap prevention |
| Salary | structure history, add, edit, effective dates, negative-value rejection |
| Payroll | monthly generation for all employees, single-employee generation, duplicate prevention, payment status, printable salary slip |
| Reports | monthly attendance, salary slip, late marks, payroll summary, department payroll |
| Dashboards | live counts from MySQL, Chart.js attendance trend, payroll trend, department distribution |
| Interface | responsive light/dark theme toggle on every page, saved in `localStorage`, theme-aware charts, refined tables/forms/sidebar |
| Security | login/logout, Werkzeug hashing, session RBAC, per-employee filtering, CSRF, access-denied page, audit log |

## Technology stack

- **Database:** MySQL 8.0+ (tested on MySQL 8.4.9)
- **Backend:** Python 3.10+, Flask 3.x
- **Connector:** mysql-connector-python
- **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5, Bootstrap Icons, Chart.js 4, Jinja2
- **Password hashing:** Werkzeug PBKDF2-HMAC-SHA256
- **Environment:** python-dotenv, Git

## Architecture

```
Browser ──► Flask routes (RBAC + CSRF + validation)
                │
                ├── services/  (auth, payroll transactions, reports, leave decisions)
                │
                └── database.py (parameterized SQL, per-request connection)
                              │
                              ▼
                       MySQL 8 database
                  tables + functions + procedures
                  + triggers + indexes + reports
```

The Phase 1 schema (`database/schema.sql`) is the single foundation for Phases 2–5; no later phase changes the five core table structures.

## Database design

Five mandatory core entities:

| # | Entity | Purpose | Key constraints |
|---|---|---|---|
| 1 | `Employee` | One row per employee | PK `employee_id`, UNIQUE `email` |
| 2 | `Attendance` | One row per employee per date | PK, UNIQUE `(employee_id, attendance_date)`, FK |
| 3 | `Leave` | Leave applications | PK, FK employee + decided_by, date check |
| 4 | `Salary` | Salary history | PK, FK employee, UNIQUE `(employee_id, effective_from)` |
| 5 | `Payroll` | One row per employee per month/year | PK, FKs, UNIQUE `(employee_id, year, month)` |

Supporting tables: `Users` (authentication + role), `Audit_Log` (actions), `Tax_Config` (configurable educational tax parameters).

- ER diagram: [`diagrams/ER_Diagram.png`](diagrams/ER_Diagram.png) and [`diagrams/ER_Diagram.mmd`](diagrams/ER_Diagram.mmd)
- Full schema notes: [`documentation/Schema_Documentation.md`](documentation/Schema_Documentation.md)
- DDL: [`database/schema.sql`](database/schema.sql)

## Normalization

- **UNF:** initial spreadsheet-style mix of employee, attendance, leave and salary columns with repeating groups.
- **1NF:** atomic columns, one value per cell, unique rows; a dedicated primary key for each entity.
- **2NF:** no partial dependencies — non-key attributes depend on the whole key (composite/unique keys were removed by surrogate IDs).
- **3NF:** no transitive dependencies; department/designation text is kept as a single-valued attribute in `Employee`; monetary snapshots in `Payroll` are facts captured at generation time, not live lookups of mutable `Salary` rows.

See [`documentation/Schema_Documentation.md`](documentation/Schema_Documentation.md) for a table-by-table justification.

## Installation on Windows

### 1. Install Python

Download Python 3.10+ from python.org. During installation tick **Add Python to PATH**.

```powershell
python --version
```

### 2. Install MySQL Server 8.0+

Install MySQL Community Server using the official MSI, or:

```powershell
winget install --id Oracle.MySQL --exact --accept-source-agreements --accept-package-agreements
```

Make sure the MySQL service is running and note your root password (or create a dedicated app user).

### 3. Clone / open the project

```powershell
cd "C:\Users\DELL\OneDrive\Desktop\New folder\DBMS\payroll_attendance_system"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks the activation script, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## Database setup

Copy `.env.example` to `.env`, then set your real MySQL credentials. Generate a Flask secret:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Run all SQL scripts in the correct order using the provided helper:

```powershell
python setup_db.py
```

This executes: `schema.sql` → `functions.sql` → `procedures.sql` → `triggers.sql` → `indexes.sql` → `sample_data.sql` → `security.sql`.

To reload only the demo data later:

```powershell
python setup_db.py --only database/sample_data.sql
```

Manual alternative: open MySQL Workbench and execute the same files in that order (the helper is recommended because it understands `DELIMITER`).

## Environment configuration

`.env` (never commit it):

```ini
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=payroll_app
DB_PASSWORD=your-local-password
DB_NAME=payroll_attendance_db
SECRET_KEY=<output of the secrets command>
FLASK_DEBUG=False
```

For a least-privilege database user, review [`database/security.sql`](database/security.sql) and create the app user with your own strong password outside version control.

## Running the application

```powershell
python app.py
```

Open <http://127.0.0.1:5000>. Health check: <http://127.0.0.1:5000/health>.

Use the sun/moon button in the dashboard header (or on the login card) to switch between light and dark mode. The preference is stored in `localStorage` as `novapay-theme` and is applied before the stylesheets load, so there is no theme flash on refresh.

## Demo credentials

| Role | Username | Password |
|---|---|---|
| HR / Admin | `admin` | `Admin@123` |
| Employee | `employee` | `Emp@123` |

These accounts are created by `sample_data.sql` with Werkzeug PBKDF2 hashes. Change them before any non-demo use.

## Testing

```powershell
python -m unittest tests.test_app -v
python -m tests.smoke_routes
```

- [`documentation/test_cases.md`](documentation/test_cases.md) — 20 required test cases with genuine recorded results.
- [`documentation/TESTING_DOCUMENTATION.md`](documentation/TESTING_DOCUMENTATION.md) — full testing strategy.
- Raw output: [`documentation/test_run_output.txt`](documentation/test_run_output.txt), [`documentation/smoke_route_output.txt`](documentation/smoke_route_output.txt).

Actual run on this machine: **20 test methods passed, covering 21 documented cases (TC-01–TC-21)**, **25/25 route smoke checks passed** (MySQL 8.4.9). TC-11 and TC-12 are implemented in one test method.

## Reports and query optimization

Five report queries live in [`database/reports.sql`](database/reports.sql) and are mirrored as parameterized functions in `services/report_service.py`:

1. Monthly attendance report
2. Employee salary slip
3. Late marks report
4. Payroll summary
5. Department payroll report

Indexes and genuine `EXPLAIN` before/after plans are documented in [`documentation/query_optimization.md`](documentation/query_optimization.md). No timings or row counts were invented — the plans were captured from the running MySQL instance.

## Security implementation

- Werkzeug password hashing; no plaintext passwords in the database.
- Server-side `login_required` / `role_required` decorators on every sensitive route.
- Employee routes always use `session['employee_id']`; URL parameters cannot select another employee.
- CSRF token issued per session and checked on all mutating requests.
- Every SQL statement uses `%s` parameters (no string concatenation of user input).
- Transaction rollback on payroll failure.
- MySQL roles for defence in depth; audit log for privileged actions.

Details: [`documentation/SECURITY_DOCUMENTATION.md`](documentation/SECURITY_DOCUMENTATION.md).

## Screenshots

Genuine screenshots captured from the running app are in [`screenshots/`](screenshots/). Files 01–14 show the light theme; 15–18 show the persisted dark theme. See [`screenshots/README.md`](screenshots/README.md) for the full list and for manual capture instructions.

## GitHub upload

```powershell
git init
git add .
git commit -m "Complete payroll and attendance DBMS capstone project"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repository>.git
git push -u origin main
```

`.gitignore` excludes `.env`, `.venv/`, `__pycache__/`, logs and OS files. Never commit real credentials.

## Future scope

- Email notifications for leave decisions and payslips.
- Biometric/QR check-in integration.
- Statutory tax engine configurable per jurisdiction.
- Multi-company support and approval workflows.
- PDF export via a reporting library and scheduled payroll runs.

## Project structure

```
payroll_attendance_system/
├── app.py                    Flask factory, CSRF, errors
├── config.py                 Environment configuration
├── database.py               Connections, query helpers, transactions
├── setup_db.py               SQL script runner (DELIMITER aware)
├── requirements.txt
├── .env.example / .gitignore
├── database/                 schema, functions, procedures, triggers,
│                             sample data, reports, indexes, security
├── routes/                   auth, admin, employee blueprints
├── services/                 auth, payroll, leave, reports, validation
├── templates/                20 Jinja2 templates
├── static/css, static/js     Light/dark theme variables and UI behaviour
├── diagrams/                 ER diagram PNG + Mermaid + generator
├── documentation/            All project documents
├── screenshots/              Genuine app screenshots
└── tests/                    Integration, smoke and screenshot scripts
```
