"""Payroll generation with explicit transaction control.

Two paths are provided:
  * generate_one() - Python-managed transaction around sp_CalculatePayroll.
  * generate_month() - calls sp_GenerateMonthlyPayroll, whose own
    START TRANSACTION / COMMIT / ROLLBACK covers the complete cursor loop.
Both prevent partial payroll data after a failure.
"""

from __future__ import annotations

from mysql.connector import Error

from database import get_db, transaction


def generate_one(employee_id: int, month: int, year: int, user_id: int) -> dict:
    with transaction() as (connection, cursor):
        cursor.execute(
            "CALL sp_CalculatePayroll(%s, %s, %s, @new_payroll_id, @payroll_message)",
            (employee_id, month, year),
        )
        cursor.execute("SELECT @new_payroll_id AS payroll_id, @payroll_message AS message")
        result = cursor.fetchone()
        if result and result["payroll_id"]:
            cursor.execute(
                """INSERT INTO Audit_Log (user_id, action, entity_type, entity_id, details)
                   VALUES (%s, 'PAYROLL_GENERATED', 'Payroll', %s, %s)""",
                (user_id, result["payroll_id"], result["message"]),
            )
        return dict(result or {"payroll_id": None, "message": "No result returned"})


def generate_month(month: int, year: int, user_id: int | None = None) -> dict:
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "CALL sp_GenerateMonthlyPayroll(%s, %s, @generated_count, @skipped_count, @run_message)",
            (month, year),
        )
        cursor.execute(
            "SELECT @generated_count AS generated, @skipped_count AS skipped, @run_message AS message"
        )
        result = dict(cursor.fetchone() or {})
        if user_id:
            cursor.execute(
                """INSERT INTO Audit_Log (user_id, action, entity_type, entity_id, details)
                   VALUES (%s, 'PAYROLL_RUN', 'Payroll', NULL, %s)""",
                (user_id, result.get("message", "")),
            )
        connection.commit()
        return result
    except Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


def mark_paid(payroll_id: int) -> None:
    from database import execute

    execute(
        "UPDATE Payroll SET payment_status = 'Paid' WHERE payroll_id = %s",
        (payroll_id,),
    )
