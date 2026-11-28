# Security Documentation (Phase 4)

**Project:** Payroll & Attendance Management System
**Stack:** MySQL 8.4.9, Flask 3.x, mysql-connector-python, Werkzeug
**Scope:** local college/university demonstration on Windows. This document describes what is actually implemented, plus honest limitations.

---

## 1. Security goals

| Goal | How it is met |
|---|---|
| Only authenticated users enter the system | Login checks an active `Users` row and verifies a password hash |
| Users only reach pages allowed by their role | Server-side decorators on every protected route |
| Employees only see their own records | Every employee query filters by `session['employee_id']` |
| A request cannot be forged from another site | CSRF token required on every mutating request |
| Databases cannot be manipulated through form input | All values passed to SQL as `%s` parameters |
| Passwords are never readable in storage | Werkzeug PBKDF2-HMAC-SHA256 hashes |
| Payroll runs cannot leave half-written data | Explicit MySQL transactions with commit/rollback |
| Key privileged actions are traceable | `Audit_Log` rows for leave decisions and payroll runs (see Section 9 for limits) |
| Secrets stay out of Git | `.env` is gitignored; no password in SQL or source files |

## 2. Authentication

Implementation: `services/auth_service.py`, `routes/auth.py`.

1. `POST /login` strips whitespace from the username, reads the password, and calls `authenticate()`.
2. `authenticate()` runs a parameterized query against `Users` joined to `Employee`, restricted to `u.is_active = 1`.
3. `check_password_hash(row["password_hash"], password)` verifies the Werkzeug hash. Plaintext passwords are never compared or stored.
4. `last_login` is updated with the current datetime after a successful check.
5. The login route also rejects users whose `employment_status` is not `Active` (HTTP 403).
6. Failed logins return the **generic** message `Invalid username or password.` — the response does not reveal whether a username exists.
7. `start_session()` calls `session.clear()` first, then writes `user_id`, `username`, `role`, `employee_id` and `employee_name`.

Sample password hashes are generated in `database/sample_data.sql` with Werkzeug and are demo-only credentials (`admin` / `Admin@123`, `employee` / `Emp@123`). They are printed in the README for the college demo; a real deployment must replace them.

## 3. Role-based access control (RBAC)

There are two application roles stored in `Users.role`: `HR` and `Employee`.

| Capability | HR | Employee |
|---|---:|---:|
| Login/logout, own profile | Yes | Yes |
| View all employees, add/edit/deactivate | Yes | No |
| View attendance records | All employees via HR page | Own records only |
| Delete attendance records | Yes | No |
| Approve/reject any leave | Yes | No |
| Apply for leave | No (HR uses the employee portal with an employee account) | Yes |
| View/manage salary structures | Yes | No |
| Generate payroll (one or monthly run) | Yes | No |
| Mark payroll paid, view any slip | Yes | No |
| View own salary/payslip | Only through the Employee account | Yes |
| View HR dashboards and five reports | Yes | No |

**Enforcement points**

- `hr_required` and `employee_required` in `services/auth_service.py` wrap every route in `routes/admin.py` and `routes/employee.py`. They are decorators, not template conditionals, so hiding a link in the UI is never the authorization mechanism.
- `role_required()` redirects unauthorized users to `/access-denied` (HTTP 403 page) and unauthenticated users to `/login`.
- In `routes/employee.py`, `_my_id()` reads the ID from the session. URLs never accept an `employee_id` for reading another person's data. The payslip route verifies ownership inside the SQL `WHERE payroll_id = %s AND employee_id = %s`, before rendering anything. This was verified by TC-14 in `documentation/test_cases.md`.
- HR reports and list pages are served only from `/admin/*`; employee pages only from `/employee/*`.

### Database-level roles (defence in depth)

`database/security.sql` creates three MySQL roles:

| Role | Grants |
|---|---|
| `payroll_read_role` | `SELECT` on the five core tables and `Tax_Config` |
| `payroll_write_role` | `SELECT, INSERT, UPDATE` on `Attendance` and `Leave`; `EXECUTE` on the leave decision procedures |
| `payroll_hr_role` | `SELECT, INSERT, UPDATE` on `Employee` and `Salary`; `SELECT, UPDATE` on `Payroll`; `SELECT` on `Audit_Log`; `EXECUTE` on payroll procedures |

No user passwords are in that file. To use it, an administrator creates an application user with a strong password outside version control:

```sql
CREATE USER 'payroll_app'@'localhost' IDENTIFIED BY '<strong-password>';
GRANT 'payroll_read_role', 'payroll_write_role' TO 'payroll_app'@'localhost';
SET DEFAULT ROLE ALL TO 'payroll_app'@'localhost';
```

The Flask demo connects with the local `.env` account, so these MySQL roles are an extra layer for people who open a DB client directly.

## 4. CSRF protection

`app.py` installs two `before_request` handlers:

```python
if "csrf_token" not in session:
    session["csrf_token"] = secrets.token_hex(32)   # 256-bit token

if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf_token", "")
    if not (expected and secrets.compare_digest(sent, expected)):
        ... return redirect(...), 403
```

- A fresh random token is issued per session and injected into every template through a context processor (`{{ csrf_token }}` hidden input).
- `secrets.compare_digest` is constant-time comparison, reducing timing side channels.
- It is global: a new form or route added later is protected by default unless it uses a safe method (`GET`, `HEAD`, `OPTIONS`).
- Failure returns HTTP 403 with a session-expired message.

Limitation: this is the session-token pattern, not a full double-submit-cookie framework. It is appropriate for this app; browser cookie flags below reduce token theft risk.

## 5. SQL injection prevention

- Every value from a request goes through `%s` placeholders (`database.py`, all route/service queries). mysql-connector performs parameter escaping/binding.
- Examples: `WHERE u.username = %s`, `WHERE employee_id = %s`, `INSERT INTO ... VALUES (%s, %s, ...)`.
- Procedure calls also parameterize arguments: `CALL sp_CalculatePayroll(%s, %s, %s, @new_payroll_id, @payroll_message)`.
- `services/leave_service.py` interpolates a procedure name with an f-string, but the only possible values come from an internal whitelist: `"sp_ApproveLeave"` or `"sp_RejectLeave"`. No user-supplied text reaches that string.
- Report filters (`month`, `year`, department) are converted to integers or chosen from fixed department lists by `services/validation.py`; they are then bound as parameters. No user text is concatenated into `ORDER BY` or column names.
- `Leave` is a MySQL reserved word and is always backtick-quoted; this is a correctness fix, not a security technique, but it prevents accidental syntax breakage.

## 6. Session and cookie handling

Configured in `config.py`:

| Setting | Value | Reason |
|---|---|---|
| `SESSION_COOKIE_HTTPONLY` | `True` | JavaScript cannot read the session cookie |
| `SESSION_COOKIE_SAMESITE` | `Lax` | Reduces cross-site request leakage while keeping normal navigation working |
| `PERMANENT_SESSION_LIFETIME` | `3600` seconds | Session expires after one hour |
| `SECRET_KEY` | `SECRET_KEY` env var, else random `secrets.token_hex(32)` | No hardcoded committed signing key |
| `session.clear()` | on login and logout | Prevents session fixation and leftover data |

`SESSION_COOKIE_SECURE` is intentionally not enabled because the local demo runs over plain HTTP on `127.0.0.1`. It must be enabled behind HTTPS in a real deployment.

## 7. Input validation and database constraints

Validation is layered; none of these layers is trusted alone.

1. **Browser:** HTML `required`, `type=date`, `min`, `max` make the demo pleasant.
2. **Flask:** `services/validation.py` validates names, emails (regex), phones, dates, times, statuses, numeric ranges, leave ranges and month/year. Invalid forms re-render with a flash message and no database write.
3. **MySQL constraints:** `PRIMARY KEY`, `FOREIGN KEY ... ON DELETE RESTRICT`, `UNIQUE`, `CHECK`, `ENUM`, `NOT NULL` (see `database/schema.sql`).
4. **Triggers:** duplicate attendance, overlapping approved leave, accepted salary ranges, payroll duplication (see `database/triggers.sql`).
5. **Transactions:** payroll generation commits only when the whole set succeeds (see `services/payroll_service.py`).

Examples of enforced rules: one attendance row per employee per day; no check-out before check-in; `late_minutes` between 0 and 1440; `end_date >= start_date`; positive basic salary and non-negative allowances/deductions; one payroll row per employee per month/year.

## 8. Transactions and integrity

`generate_one()` calls `sp_CalculatePayroll` with output parameters and writes an `Audit_Log` row, then commits. `generate_month()` calls `sp_GenerateMonthlyPayroll` inside `START TRANSACTION`; on any `Error` it rolls back and re-raises, so failed runs leave no partial payroll rows. TC-19 deliberately invokes an invalid month and confirms the payroll count is unchanged.

`sp_ApproveLeave` / `sp_RejectLeave` are also transactional through the service layer (`commit()` on success, `rollback()` on error) while trigger `SIGNAL` statements reject invalid business states.

## 9. Audit logging

`Audit_Log(log_id, user_id, action, entity_type, entity_id, details, created_at)` records the actions that are actually instrumented in this project:

- `LEAVE_APPROVED` and `LEAVE_REJECTED` — written by `sp_ApproveLeave` / `sp_RejectLeave`.
- `PAYROLL_GENERATED` and `PAYROLL_RUN` — written by `services/payroll_service.py`.
- `SEED_DATA` — written by `database/sample_data.sql` during setup.

**Honest limitation:** login, logout, employee CRUD, attendance changes, salary changes and "mark paid" do **not** currently write audit rows, even though the table schema could hold them. The seed data also contains a few illustrative leave-approval entries. Adding those audit writes is future work.

`user_id` uses `ON DELETE SET NULL`, so deleting a user does not erase history. HR can read the log through the database role and it is available for demonstration queries.

## 10. Secrets and version control

- `.env` holds local DB credentials and is listed in `.gitignore`; it must never be committed.
- `database/sample_data.sql` contains PBKDF2 hashes, not plaintext passwords.
- `database/security.sql` contains a `<strong-password>` placeholder, never a real one.
- Demo credentials in `README.md` and on the login page are explicitly fictional and local only.
- `SECRET_KEY` is read from the environment with a random fallback; set a fixed strong value if sessions must survive restarts or run on multiple workers.

## 11. Deployment hardening checklist (for real use, not required for the demo)

1. Enable HTTPS and set `SESSION_COOKIE_SECURE = True`.
2. Replace demo users/passwords; enforce a password policy and rotation.
3. Run Flask behind a production WSGI server (gunicorn/waitress) and a reverse proxy.
4. Use a dedicated MySQL account with least-privilege roles, not `root`.
5. Add login rate limiting / account lockout (e.g. Flask-Limiter) and short-lived CSRF tokens.
6. Add security headers (CSP, X-Content-Type-Options, HSTS) and cookie domain scoping.
7. Move audit log export off the web tier and back up the database.
8. Replace the educational tax rules with reviewed, jurisdiction-specific rules.

## 12. Honest limitations

- No HTTPS locally, no rate limiting, no MFA, no email verification, no password reset flow.
- CSRF is implemented manually rather than with Flask-WTF.
- The demo login page intentionally shows credentials; remove `demo_credentials()` context processor for production.
- Role model is coarse: two roles, no per-department managers or granular permissions.
- Audit log is append-only by convention in app code; a malicious DBA with root access could modify it.
- The app does not implement object-level authorization for every HR record beyond role checks (HR is trusted by design).
- SQL is parameterized, but dynamic report text is validated rather than using an ORM; new queries must follow the same pattern.

**Verification evidence:** `documentation/test_cases.md` TC-13–TC-18 (RBAC/login/logout/ownership), `documentation/test_run_output.txt`, `documentation/smoke_route_output.txt`.
