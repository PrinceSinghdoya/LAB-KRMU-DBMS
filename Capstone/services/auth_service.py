"""Authentication, session helpers and server-side role checks."""

from __future__ import annotations

from datetime import datetime
from functools import wraps

from flask import abort, flash, redirect, session, url_for
from werkzeug.security import check_password_hash

from database import execute, fetchone


def authenticate(username: str, password: str) -> dict | None:
    """Look up an active user and verify the PBKDF2/SHA256 password hash."""
    row = fetchone(
        """SELECT u.user_id, u.username, u.password_hash, u.role, u.employee_id,
                  e.employee_name, e.employment_status
             FROM Users u JOIN Employee e ON e.employee_id = u.employee_id
            WHERE u.username = %s AND u.is_active = 1""",
        (username,),
    )
    if not row or not check_password_hash(row["password_hash"], password or ""):
        return None
    execute(
        "UPDATE Users SET last_login = %s WHERE user_id = %s",
        (datetime.now(), row["user_id"]),
    )
    return row


def start_session(user: dict) -> None:
    session.clear()
    session.permanent = True
    session["user_id"] = user["user_id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["employee_id"] = user["employee_id"]
    session["employee_name"] = user["employee_name"]
    session.modified = True


def current_user() -> dict | None:
    if "user_id" not in session:
        return None
    return {
        "user_id": session["user_id"],
        "username": session["username"],
        "role": session["role"],
        "employee_id": session["employee_id"],
        "employee_name": session.get("employee_name", ""),
    }


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if current_user() is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def role_required(*roles: str):
    """Server-side RBAC. Frontend hiding is never used as authorization."""

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if session.get("role") not in roles:
                flash("You do not have permission to access that page.", "danger")
                return redirect(url_for("auth.access_denied"))
            return view(*args, **kwargs)

        return wrapped

    return decorator


def hr_required(view):
    return role_required("HR")(view)


def employee_required(view):
    return role_required("Employee")(view)


def logout_user() -> None:
    session.clear()
