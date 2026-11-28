"""Employee self-service routes.

IMPORTANT: every query is filtered by session['employee_id']. No employee_id
from a URL or form is ever trusted here, so changing a URL parameter cannot
expose another employee's data.
"""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error

from database import execute, fetchall, fetchone
from services import report_service
from services.auth_service import employee_required
from services.validation import validate_leave

employee = Blueprint("employee", __name__, url_prefix="/employee")


def _my_id() -> int:
    return int(session["employee_id"])


@employee.route("/dashboard")
@employee_required
def dashboard():
    employee_id = _my_id()
    return render_template(
        "employee_dashboard.html",
        profile=report_service.employee_profile(employee_id),
        summary=report_service.employee_attendance_summary(employee_id),
        leaves=fetchall(
            """SELECT leave_id, start_date, end_date, leave_type, leave_status, reason
                 FROM `Leave` WHERE employee_id = %s ORDER BY applied_at DESC LIMIT 5""",
            (employee_id,),
        ),
        salary_history=report_service.employee_salary_history(employee_id)[:3],
        payrolls=report_service.employee_payroll_history(employee_id)[:3],
    )


@employee.route("/attendance")
@employee_required
def attendance():
    rows = fetchall(
        """SELECT attendance_date, status, check_in, check_out, late_minutes
             FROM Attendance WHERE employee_id = %s
            ORDER BY attendance_date DESC LIMIT 200""",
        (_my_id(),),
    )
    return render_template("my_attendance.html", attendance=rows, summary=report_service.employee_attendance_summary(_my_id()))


@employee.route("/leaves", methods=["GET", "POST"])
@employee_required
def leaves():
    if request.method == "POST":
        form = request.form.to_dict()
        errors = validate_leave(form, apply_mode=True)
        if errors:
            flash("; ".join(errors.values()), "danger")
            return redirect(url_for("employee.leaves"))
        else:
            try:
                execute(
                    """INSERT INTO `Leave` (employee_id, start_date, end_date, leave_type, reason)
                       VALUES (%s, %s, %s, %s, %s)""",
                    (_my_id(), form["start_date"], form["end_date"], form["leave_type"], form["reason"].strip()),
                )
                flash("Leave application submitted.", "success")
            except Error as exc:
                flash(getattr(exc, "msg", str(exc)), "danger")
            return redirect(url_for("employee.leaves"))

    rows = fetchall(
        """SELECT leave_id, start_date, end_date, leave_type, leave_status,
                  reason, applied_at, decided_at
             FROM `Leave` WHERE employee_id = %s ORDER BY applied_at DESC""",
        (_my_id(),),
    )
    return render_template("my_leaves.html", leaves=rows)


@employee.route("/salary")
@employee_required
def salary():
    return render_template(
        "my_salary.html",
        history=report_service.employee_salary_history(_my_id()),
        payrolls=report_service.employee_payroll_history(_my_id()),
    )


@employee.route("/payroll/<int:payroll_id>/slip")
@employee_required
def payroll_slip(payroll_id: int):
    # Ownership check happens in SQL: the employee_id comes from the session.
    owner = fetchone(
        "SELECT employee_id, year, month FROM Payroll WHERE payroll_id = %s AND employee_id = %s",
        (payroll_id, _my_id()),
    )
    if not owner:
        flash("You can only view your own salary slips.", "danger")
        return redirect(url_for("auth.access_denied"))
    slip = report_service.salary_slip(_my_id(), owner["year"], owner["month"])
    return render_template("salary_slip.html", slip=slip)
