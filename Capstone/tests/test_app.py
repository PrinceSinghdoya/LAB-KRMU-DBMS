"""Integration tests: Flask routes + real MySQL 8 database.

Run with:  python -m unittest tests.test_app -v
The tests use the database configured in .env and clean up after themselves.
"""

from __future__ import annotations

import unittest

import mysql.connector

from app import create_app
from config import Config
from database import fetchone
from services.payroll_service import generate_one


class IntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()
        cls.conn = mysql.connector.connect(
            host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
            password=Config.DB_PASSWORD, database=Config.DB_NAME,
        )
        cls.cur = cls.conn.cursor(dictionary=True)

    @classmethod
    def tearDownClass(cls):
        cls.cur.close()
        cls.conn.close()

    # ---------- helpers ----------
    def post(self, path, data=None):
        with self.client.session_transaction() as sess:
            sess["csrf_token"] = "integration-test-token"
        payload = {"csrf_token": "integration-test-token"}
        payload.update(data or {})
        return self.client.post(path, data=payload, follow_redirects=False)

    def login(self, username="admin", password="Admin@123"):
        # Start every login from a clean session so tests are independent.
        with self.client.session_transaction() as sess:
            sess.clear()
            sess.modified = True  # ensure the cleared cookie session is saved
        return self.post("/login", {"username": username, "password": password})

    def scalar(self, sql, params=()):
        self.cur.execute(sql, params)
        return list(self.cur.fetchall())

    def exec_sql(self, sql, params=()):
        self.cur.execute(sql, params)
        self.conn.commit()
        return self.cur.lastrowid

    # ---------- authentication / RBAC ----------
    def test_17_invalid_login(self):
        # Start logged out; an already-authenticated session is redirected.
        self.client.get("/logout")
        response = self.post("/login", {"username": "admin", "password": "wrong"})
        self.assertEqual(response.status_code, 401)
        self.assertIn(b"Invalid username or password", response.data)

    def test_16_hr_dashboard(self):
        self.login()
        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Total employees", response.data)

    def test_15_employee_blocked_from_hr_route(self):
        self.login("employee", "Emp@123")
        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/access-denied", response.headers["Location"])

    def test_13_employee_own_salary(self):
        self.login("employee", "Emp@123")
        response = self.client.get("/employee/salary")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"My Salary", response.data)

    def test_14_employee_cannot_view_another_slip(self):
        self.login("employee", "Emp@123")
        row = self.scalar("SELECT payroll_id FROM Payroll WHERE employee_id <> 2 LIMIT 1")[0]
        response = self.client.get(f"/employee/payroll/{row['payroll_id']}/slip")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/access-denied", response.headers["Location"])

    def test_18_logout(self):
        self.login()
        response = self.client.get("/logout")
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as sess:
            self.assertNotIn("user_id", sess)

    # ---------- employee validation ----------
    def test_01_valid_employee_creation(self):
        self.login()
        response = self.post("/admin/employees/new", {
            "employee_name": "Test Person", "email": "test.person@novatech.example",
            "phone": "9876509999", "department": "Engineering",
            "designation": "Trainee", "joining_date": "2026-01-01",
            "employment_status": "Active",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.scalar("SELECT employee_id FROM Employee WHERE email=%s", ("test.person@novatech.example",))
        self.assertEqual(len(rows), 1)
        self.exec_sql("DELETE FROM Employee WHERE employee_id=%s", (rows[0]["employee_id"],))

    def test_02_invalid_email(self):
        self.login()
        response = self.post("/admin/employees/new", {
            "employee_name": "Bad Email", "email": "not-an-email", "phone": "",
            "department": "HR", "designation": "Assistant", "joining_date": "2026-01-01",
            "employment_status": "Active",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"valid email", response.data)

    def test_03_duplicate_email(self):
        self.login()
        response = self.post("/admin/employees/new", {
            "employee_name": "Duplicate", "email": "rohan.mehta@novatech.example",
            "phone": "", "department": "HR", "designation": "Assistant",
            "joining_date": "2026-01-01", "employment_status": "Active",
        })
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"already exists", response.data)

    # ---------- attendance ----------
    def test_04_valid_attendance(self):
        self.login()
        response = self.post("/admin/attendance", {
            "employee_id": "3", "attendance_date": "2026-11-20",
            "status": "Present", "check_in": "09:05", "check_out": "18:10",
            "late_minutes": "5", "remarks": "Integration test",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.scalar(
            "SELECT attendance_id FROM Attendance WHERE employee_id=3 AND attendance_date='2026-11-20'"
        )
        self.assertEqual(len(rows), 1)
        self.exec_sql("DELETE FROM Attendance WHERE attendance_id=%s", (rows[0]["attendance_id"],))

    def test_05_duplicate_attendance(self):
        self.login()
        self.exec_sql(
            """INSERT INTO Attendance (employee_id, attendance_date, check_in, check_out, status, late_minutes)
               VALUES (3, '2026-11-19', '09:00', '18:00', 'Present', 0)"""
        )
        response = self.post("/admin/attendance", {
            "employee_id": "3", "attendance_date": "2026-11-19", "status": "Present",
            "check_in": "09:00", "check_out": "18:00", "late_minutes": "0",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.scalar(
            "SELECT COUNT(*) AS n FROM Attendance WHERE employee_id=3 AND attendance_date='2026-11-19'"
        )
        self.assertEqual(rows[0]["n"], 1)
        self.exec_sql("DELETE FROM Attendance WHERE employee_id=3 AND attendance_date='2026-11-19'")

    def test_06_checkout_before_checkin(self):
        self.login()
        response = self.post("/admin/attendance", {
            "employee_id": "3", "attendance_date": "2026-11-18", "status": "Present",
            "check_in": "18:00", "check_out": "09:00", "late_minutes": "0",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.scalar(
            "SELECT COUNT(*) AS n FROM Attendance WHERE employee_id=3 AND attendance_date='2026-11-18'"
        )
        self.assertEqual(rows[0]["n"], 0)

    # ---------- salary and calculations ----------
    def test_07_negative_salary_rejected(self):
        self.login()
        response = self.post("/admin/salary", {
            "employee_id": "3", "basic_salary": "-100", "allowances": "0",
            "deductions": "0", "effective_from": "2026-01-01",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.scalar("SELECT COUNT(*) AS n FROM Salary WHERE basic_salary < 0")
        self.assertEqual(rows[0]["n"], 0)

    def test_08_valid_salary_calculation(self):
        row = self.scalar(
            "SELECT fn_CalculateGrossSalary(60000,9000) gross, fn_CalculateTax(69000) tax, "
            "fn_CalculateNetSalary(69000,1215,1200) net"
        )[0]
        self.assertEqual(float(row["gross"]), 69000.00)
        self.assertEqual(float(row["net"]), 66585.00)
        self.assertGreaterEqual(float(row["tax"]), 0)

    # ---------- leave ----------
    def test_09_invalid_leave_date_range(self):
        self.login("employee", "Emp@123")
        response = self.post("/employee/leaves", {
            "start_date": "2026-12-10", "end_date": "2026-12-01",
            "leave_type": "Casual", "reason": "Invalid range test",
        })
        self.assertEqual(response.status_code, 302)
        rows = self.scalar("SELECT COUNT(*) AS n FROM `Leave` WHERE reason='Invalid range test'")
        self.assertEqual(rows[0]["n"], 0)

    def test_10_overlapping_approved_leave(self):
        # Employee 3 already has approved leave 08-10 Sep 2026. Any overlapping
        # approved leave must be rejected by the trigger.
        leave_id = self.exec_sql(
            """INSERT INTO `Leave` (employee_id, start_date, end_date, leave_type, leave_status, reason)
               VALUES (3, '2026-09-09', '2026-09-09', 'Casual', 'Pending', 'Overlap integration test')"""
        )
        with self.assertRaises(mysql.connector.Error) as ctx:
            self.exec_sql(
                "UPDATE `Leave` SET leave_status='Approved' WHERE leave_id=%s", (leave_id,)
            )
        self.assertIn("Overlapping", str(ctx.exception.msg))
        self.exec_sql("DELETE FROM `Leave` WHERE leave_id=%s", (leave_id,))

    # ---------- payroll / transactions ----------
    def test_11_duplicate_payroll_and_12_success(self):
        self.login()
        # Employee 7 has no November payroll in the seed data.
        self.exec_sql("DELETE FROM Payroll WHERE employee_id=7 AND month=11 AND year=2026")
        with self.app.app_context():
            first = generate_one(7, 11, 2026, 1)
            second = generate_one(7, 11, 2026, 1)
        self.assertIsNotNone(first["payroll_id"])
        self.assertIsNone(second["payroll_id"])
        self.assertIn("already generated", second["message"])
        self.exec_sql("DELETE FROM Payroll WHERE employee_id=7 AND month=11 AND year=2026")
        self.exec_sql("DELETE FROM Audit_Log WHERE details LIKE '%employee 7 (11/2026)%'")

    def test_19_transaction_rollback(self):
        self.login()
        before = self.scalar("SELECT COUNT(*) AS n FROM Payroll WHERE month=12 AND year=2026")[0]["n"]
        with self.assertRaises(mysql.connector.Error):
            with self.app.app_context():
                generate_one(2, 13, 2026, 1)  # invalid month => procedure SIGNAL
        after = self.scalar("SELECT COUNT(*) AS n FROM Payroll WHERE month=12 AND year=2026")[0]["n"]
        self.assertEqual(before, after)

    # ---------- reports ----------
    def test_20_empty_report_results(self):
        self.login()
        response = self.client.get("/admin/reports?type=late&month=1&year=2020")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"No late arrivals", response.data)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"connected", response.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
