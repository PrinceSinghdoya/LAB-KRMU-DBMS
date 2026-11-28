# Presentation Script

**Project:** Payroll & Attendance Management System
Two ready-to-deliver scripts: a **5-minute** capstone overview and a **10-minute** detailed demonstration. Each slide lists what to show on screen and what to say. Timings are realistic for a live demo on the seeded database.

**Before you start:** run `python setup_db.py`, then `python app.py`, open `http://127.0.0.1:5000`, and keep MySQL Workbench open with `USE payroll_attendance_db;` ready. Demo logins: `admin / Admin@123` and `employee / Emp@123`.

---

# Part 1 — 5-minute presentation (8 slides)

## Slide 1 — Title (0:00–0:25)

**On screen:** Project title, your name/roll number, guide name, "DBMS Capstone — MySQL 8 + Flask".

**Say:**
> Good morning/afternoon. I am presenting the Payroll and Attendance Management System, a five-phase DBMS capstone built on MySQL 8 and Flask. It replaces manual spreadsheets with one normalized database, stored business logic, role-based access and a working web interface. All people and data in the demo are fictional.

## Slide 2 — Problem and objectives (0:25–1:00)

**On screen:** five bullets: duplicate attendance, untracked leave, overwritten salary, duplicate payroll, salary visible to everyone.

**Say:**
> Our fictional company, NovaTech Solutions, kept attendance in one sheet, leave in email and salary in another file. That caused duplicate records, inconsistent tax, double payroll and poor privacy. Our objective was to model the domain in 3NF, enforce rules inside MySQL, generate payroll atomically, provide five reports, and add a secure web portal.

## Slide 3 — Architecture and ER model (1:00–1:40)

**On screen:** `diagrams/ER_Diagram.png` plus a small layered diagram: Browser → Flask routes → services → MySQL.

**Say:**
> The five core entities are Employee, Attendance, Leave, Salary and Payroll. Employee has a one-to-many relationship with each of the other four; Salary also links to Payroll because a payslip records which salary structure was used. Users and Audit_Log support authentication and accountability. The Phase 1 schema never changes in later phases; we only add routines, data, indexes, security and the UI.

## Slide 4 — Database logic (1:40–2:30)

**On screen:** names of three functions, four procedures, eight triggers; or show `database/procedures.sql` briefly.

**Say:**
> Calculations live in the database. Three functions compute gross salary, an educational configurable tax and net salary. Four procedures handle single payroll, monthly payroll and leave approval/rejection. Eight BEFORE triggers reject invalid salary, attendance, leave and payroll rows using SIGNAL with readable errors, so even a direct Workbench user cannot break business rules.

## Slide 5 — Performance and reports (2:30–3:10)

**On screen:** the before/after `EXPLAIN` lines from `documentation/query_optimization.md`.

**Say:**
> We wrote five SQL reports: monthly attendance, salary slip, late marks, payroll summary and department payroll. To make them efficient we added purpose-built indexes. Here is real EXPLAIN output from MySQL: before the index the late-marks query used type ALL and examined an estimated 650 rows; after adding `idx_attendance_date` it used type range with about 50 estimated rows. These are optimizer estimates, not invented speed percentages.

## Slide 6 — Security (3:10–3:45)

**On screen:** bullet list: PBKDF2 hashes, RBAC, CSRF, parameterized SQL, session flags, audit log.

**Say:**
> Security is server-side. Passwords are stored as Werkzeug PBKDF2 hashes, never plaintext. Every protected route checks the role in a decorator; employee queries filter by the session employee ID. All mutating requests require a CSRF token, all values are bound as SQL parameters, and cookies are HttpOnly and SameSite Lax. Leave decisions and payroll runs are written to Audit_Log.

## Slide 7 — Live demo (3:45–4:35)

**On screen:** browser, not slides.

**Do this quickly:**
1. Log in as `admin` → show dashboard counts and charts.
2. Open Attendance → add or point to one record; mention duplicate prevention.
3. Open Payroll → run a month → show the success message and summary totals.
4. Log out, log in as `employee` → show only that person's salary page.
5. Type `/admin/dashboard` → show Access Denied.

**Say:**
> I will now show the running system. Notice the dashboard numbers come directly from MySQL. Payroll generation uses a transaction, so a failure rolls everything back. As an employee I can only see my own records, and an HR URL is denied by the server, not just hidden in the menu.

## Slide 8 — Results and conclusion (4:35–5:00)

**On screen:** "20 test methods / 21 cases OK · 25/25 routes · 14 screenshots · 3NF · MySQL 8.4.9".

**Say:**
> The project was verified with 20 automated test methods covering 21 documented cases and 25 route smoke checks, all passing, plus genuine browser screenshots. Limitations are documented honestly: no HTTPS or rate limiting locally, educational tax rules and browser-based PDF printing. Overall, the database carries the correctness while Flask provides a usable, secure interface. Thank you.

---

# Part 2 — 10-minute presentation (13 slides)

## Slide 1 — Title (0:00–0:30)

**On screen:** title, team details, stack badges (MySQL 8.4.9, Flask 3, Bootstrap 5, Chart.js).

**Say:**
> Good morning/afternoon. This is our DBMS capstone: a Payroll and Attendance Management System for a fictional IT firm. It integrates all five project phases into one working application. I will first explain the design, then demonstrate HR and employee workflows, and finish with testing and results.

## Slide 2 — Problem statement (0:30–1:15)

**On screen:** the six problems from Section 4 of `PROJECT_REPORT.md`.

**Say:**
> Manual HR files create six concrete issues: duplicate attendance dates, unverified check-in times, email-only leave approvals with no overlap check, overwritten salary structures, duplicate payroll for a month, and salary data visible to all staff. Each issue maps to a specific database rule in our solution.

## Slide 3 — Objectives and scope (1:15–1:55)

**On screen:** objectives list; in/out of scope split.

**Say:**
> Our objectives were: 3NF design, constraints plus triggers plus routines for correctness, atomic payroll, five reports with index evidence, security, and a responsive UI. We explicitly excluded statutory tax, bank integration, biometrics and load testing, and we state that clearly in the report.

## Slide 4 — ER diagram and relational schema (1:55–2:50)

**On screen:** ER diagram; then the six main relations.

**Say:**
> Here is the ER model. Employee is the parent of Attendance, Leave, Salary and Payroll; Users links one-to-one to Employee; Audit_Log records actions by user. In the relational schema every table has a surrogate primary key, and the natural business keys — email, employee-plus-date, employee-plus-effective-date and employee-plus-year-month — are UNIQUE constraints. `Leave` is a MySQL reserved word, so every reference uses backticks.

## Slide 5 — Normalization (2:50–3:35)

**On screen:** UNF → 1NF → 2NF → 3NF flow; snapshot exception callout.

**Say:**
> We started from an unnormalized spreadsheet view. 1NF removed repeating attendance columns by giving each day a row. 2NF was achieved with surrogate keys so no attribute depends on part of a composite key. 3NF moved tax parameters into Tax_Config and kept department and designation as single-valued employee attributes. One deliberate exception is payroll amounts: they are snapshots, so a later salary change cannot rewrite a historical payslip.

## Slide 6 — Stored functions and procedures (3:35–4:30)

**On screen:** code snippet from `functions.sql` tax rule; procedure names with one-line purposes.

**Say:**
> Gross salary is basic plus allowances. Tax uses configurable parameters from Tax_Config: a standard deduction percentage, a tax-free limit and a flat rate — this is an educational example only. Net salary is gross minus tax minus deductions, floored at zero. `sp_CalculatePayroll` validates the employee and period, finds the salary effective on the first of the month, computes the three values and inserts one row. `sp_GenerateMonthlyPayroll` loops over active employees in one transaction.

## Slide 7 — Triggers and transactions (4:30–5:20)

**On screen:** trigger names grouped by table; commit/rollback flow.

**Say:**
> Eight triggers defend the database. Salary triggers reject negative values; attendance triggers prevent duplicates, future dates and bad time order; leave triggers check ranges and overlapping approvals; payroll triggers verify periods, amounts and that the salary row belongs to the employee. All use SIGNAL 45000 with readable messages that the UI displays. The monthly procedure uses an EXIT handler that rolls back the entire run if any row fails.

## Slide 8 — Reports and query optimization (5:20–6:20)

**On screen:** five report titles; real EXPLAIN before/after block.

**Say:**
> The five reports answer monthly attendance, one salary slip, late marks, payroll summary and department payroll totals. The app executes parameterized versions of the same queries. For optimization we kept indexes out of `schema.sql` so we could capture a genuine before plan: type ALL, 650 estimated rows. After adding `idx_attendance_date`, MySQL chose type range and about 50 rows. The leave overlap query is a covering index example and the summary uses `idx_payroll_period`.

## Slide 9 — Security (6:20–7:10)

**On screen:** RBAC matrix; CSRF snippet.

**Say:**
> Authentication reads an active user and verifies a PBKDF2 hash with a generic error for failures. RBAC uses server-side decorators: HR routes and employee routes are separate, and no template hiding is trusted. Employee data is filtered by the session ID, including a SQL ownership check on payslips. Every POST must carry a random CSRF token compared in constant time. All SQL values are parameters, cookies are HttpOnly and SameSite Lax, sessions expire in an hour, and MySQL roles add a second access-control layer.

## Slide 10 — Live HR demo (7:10–8:30)

**On screen:** browser, logged in as admin.

**Do:** dashboard → employees list and detail → attendance filter → leave approval → salary revision → generate payroll → payroll summary → print slip.

**Say:**
> I'm logged in as HR. The dashboard counts and charts are live queries. I can search and filter employees, inspect attendance and approve a pending leave. I can add a salary revision while preserving history. Now I generate payroll for a month: the procedure calculates every active employee in one transaction, and the success message reports generated and skipped counts. Finally I open a salary slip, which is print-ready for PDF export.

## Slide 11 — Live employee demo (8:30–9:10)

**On screen:** browser, logged in as employee.

**Do:** employee dashboard → apply leave → own attendance → own salary → own slip → attempt `/admin/dashboard`.

**Say:**
> Now I'm an employee. I see only my own dashboard, attendance, leave and salary. I can submit a leave application, but approval belongs to HR. If I try to open a payslip that is not mine, or an HR URL, the server redirects me to Access Denied — the data is never rendered.

## Slide 12 — Testing and evidence (9:10–9:45)

**On screen:** command output from `test_run_output.txt` and smoke output.

**Say:**
> Verification is reproducible: `python -m unittest tests.test_app -v` runs 20 test methods covering 21 cases and all pass; `python -m tests.smoke_routes` checks 25 routes and all pass. We also fixed six real bugs found during testing, including a missing Jinja helper, session leakage, an unread result and illegal use of CURDATE in a CHECK. Fourteen screenshots were captured in a real browser; no evidence was fabricated.

## Slide 13 — Conclusion (9:45–10:00)

**On screen:** "Database-centric design · Secure by default · Verified".

**Say:**
> To conclude, this project shows how a well-designed relational database can enforce most business rules while a Flask front end delivers usability and security. All five phases are integrated and documented, and every claim is backed by code, tests or captured output. Limitations and future work are listed in the report. Thank you — I'm happy to take questions.

---

## Demo safety tips

- Use the seeded 2026 months for reports; selecting a future month gives an honest empty state.
- Avoid deleting seed employees — foreign keys use `ON DELETE RESTRICT`.
- If you change data during the demo, restore with `python setup_db.py` afterwards.
- Keep `screenshots/` open as a backup if the live demo fails.
- Do not show `.env` on screen; demo credentials are already intentionally published in the README.

## Likely quick questions after the talk

- **Why not use a PDF library?** Browser print is dependency-free and produces a genuine PDF via Save as PDF; server-side export is future work.
- **Is the tax real?** No, it is a configurable educational example and clearly labelled as such.
- **Why store payroll totals?** Historical snapshots prevent old payslips changing when salary or tax config changes.
- **Can an employee see someone else's slip?** No; ownership is checked in SQL and verified by test TC-14.
