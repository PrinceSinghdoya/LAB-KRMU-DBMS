# Query Optimization and Indexing (Phase 3)

All plans below were **actually executed** on MySQL 8.4.9 with the 650-row sample dataset. They are stored verbatim in [`explain_actual_output.txt`](explain_actual_output.txt). No benchmark timings or made-up percentages are reported.

## 1. Indexes created

| Index | Table / columns | Query it supports | Why |
|---|---|---|---|
| `idx_attendance_date` | `Attendance(attendance_date)` | Monthly attendance + late marks filtered by a date window | Avoids full table scan when the filter is on date, not employee |
| `uq_attendance_employee_date` | `Attendance(employee_id, attendance_date)` | Duplicate check and employee history | Enforces uniqueness and supports `(employee, date)` lookups |
| `idx_leave_employee_dates` | `Leave(employee_id, start_date, end_date)` | Overlap check for approved leave | Covering index for range predicates |
| `idx_leave_status` | `Leave(leave_status)` | HR pending queue | Low-cardinality but heavily used filter |
| `idx_salary_employee` | `Salary(employee_id, effective_from)` | Effective salary for a payroll month | Supports `ORDER BY effective_from DESC LIMIT 1` |
| `idx_payroll_employee_period` | `Payroll(employee_id, year, month)` | Duplicate prevention and employee slips | Matches the UNIQUE business key access path |
| `idx_payroll_period` | `Payroll(year, month)` | Payroll summary and department report | Grouped reporting across all employees |
| `idx_audit_created` | `Audit_Log(created_at)` | Recent activity | Time-range reporting |

Deliberately **not** indexed: `status`, `payment_status`, `designation` on small tables where a full scan is cheaper than an extra index, and every FK column that MySQL already indexes automatically when the constraint is created.

## 2. Demonstration: attendance late-marks report

### Report query

```sql
SELECT a.attendance_id, a.employee_id, a.attendance_date, a.late_minutes
FROM Attendance a
WHERE a.attendance_date BETWEEN '2026-10-05' AND '2026-10-09'
  AND a.late_minutes > 0;
```

### Step 1 — query without the index

```sql
DROP INDEX idx_attendance_date ON Attendance;
EXPLAIN SELECT ... ;   -- same query as above
```

**Actual plan (before):**

```
id=1 | select_type=SIMPLE | table=a | type=ALL | possible_keys=None | key=None
rows=650 | filtered=3.7 | Extra=Using where
```

Interpretation: `type=ALL` means a full table scan. All 650 rows were examined to find the small date window.

### Step 2 — create the index

```sql
CREATE INDEX idx_attendance_date ON Attendance (attendance_date);
```

(from `database/indexes.sql`)

### Step 3 — query with the index

**Actual plan (after):**

```
id=1 | select_type=SIMPLE | table=a | type=range
possible_keys=idx_attendance_date | key=idx_attendance_date | key_len=3
rows=50 | filtered=33.33 | Extra=Using index condition; Using where
```

Interpretation: `type=range` and `key=idx_attendance_date` show the optimizer used the B-tree to read only rows in the date window. `Using index condition` means the `late_minutes > 0` predicate was pushed down to the index/engine where possible. The estimated examined rows dropped from 650 to 50 in this small dataset; on a production-sized table the difference is proportionally larger.

> **Honesty note:** `rows` is MySQL's estimate, not a measured runtime. We did not fabricate milliseconds or throughput numbers. To measure real time, run `SET profiling = 1; ... SHOW PROFILES;` or use `EXPLAIN ANALYZE` on your own machine.

## 3. Payroll summary plan (index in use)

```sql
EXPLAIN SELECT year, month, SUM(gross_salary), SUM(tax_amount), SUM(net_salary)
FROM Payroll WHERE year = 2026 AND month = 10 GROUP BY year, month;
```

**Actual plan:**

```
id=1 | select_type=SIMPLE | table=Payroll | type=ref
possible_keys=uq_payroll_employee_period,idx_payroll_employee_period,idx_payroll_period
key=idx_payroll_period | key_len=3 | ref=const,const | rows=10 | Extra=None
```

The composite `(year, month)` index lets the summary read exactly the 10 rows for the requested period instead of scanning all 30 stored payroll rows (which would grow to thousands in real use).

## 4. Leave-overlap plan

```sql
EXPLAIN SELECT employee_id, start_date, end_date
FROM `Leave`
WHERE employee_id = 2 AND start_date <= '2026-10-31' AND end_date >= '2026-10-01';
```

**Actual plan:**

```
id=1 | select_type=SIMPLE | table=Leave | type=range
possible_keys=idx_leave_employee_dates | key=idx_leave_employee_dates
key_len=7 | rows=1 | Extra=Using where; Using index
```

`Using index` means the query was answered from the index without reading full table rows (a covering index), which directly benefits the overlap trigger and the leave report.

## 5. How to reproduce

```powershell
# 1. Rebuild the database with indexes FIRST
python setup_db.py

# 2. In MySQL Workbench, run:
DROP INDEX idx_attendance_date ON Attendance;
EXPLAIN SELECT a.attendance_id, a.employee_id, a.attendance_date, a.late_minutes
FROM Attendance a
WHERE a.attendance_date BETWEEN '2026-10-05' AND '2026-10-09'
  AND a.late_minutes > 0;

# 3. Restore and compare
python setup_db.py --only database/indexes.sql
EXPLAIN SELECT ... same query ...;

# 4. Optional measured timing
SET profiling = 1;
SELECT ... same query ...;
SHOW PROFILES;
```

## 6. Why no pointless indexes

- MySQL automatically indexes foreign-key columns; we did not add duplicates.
- `idx_attendance_date` is not redundant with `(employee_id, attendance_date)` because the leftmost column differs: date-only filters cannot use the composite index efficiently.
- The optimizer may choose a full scan on tiny tables (it did for a whole-month window on 650 rows). That is correct behaviour, not a failed index; the index becomes decisive as data grows.
