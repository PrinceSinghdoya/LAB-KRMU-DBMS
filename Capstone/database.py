"""MySQL connection helpers for the Flask application.

Every query uses parameterized SQL. Connections are never autocommitted by
default, so a payroll run can be committed or rolled back as one unit.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Iterator

import mysql.connector
from flask import g

from config import Config


def get_connection() -> mysql.connector.MySQLConnection:
    return mysql.connector.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        password=Config.DB_PASSWORD,
        database=Config.DB_NAME,
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
        autocommit=False,
    )


def get_db() -> mysql.connector.MySQLConnection:
    """One connection per Flask request, stored on the request context."""
    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(_exception: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None and db.is_connected():
        db.close()


def fetchall(sql: str, params: tuple | dict | None = None) -> list[dict[str, Any]]:
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        return cursor.fetchall()
    finally:
        cursor.close()


def fetchone(sql: str, params: tuple | dict | None = None) -> dict[str, Any] | None:
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        return cursor.fetchone()
    finally:
        cursor.close()


def execute(sql: str, params: tuple | dict | None = None) -> int:
    """Execute an INSERT/UPDATE/DELETE on the request connection."""
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(sql, params or ())
        connection.commit()
        return cursor.lastrowid or cursor.rowcount
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


@contextmanager
def transaction() -> Iterator[tuple[mysql.connector.MySQLConnection, Any]]:
    """Explicit transaction boundary used for multi-step operations.

    Usage:
        with transaction() as (conn, cursor):
            cursor.execute("START TRANSACTION")  # optional, connection already opens one
            ...
    On any exception the whole unit of work is rolled back.
    """
    connection = get_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.start_transaction()
        yield connection, cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        if connection.is_connected():
            connection.close()
