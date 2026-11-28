# Test Cases and Results (Phase 4)

**Environment:** Windows, Python 3.14, Flask 3.1.3, MySQL 8.4.9, mysql-connector-python 26.10.0
**Command executed:** `python -m unittest tests.test_app -v`
**Result:** `Ran 20 tests ... OK` — 20 test methods cover 21 documented cases; TC-11 and TC-12 share one method, and TC-21 is the extra health check.
**Raw output:** [`test_run_output.txt`](test_run_output.txt) · Route smoke checks: [`smoke_route_output.txt`](smoke_route_output.txt) (25/25 passed)

The "Actual output" column records what the automated test observed (HTTP status and/or database state), not a predicted result.

| Test ID | Scenario | Input | Expected output | Actual output | Status |
|---|---|---|---|---|---|
| TC-01 | Valid employee creation | HR form: `Test Person`, `test.person@novatech.example`, Engineering, Trainee, 2026-01-01 | Redirect 302; exactly one row with that email | 302; DB query returned 1 row (cleaned up after test) | PASS |
| TC-02 | Invalid email | `email=not-an-email` | 400 with “valid email” message | 400; response contained “valid email” | PASS |
| TC-03 | Duplicate email | `rohan.mehta@novatech.example` (already exists) | 400 with “already exists” | 400; response contained “already exists” | PASS |
| TC-04 | Valid attendance | Employee 3, 2026-11-20, Present, 09:05–18:10, late 5 | 302; one row persisted | 302; 1 row found (removed after test) | PASS |
| TC-05 | Duplicate attendance | Same employee/date inserted twice | Second insert rejected; count stays 1 | 302 with trigger message; count = 1 | PASS |
| TC-06 | Check-out earlier than check-in | check_in 18:00, check_out 09:00 | Validation message; no row | Redirect with error; count = 0 | PASS |
| TC-07 | Negative salary | `basic_salary = -100` | Rejected; no negative row | Redirect with error; `COUNT(*) WHERE basic_salary < 0 = 0` | PASS |
| TC-08 | Valid salary calculation | `fn_CalculateGrossSalary(60000,9000)`, `fn_CalculateTax(69000)`, `fn_CalculateNetSalary(69000,1215,1200)` | gross 69000.00, net 66585.00, tax ≥ 0 | gross 69000.00, net 66585.00, tax 1215.00 | PASS |
| TC-09 | Invalid leave date range | Employee applies 2026-12-10 → 2026-12-01 | Redirect with error; no row | Redirect; `COUNT(*) WHERE reason='Invalid range test' = 0` | PASS |
| TC-10 | Overlapping approved leave | New pending leave for employee 3 overlapping 08–10 Sep 2026, then set Approved | MySQL trigger error containing “Overlapping” | `Error 1644 ... Overlapping approved leave already exists` | PASS |
| TC-11 | Duplicate payroll generation | Generate payroll for employee 7, month 11/2026 twice | First id non-null; second null with “already generated” | First returned id; second returned NULL + message | PASS |
| TC-12 | Successful payroll generation | Same first call in TC-11 | Payroll row inserted with calculated amounts | Payroll id returned; row present (cleaned after test) | PASS |
| TC-13 | Employee accesses own salary | Employee login → `/employee/salary` | 200, own records only | 200, page contained “My Salary” | PASS |
| TC-14 | Employee accesses another employee's slip | Employee 2 requests payroll id belonging to another employee | Redirect to access-denied; no data | 302 → `/access-denied` | PASS |
| TC-15 | Employee attempts HR route | Employee 2 → `/admin/dashboard` | 302 to access-denied | 302 → `/access-denied` | PASS |
| TC-16 | HR accesses HR dashboard | Admin login → `/admin/dashboard` | 200 with live statistics | 200; response contained “Total employees” | PASS |
| TC-17 | Invalid login | `admin` / `wrong` from logged-out session | 401 with generic error | 401; “Invalid username or password” | PASS |
| TC-18 | Logout | GET `/logout` after login | 302; no `user_id` in session | 302; session had no `user_id` | PASS |
| TC-19 | Transaction rollback | `generate_one(2, 13, 2026, 1)` — invalid month | Exception raised; no partial rows | Procedure signalled error; payroll count unchanged | PASS |
| TC-20 | Empty report results | Reports page: late marks for Jan 2020 | 200 with genuine empty-state message | 200; “No late arrivals” displayed | PASS |
| TC-21 | Health endpoint (extra) | GET `/health` | 200 with database connected | 200; `{"status":"ok","database":"connected"}` | PASS |

## Additional route smoke checks

25/25 checks passed, covering:

- HR: dashboard, employees list/new/detail/edit, attendance (two filters), leaves (two filters), salary list/edit, payroll (two filters), reports (attendance, late, summary, department, salary slip).
- Mutations: HR approve leave (302), employee leave application (302).
- Employee: dashboard, attendance, leaves, salary, own salary slip.

All smoke-test data changes were reverted by `tests/smoke_routes.py`.

## Bugs found and fixed during testing

1. **`money()` Jinja helper was undefined** — registered it as both a filter and a template global.
2. **Invalid attendance/salary/leave forms re-rendered with 200 instead of redirecting** — added explicit redirects after flash messages.
3. **Test-session leakage** — invalid-login test started from an authenticated session; fixed by logging out first.
4. **Unread MySQL result in `/health`** — consumed `SELECT 1` result before closing the connection.
5. **`Leave` is a MySQL reserved word** — all SQL references use backticks.
6. **CHECK constraint with `CURDATE()` is illegal in MySQL 8** — removed it; validation is done in the app and triggers.

## Not tested / honest limitations

- Real browser interaction was smoke-tested with Selenium screenshots, but no automated visual regression suite was written.
- No load/stress testing or benchmark timings were performed.
- PDF download is implemented through the browser's print dialog, not a server-side PDF library.
