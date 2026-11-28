# Schema Documentation (Phase 1)

**Project:** Payroll & Attendance Management System for NovaTech Solutions (fictional)
**Database:** MySQL 8.0+ · `payroll_attendance_db`
**Author:** DBMS Capstone Project

This document describes the logical and physical schema. The same schema is used unchanged by Phases 2–5.

---

## 1. Entities and attributes

### Core entity 1 — `Employee`

| Attribute | Type | Constraints | Meaning |
|---|---|---|---|
| `employee_id` | INT | PK, AUTO_INCREMENT | Surrogate identifier |
| `employee_name` | VARCHAR(100) | NOT NULL, non-empty | Full name |
| `email` | VARCHAR(120) | NOT NULL, UNIQUE, format check | Official email / login identity |
| `phone` | VARCHAR(20) | NULL | Contact number |
| `department` | VARCHAR(60) | NOT NULL | Department name |
| `designation` | VARCHAR(80) | NOT NULL | Job title |
| `joining_date` | DATE | NOT NULL | Date of joining |
| `employment_status` | ENUM('Active','Inactive') | NOT NULL, DEFAULT 'Active' | Payroll eligibility flag |
| `created_at`, `updated_at` | DATETIME | Auto timestamps | Audit metadata |

### Core entity 2 — `Attendance`

| Attribute | Type | Constraints | Meaning |
|---|---|---|---|
| `attendance_id` | INT | PK, AUTO_INCREMENT | Surrogate identifier |
| `employee_id` | INT | FK → Employee, NOT NULL | Owner of the record |
| `attendance_date` | DATE | NOT NULL | Attendance date |
| `check_in`, `check_out` | TIME | NULL, `check_out >= check_in` | Shift timings |
| `status` | ENUM('Present','Absent','Leave','HalfDay') | NOT NULL, DEFAULT 'Present' | Daily status |
| `late_minutes` | INT | NOT NULL, DEFAULT 0, CHECK 0–1440 | Late arrival measure |
| `remarks` | VARCHAR(200) | NULL | Optional note |

**Business key:** `(employee_id, attendance_date)` is UNIQUE — one record per employee per day.

### Core entity 3 — `Leave`

| Attribute | Type | Constraints | Meaning |
|---|---|---|---|
| `leave_id` | INT | PK, AUTO_INCREMENT | Surrogate identifier |
| `employee_id` | INT | FK → Employee, NOT NULL | Applicant |
| `start_date`, `end_date` | DATE | NOT NULL, `end_date >= start_date` | Leave period |
| `leave_type` | ENUM('Casual','Sick','Earned','Unpaid') | NOT NULL, DEFAULT 'Casual' | Category |
| `leave_status` | ENUM('Pending','Approved','Rejected') | NOT NULL, DEFAULT 'Pending' | Workflow state |
| `reason` | VARCHAR(500) | NOT NULL, non-empty | Explanation |
| `applied_at`, `decided_at` | DATETIME | Auto / NULL | Workflow timestamps |
| `decided_by` | INT | FK → Users, NULL | HR user who decided |

### Core entity 4 — `Salary`

| Attribute | Type | Constraints | Meaning |
|---|---|---|---|
| `salary_id` | INT | PK, AUTO_INCREMENT | Surrogate identifier |
| `employee_id` | INT | FK → Employee, NOT NULL | Owner |
| `basic_salary` | DECIMAL(12,2) | NOT NULL, > 0 | Base pay |
| `allowances` | DECIMAL(12,2) | NOT NULL, ≥ 0, DEFAULT 0 | Additions |
| `deductions` | DECIMAL(12,2) | NOT NULL, ≥ 0, DEFAULT 0 | Other deductions |
| `effective_from`, `effective_to` | DATE | NOT NULL / NULL, `to >= from` | Validity period |

`UNIQUE (employee_id, effective_from)` prevents two structures starting on the same date. Salary history allows an employee to have many salary records over time.

### Core entity 5 — `Payroll`

| Attribute | Type | Constraints | Meaning |
|---|---|---|---|
| `payroll_id` | INT | PK, AUTO_INCREMENT | Surrogate identifier |
| `employee_id` | INT | FK → Employee, NOT NULL | Earner |
| `salary_id` | INT | FK → Salary, NOT NULL | Structure used |
| `month`, `year` | TINYINT / SMALLINT | CHECK 1–12 / 2000–2100 | Payroll period |
| `gross_salary` | DECIMAL(12,2) | NOT NULL, ≥ 0 | basic + allowances |
| `tax_amount` | DECIMAL(12,2) | NOT NULL, ≥ 0 | Educational tax |
| `total_deductions` | DECIMAL(12,2) | NOT NULL, ≥ 0 | Salary deductions |
| `net_salary` | DECIMAL(12,2) | NOT NULL, ≥ 0 | gross − tax − deductions |
| `payment_status` | ENUM('Pending','Paid') | DEFAULT 'Pending' | Payment state |
| `generated_at` | DATETIME | DEFAULT CURRENT_TIMESTAMP | Generation time |

`UNIQUE (employee_id, year, month)` prevents duplicate payroll.

> **Why are gross/tax/net stored although they can be calculated?** They are a deliberate *historical snapshot* of the calculation performed at generation time. `Salary` rows may be edited later; a payslip must not change retroactively. These values are therefore facts about the payroll event, not redundant copies of live mutable data. Revenue reports also read them directly without recalculating functions for thousands of rows.

### Supporting tables (not core entities)

| Table | Purpose |
|---|---|
| `Users` | Login credentials, role (`HR` / `Employee`), active flag, link to `Employee` (1:1) |
| `Audit_Log` | Records privileged actions (leave decisions, payroll runs, seed operations) |
| `Tax_Config` | Single-row configurable educational tax parameters |

---

## 2. Relationships and cardinalities

| Relationship | Cardinality | Implementation |
|---|---|---|
| Employee → Attendance | 1 : N | `Attendance.employee_id` FK |
| Employee → Leave | 1 : N | `Leave.employee_id` FK |
| Employee → Salary | 1 : N | `Salary.employee_id` FK |
| Employee → Payroll | 1 : N | `Payroll.employee_id` FK |
| Salary → Payroll | 1 : N | `Payroll.salary_id` FK |
| Employee → Users | 1 : 0..1 | `Users.employee_id` UNIQUE FK |
| Users → Leave (decision) | 1 : 0..N | `Leave.decided_by` FK |
| Users → Audit_Log | 1 : 0..N | `Audit_Log.user_id` FK |
| Tax_Config → Payroll | 1 : N | Logical: function reads config row 1 |

All foreign keys use `ON DELETE RESTRICT ON UPDATE CASCADE` (except `Audit_Log.user_id` → `ON DELETE SET NULL`) so historical records cannot be orphaned by deleting an employee.

Diagram: [`diagrams/ER_Diagram.png`](diagrams/ER_Diagram.png) · [`diagrams/ER_Diagram.mmd`](diagrams/ER_Diagram.mmd)

---

## 3. Normalization walkthrough

### UNF (Unnormalized Form)

A single "staff register" spreadsheet contained repeating groups:

```
employee | dept | designation | salary_1..salary_n | attend_date_1..attend_date_n
         | leave_start_1..leave_start_n | leave_end_1..leave_end_n | ...
```

Problems: repeating groups, multiple facts per cell, update anomalies, duplicated employee details, no stable keys.

### 1NF

- Removed repeating groups: each attendance day, leave request, salary revision and payroll row became its own row.
- Every column holds a single atomic value.
- Each table has a primary key (`employee_id`, `attendance_id`, `leave_id`, `salary_id`, `payroll_id`).
- Result: `Employee`, `Attendance`, `Leave`, `Salary`, `Payroll`.

### 2NF

- All non-key attributes depend on the **whole** primary key, not part of it.
- The naturally composite keys `(employee_id, attendance_date)` and `(employee_id, year, month)` were retained as UNIQUE business keys while a single-column surrogate PK was introduced. This avoids partial dependency problems and simplifies foreign keys.
- Employee name/department/designation appear only in `Employee`; other tables store only `employee_id`.

### 3NF

- No transitive dependencies between non-key attributes:
  - `department` and `designation` are single-valued attributes of `Employee` (not determined by another non-key column).
  - `Attendance.late_minutes` is a measured fact on that day's row, not derived from an unrelated attribute.
  - `Payroll.gross_salary`, `tax_amount` and `net_salary` are time-stamped calculation results belonging to the payroll event. They are not derived from the *current* `Salary` row, so there is no transitive dependency on mutable data.
- `Tax_Config` isolates tax parameters so changing the rule does not require editing functions or payroll rows.
- Enums replace lookup strings where the domain is small and stable.

**Conclusion:** the final schema is in 3NF while keeping the intentionally denormalized *snapshot* values required for audit-correct payslips.

---

## 4. Constraints and integrity

- Primary keys on all tables; unique keys on email, attendance day, salary effective date and payroll period.
- Foreign keys enforce referential integrity across all 1:N relationships.
- `NOT NULL` on every required business attribute.
- `CHECK` constraints for salary positivity, attendance late range, time ordering, leave date order, payroll month/year and non-negative money.
- `ENUM` constraints for status-like attributes.
- Triggers provide friendly `SIGNAL SQLSTATE '45000'` errors for negative salary, duplicate/invalid attendance, invalid leave ranges, overlapping approved leave and invalid payroll.
- Stored procedures prevent duplicate payroll and enforce workflow transitions.

---

## 5. Index strategy

| Index | Why it exists |
|---|---|
| `uq_employee_email` | Login/lookup by email and uniqueness |
| `uq_attendance_employee_date` | Duplicate prevention and employee history |
| `idx_attendance_date` | Monthly attendance and late-marks reports filtered by date |
| `idx_leave_employee_dates` | Overlap checks and leave history |
| `idx_leave_status` | HR pending queue |
| `idx_salary_employee` | Effective salary lookup for a month |
| `idx_payroll_employee_period` | Employee slip lookup and duplicate check |
| `idx_payroll_period` | Payroll summary / department report grouped by month |
| `idx_audit_created` | Recent-activity queries |

See [`documentation/query_optimization.md`](documentation/query_optimization.md) for actual `EXPLAIN` output.
