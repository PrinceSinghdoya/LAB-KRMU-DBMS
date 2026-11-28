"""Leave decision wrapper around the Phase 2 stored procedures."""

from __future__ import annotations

from database import get_db


def decide_leave(leave_id: int, user_id: int, approve: bool) -> str:
    procedure = "sp_ApproveLeave" if approve else "sp_RejectLeave"
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(f"CALL {procedure}(%s, %s, @decision_message)", (leave_id, user_id))
        cursor.execute("SELECT @decision_message AS message")
        message = (cursor.fetchone() or {}).get("message", "Leave updated")
        connection.commit()
        return message
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
