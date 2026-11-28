"""Server-side input validation helpers.

Client-side HTML validation is a convenience only; every value is checked
again here before it reaches MySQL.
"""

from __future__ import annotations

import datetime as dt
import re

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_RE = re.compile(r"^[0-9+\-\s]{7,20}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def valid_email(value: str) -> bool:
    return bool(EMAIL_RE.fullmatch(value or ""))


def valid_phone(value: str) -> bool:
    return not value or bool(PHONE_RE.fullmatch(value))


def parse_date(value: str) -> dt.date | None:
    if not value or not DATE_RE.fullmatch(value):
        return None
    try:
        return dt.date.fromisoformat(value)
    except ValueError:
        return None


def parse_time(value: str) -> dt.time | None:
    if not value:
        return None
    if not TIME_RE.fullmatch(value):
        return None
    return dt.time.fromisoformat(value)


def validate_employee(form: dict) -> dict[str, str]:
    errors: dict[str, str] = {}
    if not (form.get("employee_name") or "").strip():
        errors["employee_name"] = "Employee name is required"
    if not valid_email((form.get("email") or "").strip()):
        errors["email"] = "Enter a valid email address"
    if not valid_phone((form.get("phone") or "").strip()):
        errors["phone"] = "Enter a valid phone number"
    if not (form.get("department") or "").strip():
        errors["department"] = "Department is required"
    if not (form.get("designation") or "").strip():
        errors["designation"] = "Designation is required"
    joining = parse_date(form.get("joining_date", ""))
    if joining is None or joining > dt.date.today():
        errors["joining_date"] = "Joining date must be a valid date not in the future"
    if form.get("employment_status") not in ("Active", "Inactive"):
        errors["employment_status"] = "Select a valid employment status"
    return errors


def validate_attendance(form: dict) -> dict[str, str]:
    errors: dict[str, str] = {}
    date = parse_date(form.get("attendance_date", ""))
    if date is None or date > dt.date.today():
        errors["attendance_date"] = "Attendance date must be today or earlier"
    status = form.get("status")
    if status not in ("Present", "Absent", "Leave", "HalfDay"):
        errors["status"] = "Select a valid attendance status"
    check_in = parse_time(form.get("check_in", ""))
    check_out = parse_time(form.get("check_out", ""))
    if form.get("check_in") and check_in is None:
        errors["check_in"] = "Use HH:MM (24-hour) format"
    if form.get("check_out") and check_out is None:
        errors["check_out"] = "Use HH:MM (24-hour) format"
    if check_in and check_out and check_out < check_in:
        errors["check_out"] = "Check-out cannot be earlier than check-in"
    if status in ("Present", "HalfDay") and not check_in:
        errors["check_in"] = "Check-in is required for this status"
    if status in ("Absent", "Leave") and (check_in or check_out):
        errors["status"] = "Absent/Leave records cannot contain check-in times"
    try:
        late = int(form.get("late_minutes") or 0)
        if late < 0 or late > 1440:
            errors["late_minutes"] = "Late minutes must be between 0 and 1440"
    except (TypeError, ValueError):
        errors["late_minutes"] = "Late minutes must be a whole number"
    return errors


def validate_leave(form: dict, apply_mode: bool = False) -> dict[str, str]:
    errors: dict[str, str] = {}
    start = parse_date(form.get("start_date", ""))
    end = parse_date(form.get("end_date", ""))
    if start is None:
        errors["start_date"] = "Enter a valid start date"
    if end is None:
        errors["end_date"] = "Enter a valid end date"
    if start and end and end < start:
        errors["end_date"] = "End date cannot be before start date"
    if apply_mode and start and start < dt.date.today():
        errors["start_date"] = "New leave cannot start in the past"
    if form.get("leave_type") not in ("Casual", "Sick", "Earned", "Unpaid"):
        errors["leave_type"] = "Select a valid leave type"
    if not (form.get("reason") or "").strip():
        errors["reason"] = "Reason is required"
    return errors


def validate_salary(form: dict) -> dict[str, str]:
    errors: dict[str, str] = {}
    try:
        basic = float(form.get("basic_salary") or 0)
        if basic <= 0:
            errors["basic_salary"] = "Basic salary must be greater than zero"
    except (TypeError, ValueError):
        errors["basic_salary"] = "Enter a numeric basic salary"
    for field, label in (("allowances", "Allowances"), ("deductions", "Deductions")):
        try:
            value = float(form.get(field) or 0)
            if value < 0:
                errors[field] = f"{label} cannot be negative"
        except (TypeError, ValueError):
            errors[field] = f"Enter a numeric {label.lower()} value"
    if parse_date(form.get("effective_from", "")) is None:
        errors["effective_from"] = "Enter a valid effective date"
    return errors


def valid_period(month: str, year: str) -> tuple[int, int, str | None]:
    """Return (month, year, error). Used for all report filters."""
    try:
        m, y = int(month), int(year)
    except (TypeError, ValueError):
        return dt.date.today().month, dt.date.today().year, "Invalid month or year"
    if m < 1 or m > 12 or y < 2000 or y > 2100:
        return dt.date.today().month, dt.date.today().year, "Month must be 1-12 and year 2000-2100"
    return m, y, None
