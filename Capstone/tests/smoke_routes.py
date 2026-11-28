"""Smoke-test every page and mutation route against the live database."""

from app import create_app

app = create_app()
app.config["TESTING"] = True
client = app.test_client()


def post(path, data):
    with client.session_transaction() as sess:
        token = sess.get("csrf_token", "smoke-token")
        sess["csrf_token"] = token
    payload = {"csrf_token": token, **data}
    return client.post(path, data=payload)


def check(path, expected=200):
    response = client.get(path)
    ok = response.status_code == expected
    print(("PASS" if ok else "FAIL"), response.status_code, path)
    if not ok:
        print(response.data[:800].decode("utf-8", "replace"))
    return ok


results = []
with client.session_transaction() as sess:
    sess["csrf_token"] = "smoke-token"
post("/login", {"username": "admin", "password": "Admin@123"})

hr_pages = [
    "/admin/dashboard", "/admin/employees", "/admin/employees/new",
    "/admin/employees/2", "/admin/employees/2/edit",
    "/admin/attendance", "/admin/attendance?month=10&year=2026",
    "/admin/leaves", "/admin/leaves?status=Approved",
    "/admin/salary", "/admin/salary/1/edit",
    "/admin/payroll", "/admin/payroll?month=10&year=2026",
    "/admin/reports?type=attendance&month=10&year=2026",
    "/admin/reports?type=late&month=10&year=2026",
    "/admin/reports?type=summary&month=10&year=2026",
    "/admin/reports?type=department&month=10&year=2026",
    "/admin/reports?type=slip&month=10&year=2026&employee_id=2",
]
results += [check(p) for p in hr_pages]

# Mutation routes that do not permanently alter the seeded demo data.
r = post("/admin/leaves", {"leave_id": 10, "decision": "approve", "decided_by": 1})
print("PASS" if r.status_code == 302 else "FAIL", r.status_code, "approve leave")
results.append(r.status_code == 302)
client.get("/logout")

with client.session_transaction() as sess:
    sess["csrf_token"] = "smoke-token"
post("/login", {"username": "employee", "password": "Emp@123"})
emp_pages = [
    "/employee/dashboard", "/employee/attendance", "/employee/leaves",
    "/employee/salary", "/employee/payroll/2/slip",
]
results += [check(p) for p in emp_pages]
r = post("/employee/leaves", {
    "start_date": "2026-12-14", "end_date": "2026-12-15",
    "leave_type": "Casual", "reason": "Smoke test request",
})
print("PASS" if r.status_code == 302 else "FAIL", r.status_code, "employee leave apply")
results.append(r.status_code == 302)

from database import execute  # noqa: E402 - cleanup after route checks

with app.app_context():
    execute(
        "UPDATE `Leave` SET leave_status='Pending', decided_at=NULL, decided_by=NULL WHERE leave_id=10"
    )
    execute("DELETE FROM `Leave` WHERE reason='Smoke test request'")
    execute("DELETE FROM Audit_Log WHERE entity_type='Leave' AND entity_id=10")

print(f"\n{sum(results)}/{len(results)} route checks passed")
