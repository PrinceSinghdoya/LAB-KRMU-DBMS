"""Login, logout and access-denied routes."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from config import Config
from services.auth_service import authenticate, current_user, logout_user, start_session

auth = Blueprint("auth", __name__)


@auth.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(_home_for(session.get("role")))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = authenticate(username, password)
        if user is None:
            # Generic message: do not reveal whether the username exists.
            flash("Invalid username or password.", "danger")
            return render_template("login.html", username=username), 401
        if user["employment_status"] != "Active":
            flash("This account is inactive. Contact HR.", "danger")
            return render_template("login.html", username=username), 403
        start_session(user)
        flash(f"Welcome, {user['employee_name']}!", "success")
        return redirect(_home_for(user["role"]))

    return render_template("login.html")


@auth.route("/logout", methods=["GET", "POST"])
def logout():
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))


@auth.route("/access-denied")
def access_denied():
    return render_template("access_denied.html"), 403


def _home_for(role: str | None) -> str:
    if role == "HR":
        return url_for("admin.dashboard")
    if role == "Employee":
        return url_for("employee.dashboard")
    return url_for("auth.login")


@auth.app_context_processor
def demo_credentials():
    """Only used by the local login page; no real secrets are exposed."""
    return {
        "demo_admin_username": Config.DEMO_ADMIN_USERNAME,
        "demo_admin_password": Config.DEMO_ADMIN_PASSWORD,
        "demo_employee_username": Config.DEMO_EMPLOYEE_USERNAME,
        "demo_employee_password": Config.DEMO_EMPLOYEE_PASSWORD,
    }
