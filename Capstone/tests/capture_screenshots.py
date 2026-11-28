"""Capture genuine browser screenshots of the running Flask application.

Start the server first (python app.py), then run:
    python -m tests.capture_screenshots
Requires: pip install selenium (Chrome installed locally).

The first 14 files show the default light theme. Four extra files show the
same application in the persisted dark theme.
"""

from pathlib import Path
from time import sleep

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

BASE = "http://127.0.0.1:5000"
OUT = Path(__file__).resolve().parents[1] / "screenshots"
OUT.mkdir(exist_ok=True)

options = Options()
options.add_argument("--headless=new")
options.add_argument("--window-size=1600,1000")
options.add_argument("--disable-gpu")
options.add_argument("--no-sandbox")
options.add_argument("--hide-scrollbars")

driver = webdriver.Chrome(options=options)


def shot(name: str, path: str) -> None:
    driver.get(BASE + path)
    sleep(1.6)
    driver.save_screenshot(str(OUT / f"{name}.png"))
    print("captured", name)


def set_theme(theme: str) -> None:
    driver.execute_script("window.setTheme(arguments[0], true)", theme)
    sleep(0.4)


def login(username: str, password: str) -> None:
    driver.get(BASE + "/login")
    sleep(0.3)
    driver.execute_script(
        "document.querySelector('[name=username]').value = arguments[0];"
        "document.querySelector('[name=password]').value = arguments[1];"
        "document.querySelector('form').submit();",
        username,
        password,
    )
    sleep(1.2)


def logout() -> None:
    driver.get(BASE + "/logout")
    sleep(0.5)


# Default light theme: login, HR portal, then employee portal.
shot("01_login", "/login")
login("admin", "Admin@123")
for name, path in [
    ("02_admin_dashboard", "/admin/dashboard"),
    ("03_employee_management", "/admin/employees"),
    ("04_attendance_management", "/admin/attendance?month=10&year=2026"),
    ("05_leave_management", "/admin/leaves"),
    ("06_salary_management", "/admin/salary"),
    ("07_payroll_generation", "/admin/payroll?month=10&year=2026"),
    ("08_salary_slip", "/admin/payroll/2/slip"),
    ("09_reports", "/admin/reports?type=attendance&month=10&year=2026"),
    ("10_payroll_summary", "/admin/reports?type=summary&month=10&year=2026"),
]:
    shot(name, path)

logout()
login("employee", "Emp@123")
for name, path in [
    ("11_employee_dashboard", "/employee/dashboard"),
    ("12_employee_attendance", "/employee/attendance"),
    ("13_employee_leaves", "/employee/leaves"),
    ("14_employee_salary", "/employee/salary"),
]:
    shot(name, path)

# Dark theme: preference is stored in localStorage and survives role changes.
logout()
set_theme("dark")
shot("15_login_dark", "/login")
login("admin", "Admin@123")
shot("16_admin_dashboard_dark", "/admin/dashboard")
shot("17_reports_dark", "/admin/reports?type=attendance&month=10&year=2026")
logout()
login("employee", "Emp@123")
shot("18_employee_dashboard_dark", "/employee/dashboard")

set_theme("light")
driver.quit()
print("All screenshots saved to", OUT)
