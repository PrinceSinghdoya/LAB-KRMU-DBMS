# Testing Documentation

## 1. Testing strategy

| Level | What was tested | How |
|---|---|---|
| Schema | Tables, constraints, routines, triggers, sample data | `python setup_db.py` executes every SQL file; errors stop the run |
| Unit / function | `fn_CalculateGrossSalary`, `fn_CalculateTax`, `fn_CalculateNetSalary` | SQL SELECT inside `tests/test_app.py` (TC-08) |
| Procedure | Payroll generation, duplicate prevention, transaction rollback | Flask test client + real MySQL (TC-11, TC-12, TC-19) |
| Trigger | Negative salary, duplicate attendance, invalid times, leave overlap | HTTP requests and direct SQL (TC-05, TC-06, TC-07, TC-10) |
| Integration | Flask routes → services → MySQL | `python -m unittest tests.test_app -v` |
| UI smoke | Every page renders and mutations redirect | `python -m tests.smoke_routes` |
| Visual | Real browser rendering and screenshot capture | `python -m tests.capture_screenshots` |
| Query plan | Index before/after | `EXPLAIN`, recorded in `query_optimization.md` |

No mock database is used: all tests connect to the same MySQL database as the application.

## 2. Running the tests

```powershell
# From the project root, with .env configured and database loaded
python -m unittest tests.test_app -v
python -m tests.smoke_routes

# Optional: recapture screenshots while python app.py is running
python -m tests.capture_screenshots
```

Tests clean up the rows they create. If a test run is interrupted, reload the demo data:

```powershell
python setup_db.py --only database/sample_data.sql
```

## 3. Test identity and isolation

- Two login accounts are used: `admin` (HR) and `employee` (employee id 2).
- The test client starts each login from a cleared session so results are independent of test order.
- New rows use distinctive values (`test.person@novatech.example`, `Smoke test request`) and are deleted afterwards.
- Payroll tests use month 11/2026, which is not part of the seeded three-month dataset.

## 4. Coverage matrix

| Requirement | Covered by |
|---|---|
| Employee CRUD and validation | TC-01, TC-02, TC-03; smoke routes |
| Attendance rules | TC-04, TC-05, TC-06 |
| Salary rules and calculation | TC-07, TC-08 |
| Leave workflow | TC-09, TC-10; smoke approve/application |
| Payroll generation and duplicates | TC-11, TC-12, TC-19 |
| RBAC | TC-13, TC-14, TC-15, TC-16 |
| Authentication | TC-17, TC-18 |
| Reports / empty states | TC-20; smoke reports |
| System health | TC-21 |
| Index optimisation | `query_optimization.md` |
| UI rendering | 25/25 smoke route checks; 14 screenshots |

## 5. Actual results

- `python -m unittest tests.test_app -v` → **20 test methods, OK** (~9 s), covering the 21 documented cases (TC-11 and TC-12 share one method).
- `python -m tests.smoke_routes` → **25/25 route checks passed**.
- Screenshot automation produced 14 genuine PNG files in `screenshots/`.

See [`test_cases.md`](test_cases.md) for the 20 required case-by-case results and [`test_run_output.txt`](test_run_output.txt) for raw output.

## 6. Defect log

| # | Defect | Root cause | Fix | Retest |
|---|---|---|---|---|
| 1 | `money` undefined in templates | Called as a function while only registered as a filter | Registered as filter **and** global | All pages 200 |
| 2 | Invalid forms returned 200 | Missing redirect after flash | Added redirect in attendance/salary/employee-leave POST handlers | TC-06, 07, 09 pass |
| 3 | Invalid-login test order dependence | Previous test left an authenticated session | Logout before invalid-login POST | TC-17 passes |
| 4 | `/health` teardown error | `SELECT 1` result not consumed | `cursor.fetchall()` before close | TC-21 passes |
| 5 | `DROP TABLE ... Leave` syntax error | `LEAVE` is a MySQL reserved word | Backticked all table references | Setup passes |
| 6 | CHECK with `CURDATE()` rejected | MySQL disallows non-deterministic functions in CHECK | Removed; validated in app/triggers | Setup passes |

## 7. Known limitations of the test suite

- Browser screenshots verify rendering, not accessibility or cross-browser compatibility.
- No automated CSRF-negative test is included in the 20 required cases, but CSRF is enforced globally in `app.py` and every form includes a token.
- Performance is evaluated with `EXPLAIN` plans rather than measured timings; no numbers were invented.
