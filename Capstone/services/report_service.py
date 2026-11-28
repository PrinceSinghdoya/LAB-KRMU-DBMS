"""Read-only reporting queries shared by dashboards and report pages."""

from __future__ import annotations

import datetime as dt

from database import fetchall, fetchone


def _first_day(year: int, month: int) -> str:
    return f"{year:04d}-{month:02d}-01"


def _last_day(year: int, month: int) -> str:
    return dt.date(year + (month == 12), 1 if month == 12 else month + 1, 1).isoformat()


def period_bounds(year: int, month: int) -> tuple[str, str]:
    """Half-open interval [first, next_month_first) - safe for date indexes."""
    return _first_day(year, month), _last_day(year, month)


# ----------------------------------------------------------------------
# HR dashboard
# ----------------------------------------------------------------------
def dashboard_stats() -> dict:
    today = dt.date.today().isoformat()
    row = fetchone(
        """SELECT
             (SELECT COUNT(*) FROM Employee WHERE employment_status = 'Active') AS total_employees,
             (SELECT COUNT(*) FROM Attendance
               WHERE attendance_date = %s AND status IN ('Present', 'HalfDay')) AS present_today,
             (SELECT COUNT(*) FROM Attendance
               WHERE attendance_date = %s AND status = 'Absent') AS absent_today,
             (SELECT COUNT(DISTINCT l.employee_id) FROM `Leave` l
               WHERE l.leave_status = 'Approved' AND %s BETWEEN l.start_date AND l.end_date) AS on_leave_today,
             (SELECT COUNT(*) FROM `Leave` WHERE leave_status = 'Pending') AS pending_leaves""",
        (today, today, today),
    )
    latest = fetchone("SELECT year, month FROM Payroll ORDER BY year DESC, month DESC LIMIT 1")
    if latest:
        payroll = fetchone(
            "SELECT COALESCE(SUM(net_salary), 0) AS total FROM Payroll WHERE year=%s AND month=%s",
            (latest["year"], latest["month"]),
        )
        row["total_payroll"] = payroll["total"]
        row["payroll_period"] = f"{latest['month']:02d}/{latest['year']}"
    else:
        row["total_payroll"] = 0
        row["payroll_period"] = "No data"
    return row


def monthly_attendance_trend(year: int) -> dict:
    rows = fetchall(
        """SELECT MONTH(attendance_date) AS month,
                  SUM(status IN ('Present', 'HalfDay')) AS present,
                  SUM(status = 'Absent') AS absent,
                  SUM(status = 'Leave') AS on_leave
             FROM Attendance WHERE YEAR(attendance_date) = %s
            GROUP BY MONTH(attendance_date) ORDER BY month""",
        (year,),
    )
    return _trend(rows)


def payroll_trend(year: int) -> dict:
    rows = fetchall(
        """SELECT month, SUM(net_salary) AS net, SUM(gross_salary) AS gross
             FROM Payroll WHERE year = %s GROUP BY month ORDER BY month""",
        (year,),
    )
    return {
        "labels": [f"{int(r['month']):02d}" for r in rows],
        "net": [float(r["net"]) for r in rows],
        "gross": [float(r["gross"]) for r in rows],
    }


def department_distribution() -> dict:
    rows = fetchall(
        """SELECT department, COUNT(*) AS employees FROM Employee
            WHERE employment_status = 'Active' GROUP BY department ORDER BY department"""
    )
    return {"labels": [r["department"] for r in rows], "data": [int(r["employees"]) for r in rows]}


# ----------------------------------------------------------------------
# Employee portal
# ----------------------------------------------------------------------
def employee_profile(employee_id: int) -> dict | None:
    return fetchone(
        """SELECT employee_id, employee_name, email, phone, department,
                  designation, joining_date, employment_status
             FROM Employee WHERE employee_id = %s""",
        (employee_id,),
    )


def employee_attendance_summary(employee_id: int, days: int = 30) -> dict:
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    row = fetchone(
        """SELECT COUNT(*) AS recorded,
                  SUM(status IN ('Present', 'HalfDay')) AS present,
                  SUM(status = 'Absent') AS absent,
                  SUM(status = 'Leave') AS on_leave,
                  SUM(late_minutes) AS late_minutes
             FROM Attendance
            WHERE employee_id = %s AND attendance_date >= %s""",
        (employee_id, since),
    )
    return row or {}


def employee_salary_history(employee_id: int) -> list[dict]:
    return fetchall(
        """SELECT salary_id, basic_salary, allowances, deductions,
                  effective_from, effective_to
             FROM Salary WHERE employee_id = %s ORDER BY effective_from DESC""",
        (employee_id,),
    )


def employee_payroll_history(employee_id: int) -> list[dict]:
    return fetchall(
        """SELECT p.payroll_id, p.month, p.year, p.gross_salary, p.tax_amount,
                  p.total_deductions, p.net_salary, p.payment_status, p.generated_at
             FROM Payroll p WHERE p.employee_id = %s
            ORDER BY p.year DESC, p.month DESC""",
        (employee_id,),
    )


# ----------------------------------------------------------------------
# Report 1-5 (same logic as database/reports.sql, parameterized)
# ----------------------------------------------------------------------
def attendance_report(year: int, month: int) -> list[dict]:
    start, end = period_bounds(year, month)
    return fetchall(
        """SELECT e.employee_id, e.employee_name, e.department,
                  COUNT(DISTINCT a.attendance_date) AS total_working_days_recorded,
                  SUM(CASE WHEN a.status = 'Present' THEN 1 ELSE 0 END) AS present_days,
                  SUM(CASE WHEN a.status = 'Absent' THEN 1 ELSE 0 END) AS absent_days,
                  SUM(CASE WHEN a.status = 'Leave' THEN 1 ELSE 0 END) AS leave_days,
                  SUM(CASE WHEN a.status IN ('Present', 'HalfDay') AND a.late_minutes > 0
                          THEN 1 ELSE 0 END) AS late_days,
                  COALESCE(SUM(a.late_minutes), 0) AS total_late_minutes
             FROM Employee e
             LEFT JOIN Attendance a ON a.employee_id = e.employee_id
                  AND a.attendance_date >= %s AND a.attendance_date < %s
            WHERE e.employment_status = 'Active'
            GROUP BY e.employee_id, e.employee_name, e.department
            ORDER BY e.department, e.employee_name""",
        (start, end),
    )


def late_marks_report(year: int, month: int) -> list[dict]:
    start, end = period_bounds(year, month)
    return fetchall(
        """SELECT e.employee_name, e.employee_id, e.department,
                  a.attendance_date, a.check_in, a.late_minutes
             FROM Attendance a JOIN Employee e ON e.employee_id = a.employee_id
            WHERE a.late_minutes > 0 AND a.attendance_date >= %s AND a.attendance_date < %s
            ORDER BY a.late_minutes DESC, a.attendance_date""",
        (start, end),
    )


def payroll_summary(year: int, month: int) -> dict:
    return fetchone(
        """SELECT COUNT(*) AS total_employees_in_payroll,
                  SUM(payment_status = 'Paid') AS total_employees_paid,
                  COALESCE(SUM(gross_salary), 0) AS total_gross_payroll,
                  COALESCE(SUM(tax_amount), 0) AS total_taxes,
                  COALESCE(SUM(total_deductions), 0) AS total_deductions,
                  COALESCE(SUM(net_salary), 0) AS total_net_payroll
             FROM Payroll WHERE year = %s AND month = %s""",
        (year, month),
    ) or {}


def department_payroll_report(year: int, month: int) -> list[dict]:
    return fetchall(
        """SELECT e.department, COUNT(DISTINCT e.employee_id) AS employee_count,
                  COALESCE(SUM(p.gross_salary), 0) AS total_gross_salary,
                  COALESCE(SUM(p.tax_amount), 0) AS total_tax,
                  COALESCE(SUM(p.total_deductions), 0) AS total_deductions,
                  COALESCE(SUM(p.net_salary), 0) AS total_net_salary
             FROM Payroll p JOIN Employee e ON e.employee_id = p.employee_id
            WHERE p.year = %s AND p.month = %s
            GROUP BY e.department ORDER BY e.department""",
        (year, month),
    )


def salary_slip(employee_id: int, year: int, month: int) -> dict | None:
    return fetchone(
        """SELECT e.employee_name, e.employee_id, e.department, e.designation,
                  e.email, e.joining_date, p.month AS payroll_month, p.year AS payroll_year,
                  s.basic_salary, s.allowances, p.gross_salary, p.tax_amount,
                  p.total_deductions AS deductions, p.net_salary, p.payment_status,
                  p.generated_at, p.payroll_id
             FROM Payroll p
             JOIN Employee e ON e.employee_id = p.employee_id
             JOIN Salary s ON s.salary_id = p.salary_id
            WHERE p.employee_id = %s AND p.year = %s AND p.month = %s""",
        (employee_id, year, month),
    )


def _trend(rows: list[dict]) -> dict:
    by_month = {int(r["month"]): r for r in rows}
    labels, present, absent, leave = [], [], [], []
    for m in range(1, 13):
        r = by_month.get(m, {})
        labels.append(f"{m:02d}")
        present.append(int(r.get("present") or 0))
        absent.append(int(r.get("absent") or 0))
        leave.append(int(r.get("on_leave") or 0))
    return {"labels": labels, "present": present, "absent": absent, "leave": leave}
