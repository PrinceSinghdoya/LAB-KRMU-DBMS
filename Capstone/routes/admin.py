"""HR/Admin routes. Every route is protected by server-side role checks."""

from __future__ import annotations

import datetime as dt

from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from mysql.connector import Error

from database import execute, fetchall, fetchone
from services import report_service
from services.auth_service import hr_required
from services.leave_service import decide_leave
from services.payroll_service import generate_month, generate_one, mark_paid
from services.validation import (
    valid_period,
    validate_attendance,
    validate_employee,
    validate_salary,
)

admin = Blueprint("admin", __name__, url_prefix="/admin")

DEPARTMENTS = ["Engineering", "HR", "Finance", "Marketing", "Operations", "Support"]
PAGE_SIZE = 10


def _period() -> tuple[int, int]:
    today = dt.date.today()
    month, year, error = valid_period(
        request.args.get("month", today.month), request.args.get("year", today.year)
    )
    if error:
        flash(error, "warning")
    return month, year


def _human_error(exc: Error) -> str:
    """Show the MySQL trigger message instead of a generic DB error."""
    return getattr(exc, "msg", str(exc))


# ----------------------------------------------------------------------
# Dashboard
# ----------------------------------------------------------------------
@admin.route("/dashboard")
@hr_required
def dashboard():
    stats = report_service.dashboard_stats()
    year = dt.date.today().year
    return render_template(
        "admin_dashboard.html",
        stats=stats,
        attendance_trend=report_service.monthly_attendance_trend(year),
        payroll_trend=report_service.payroll_trend(year),
        departments=report_service.department_distribution(),
        pending_leaves=fetchall(
            """SELECT l.leave_id, l.start_date, l.end_date, l.leave_type, l.reason,
                      e.employee_name, e.department
                 FROM `Leave` l JOIN Employee e ON e.employee_id = l.employee_id
                WHERE l.leave_status = 'Pending'
                ORDER BY l.applied_at DESC LIMIT 5"""
        ),
        year=year,
    )


# ----------------------------------------------------------------------
# Employee management
# ----------------------------------------------------------------------
@admin.route("/employees")
@hr_required
def employees():
    search = (request.args.get("search") or "").strip()
    department = request.args.get("department") or ""
    page = max(1, int(request.args.get("page", 1) or 1))

    where, params = ["1 = 1"], []
    if search:
        where.append("(employee_name LIKE %s OR email LIKE %s OR designation LIKE %s)")
        params.extend([f"%{search}%"] * 3)
    if department:
        where.append("department = %s")
        params.append(department)
    clause = " AND ".join(where)

    total = fetchone(f"SELECT COUNT(*) AS n FROM Employee WHERE {clause}", tuple(params))["n"]
    rows = fetchall(
        f"""SELECT employee_id, employee_name, email, phone, department,
                   designation, joining_date, employment_status
              FROM Employee WHERE {clause}
             ORDER BY employee_id LIMIT %s OFFSET %s""",
        tuple(params) + (PAGE_SIZE, (page - 1) * PAGE_SIZE),
    )
    return render_template(
        "employees.html",
        employees=rows,
        departments=DEPARTMENTS,
        search=search,
        department=department,
        page=page,
        pages=max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE),
    )


@admin.route("/employees/new", methods=["GET", "POST"])
@hr_required
def employee_new():
    if request.method == "POST":
        form = request.form.to_dict()
        errors = validate_employee(form)
        if not errors:
            duplicate = fetchone("SELECT employee_id FROM Employee WHERE email = %s", (form["email"],))
            if duplicate:
                errors["email"] = "An employee with this email already exists"
        if errors:
            return render_template("employee_form.html", employee=form, errors=errors, departments=DEPARTMENTS), 400
        try:
            execute(
                """INSERT INTO Employee
                   (employee_name, email, phone, department, designation, joining_date, employment_status)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    form["employee_name"].strip(), form["email"].strip(), form.get("phone", "").strip(),
                    form["department"], form["designation"].strip(), form["joining_date"],
                    form.get("employment_status", "Active"),
                ),
            )
        except Error as exc:
            flash(_human_error(exc), "danger")
            return render_template("employee_form.html", employee=form, errors={}, departments=DEPARTMENTS), 400
        flash("Employee created successfully.", "success")
        return redirect(url_for("admin.employees"))
    return render_template("employee_form.html", employee={}, errors={}, departments=DEPARTMENTS)


@admin.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
@hr_required
def employee_edit(employee_id: int):
    employee = fetchone("SELECT * FROM Employee WHERE employee_id = %s", (employee_id,))
    if not employee:
        flash("Employee not found.", "danger")
        return redirect(url_for("admin.employees"))
    if request.method == "POST":
        form = request.form.to_dict()
        errors = validate_employee(form)
        duplicate = fetchone(
            "SELECT employee_id FROM Employee WHERE email = %s AND employee_id <> %s",
            (form.get("email", ""), employee_id),
        )
        if duplicate:
            errors["email"] = "An employee with this email already exists"
        if errors:
            return render_template(
                "employee_form.html", employee=form, errors=errors,
                departments=DEPARTMENTS, editing=True,
            ), 400
        try:
            execute(
                """UPDATE Employee SET employee_name=%s, email=%s, phone=%s, department=%s,
                          designation=%s, joining_date=%s, employment_status=%s
                    WHERE employee_id=%s""",
                (
                    form["employee_name"].strip(), form["email"].strip(), form.get("phone", "").strip(),
                    form["department"], form["designation"].strip(), form["joining_date"],
                    form.get("employment_status", "Active"), employee_id,
                ),
            )
        except Error as exc:
            flash(_human_error(exc), "danger")
            return redirect(url_for("admin.employee_edit", employee_id=employee_id))
        flash("Employee updated successfully.", "success")
        return redirect(url_for("admin.employee_detail", employee_id=employee_id))
    return render_template(
        "employee_form.html", employee=employee, errors={},
        departments=DEPARTMENTS, editing=True,
    )


@admin.route("/employees/<int:employee_id>")
@hr_required
def employee_detail(employee_id: int):
    employee = fetchone("SELECT * FROM Employee WHERE employee_id = %s", (employee_id,))
    if not employee:
        flash("Employee not found.", "danger")
        return redirect(url_for("admin.employees"))
    return render_template(
        "employee_detail.html",
        employee=employee,
        salary_history=report_service.employee_salary_history(employee_id),
        recent_attendance=fetchall(
            """SELECT attendance_date, status, check_in, check_out, late_minutes
                 FROM Attendance WHERE employee_id = %s
                ORDER BY attendance_date DESC LIMIT 10""",
            (employee_id,),
        ),
        leave_history=fetchall(
            """SELECT leave_id, start_date, end_date, leave_type, leave_status, reason
                 FROM `Leave` WHERE employee_id = %s ORDER BY start_date DESC LIMIT 10""",
            (employee_id,),
        ),
    )


@admin.route("/employees/<int:employee_id>/deactivate", methods=["POST"])
@hr_required
def employee_deactivate(employee_id: int):
    execute("UPDATE Employee SET employment_status = 'Inactive' WHERE employee_id = %s", (employee_id,))
    execute("UPDATE Users SET is_active = 0 WHERE employee_id = %s", (employee_id,))
    flash("Employee deactivated.", "success")
    return redirect(url_for("admin.employees"))


# ----------------------------------------------------------------------
# Attendance management
# ----------------------------------------------------------------------
@admin.route("/attendance", methods=["GET", "POST"])
@hr_required
def attendance():
    month, year = _period()
    start = f"{year:04d}-{month:02d}-01"
    next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
    end = f"{next_year:04d}-{next_month:02d}-01"
    employee_filter = request.args.get("employee_id", "")

    clauses = ["a.attendance_date >= %s", "a.attendance_date < %s"]
    params: list = [start, end]
    if employee_filter.isdigit():
        clauses.append("a.employee_id = %s")
        params.append(int(employee_filter))
    rows = fetchall(
        f"""SELECT a.attendance_id, a.attendance_date, a.status, a.check_in, a.check_out,
                   a.late_minutes, e.employee_id, e.employee_name, e.department
              FROM Attendance a JOIN Employee e ON e.employee_id = a.employee_id
             WHERE {' AND '.join(clauses)}
             ORDER BY a.attendance_date DESC, e.employee_name LIMIT 300""",
        tuple(params),
    )

    if request.method == "POST":
        form = request.form.to_dict()
        errors = validate_attendance(form)
        if errors:
            flash("; ".join(errors.values()), "danger")
            return redirect(url_for("admin.attendance", month=month, year=year))
        else:
            try:
                execute(
                    """INSERT INTO Attendance
                       (employee_id, attendance_date, check_in, check_out, status, late_minutes, remarks)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (
                        int(form["employee_id"]), form["attendance_date"],
                        form.get("check_in") or None, form.get("check_out") or None,
                        form["status"], int(form.get("late_minutes") or 0), form.get("remarks") or None,
                    ),
                )
                flash("Attendance recorded.", "success")
            except Error as exc:
                flash(_human_error(exc), "danger")
            return redirect(url_for("admin.attendance", month=month, year=year))
    return render_template(
        "attendance.html",
        attendance=rows,
        employees=fetchall(
            "SELECT employee_id, employee_name FROM Employee WHERE employment_status='Active' ORDER BY employee_name"
        ),
        month=month, year=year, employee_filter=employee_filter,
    )


@admin.route("/attendance/<int:attendance_id>/delete", methods=["POST"])
@hr_required
def attendance_delete(attendance_id: int):
    execute("DELETE FROM Attendance WHERE attendance_id = %s", (attendance_id,))
    flash("Attendance record deleted.", "info")
    return redirect(request.referrer or url_for("admin.attendance"))


# ----------------------------------------------------------------------
# Leave management
# ----------------------------------------------------------------------
@admin.route("/leaves", methods=["GET", "POST"])
@hr_required
def leaves():
    status_filter = request.args.get("status", "Pending")
    if request.method == "POST":
        leave_id = int(request.form.get("leave_id", 0) or 0)
        decision = request.form.get("decision")
        try:
            message = decide_leave(leave_id, int(request.form["decided_by"]), decision == "approve")
            flash(message, "success")
        except Error as exc:
            flash(_human_error(exc), "danger")
        return redirect(url_for("admin.leaves", status=status_filter))

    rows = fetchall(
        """SELECT l.leave_id, l.employee_id, l.start_date, l.end_date, l.leave_type,
                  l.leave_status, l.reason, l.applied_at, l.decided_at,
                  e.employee_name, e.department, u.username AS decided_by_name
             FROM `Leave` l
             JOIN Employee e ON e.employee_id = l.employee_id
             LEFT JOIN Users u ON u.user_id = l.decided_by
            WHERE (%s = 'All' OR l.leave_status = %s)
            ORDER BY l.applied_at DESC""",
        (status_filter, status_filter),
    )
    return render_template(
        "leaves.html", leaves=rows, status_filter=status_filter,
        statuses=["Pending", "Approved", "Rejected", "All"],
    )


# ----------------------------------------------------------------------
# Salary management
# ----------------------------------------------------------------------
@admin.route("/salary", methods=["GET", "POST"])
@hr_required
def salary():
    if request.method == "POST":
        form = request.form.to_dict()
        errors = validate_salary(form)
        if errors:
            flash("; ".join(errors.values()), "danger")
            return redirect(url_for("admin.salary"))
        else:
            try:
                execute(
                    """INSERT INTO Salary
                       (employee_id, basic_salary, allowances, deductions, effective_from, effective_to)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (
                        int(form["employee_id"]), form["basic_salary"], form.get("allowances") or 0,
                        form.get("deductions") or 0, form["effective_from"],
                        form.get("effective_to") or None,
                    ),
                )
                flash("Salary structure added.", "success")
            except Error as exc:
                flash(_human_error(exc), "danger")
            return redirect(url_for("admin.salary"))

    rows = fetchall(
        """SELECT s.salary_id, s.employee_id, e.employee_name, e.department,
                  s.basic_salary, s.allowances, s.deductions, s.effective_from, s.effective_to
             FROM Salary s JOIN Employee e ON e.employee_id = s.employee_id
            ORDER BY s.effective_from DESC, e.employee_name"""
    )
    return render_template(
        "salary.html", salaries=rows,
        employees=fetchall(
            "SELECT employee_id, employee_name FROM Employee ORDER BY employee_name"
        ),
    )


@admin.route("/salary/<int:salary_id>/edit", methods=["GET", "POST"])
@hr_required
def salary_edit(salary_id: int):
    record = fetchone("SELECT * FROM Salary WHERE salary_id = %s", (salary_id,))
    if not record:
        flash("Salary record not found.", "danger")
        return redirect(url_for("admin.salary"))
    if request.method == "POST":
        form = request.form.to_dict()
        errors = validate_salary(form)
        if errors:
            flash("; ".join(errors.values()), "danger")
        else:
            try:
                execute(
                    """UPDATE Salary SET basic_salary=%s, allowances=%s, deductions=%s,
                              effective_from=%s, effective_to=%s WHERE salary_id=%s""",
                    (form["basic_salary"], form.get("allowances") or 0, form.get("deductions") or 0,
                     form["effective_from"], form.get("effective_to") or None, salary_id),
                )
                flash("Salary structure updated.", "success")
                return redirect(url_for("admin.salary"))
            except Error as exc:
                flash(_human_error(exc), "danger")
    return render_template("salary_form.html", salary=record)


# ----------------------------------------------------------------------
# Payroll management
# ----------------------------------------------------------------------
@admin.route("/payroll", methods=["GET", "POST"])
@hr_required
def payroll():
    month, year = _period()
    if request.method == "POST":
        action = request.form.get("action")
        try:
            if action == "generate_month":
                result = generate_month(month, year, request.form.get("user_id", type=int))
                flash(result.get("message", "Payroll run complete"), "success")
            elif action == "generate_one":
                result = generate_one(
                    int(request.form["employee_id"]), month, year,
                    int(request.form["user_id"]),
                )
                flash(result.get("message", "Payroll generated"), "success" if result.get("payroll_id") else "warning")
            else:
                flash("Unknown payroll action.", "danger")
        except Error as exc:
            flash(f"Payroll generation failed, all changes rolled back: {_human_error(exc)}", "danger")
        return redirect(url_for("admin.payroll", month=month, year=year))

    rows = fetchall(
        """SELECT p.payroll_id, p.month, p.year, p.gross_salary, p.tax_amount,
                  p.total_deductions, p.net_salary, p.payment_status, p.generated_at,
                  e.employee_id, e.employee_name, e.department
             FROM Payroll p JOIN Employee e ON e.employee_id = p.employee_id
            WHERE p.year = %s AND p.month = %s
            ORDER BY e.department, e.employee_name""",
        (year, month),
    )
    return render_template(
        "payroll.html", payrolls=rows, month=month, year=year,
        summary=report_service.payroll_summary(year, month),
        employees=fetchall(
            """SELECT e.employee_id, e.employee_name FROM Employee e
                WHERE e.employment_status = 'Active'
                  AND NOT EXISTS (SELECT 1 FROM Payroll p WHERE p.employee_id = e.employee_id
                                  AND p.year = %s AND p.month = %s)
                ORDER BY e.employee_name""",
            (year, month),
        ),
        user_id=int(session_user_id()),
    )


def session_user_id() -> int:
    from flask import session

    return session.get("user_id", 0)


@admin.route("/payroll/<int:payroll_id>/mark-paid", methods=["POST"])
@hr_required
def payroll_mark_paid(payroll_id: int):
    mark_paid(payroll_id)
    flash("Payroll marked as paid.", "success")
    return redirect(request.referrer or url_for("admin.payroll"))


@admin.route("/payroll/<int:payroll_id>/slip")
@hr_required
def payroll_slip(payroll_id: int):
    row = fetchone(
        "SELECT employee_id, year, month FROM Payroll WHERE payroll_id = %s", (payroll_id,)
    )
    if not row:
        flash("Payroll record not found.", "danger")
        return redirect(url_for("admin.payroll"))
    slip = report_service.salary_slip(row["employee_id"], row["year"], row["month"])
    return render_template("salary_slip.html", slip=slip)


# ----------------------------------------------------------------------
# Reports
# ----------------------------------------------------------------------
@admin.route("/reports")
@hr_required
def reports():
    month, year = _period()
    report_type = request.args.get("type", "attendance")
    data = {
        "attendance": report_service.attendance_report,
        "late": report_service.late_marks_report,
        "department": report_service.department_payroll_report,
    }
    rows = data[report_type](year, month) if report_type in data else []
    summary = report_service.payroll_summary(year, month) if report_type in ("summary", "department") else {}
    slips = []
    if report_type == "slip":
        employee_id = request.args.get("employee_id", type=int)
        if employee_id:
            slip = report_service.salary_slip(employee_id, year, month)
            slips = [slip] if slip else []
    return render_template(
        "reports.html",
        report_type=report_type, rows=rows, summary=summary, slips=slips,
        month=month, year=year,
        employees=fetchall("SELECT employee_id, employee_name FROM Employee ORDER BY employee_name"),
    )
