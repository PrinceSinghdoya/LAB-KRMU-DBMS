"""Flask application factory for the Payroll & Attendance Management System."""

from __future__ import annotations

import secrets
from decimal import Decimal

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from mysql.connector import Error

from config import Config
from database import close_db, get_db
from routes import admin, auth, employee


def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    app.teardown_appcontext(close_db)

    app.register_blueprint(auth.auth)
    app.register_blueprint(admin.admin)
    app.register_blueprint(employee.employee)

    @app.before_request
    def issue_csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)

    @app.before_request
    def verify_csrf():
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf_token", "")
            if not (expected and secrets.compare_digest(sent, expected)):
                flash("Your session expired or the form was invalid. Please try again.", "danger")
                return redirect(request.referrer or url_for("auth.login")), 403

    @app.context_processor
    def inject_globals():
        return {
            "csrf_token": session.get("csrf_token", ""),
            "current_role": session.get("role"),
            "current_name": session.get("employee_name"),
            "current_user_id": session.get("user_id", 0),
        }

    def money(value):
        if value is None:
            return "0.00"
        return f"{Decimal(str(value)):,.2f}"

    # Available both as a filter ({{ value|money }}) and a helper function
    # ({{ money(value) }}) in templates.
    app.jinja_env.filters["money"] = money
    app.jinja_env.globals["money"] = money

    @app.route("/")
    def index():
        role = session.get("role")
        if role == "HR":
            return redirect(url_for("admin.dashboard"))
        if role == "Employee":
            return redirect(url_for("employee.dashboard"))
        return redirect(url_for("auth.login"))

    @app.route("/health")
    def health():
        try:
            connection = get_db()
            cursor = connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchall()
            cursor.close()
            return {"status": "ok", "database": "connected"}, 200
        except Error as exc:
            return {"status": "error", "detail": str(exc)}, 503

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("access_denied.html"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Page not found"), 404

    @app.errorhandler(500)
    def server_error(_error):
        return render_template("error.html", code=500, message="Something went wrong"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)
