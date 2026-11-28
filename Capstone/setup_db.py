"""Create the MySQL database and execute every SQL script in order.

Usage (Windows PowerShell):
    python setup_db.py
    python setup_db.py --host 127.0.0.1 --port 3306 --user root --password ""
    python setup_db.py --skip-sample          # useful for trigger tests
    python setup_db.py --only database/functions.sql

The script understands MySQL's DELIMITER directive, which mysql-connector
does not handle natively.
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

try:
    import mysql.connector
    from mysql.connector import Error
except ImportError:
    sys.exit("mysql-connector-python is required: pip install -r requirements.txt")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent
SCRIPT_ORDER = [
    "database/schema.sql",
    "database/functions.sql",
    "database/procedures.sql",
    "database/triggers.sql",
    "database/indexes.sql",
    "database/sample_data.sql",
    "database/security.sql",
]


def iter_statements(sql: str):
    """Yield individual SQL statements, honouring DELIMITER changes."""
    # Full-line comments are removed. Inline comments are harmless.
    sql = re.sub(r"(?m)^\s*--[^\n]*$", "", sql)
    delimiter = ";"
    buffer: list[str] = []

    for line in sql.splitlines():
        match = re.match(r"^\s*DELIMITER\s+(\S+)", line, re.IGNORECASE)
        if match:
            if "".join(buffer).strip():
                yield "".join(buffer)
            buffer = []
            delimiter = match.group(1)
            continue

        buffer.append(line + "\n")
        if line.rstrip().endswith(delimiter):
            statement = "".join(buffer).rstrip()
            if statement.endswith(delimiter):
                statement = statement[: -len(delimiter)]
            if statement.strip():
                yield statement
            buffer = []

    if "".join(buffer).strip():
        yield "".join(buffer)


def run_script(cursor, path: Path, tolerant_indexes: bool = True) -> int:
    if not path.exists():
        print(f"[SKIP] {path.relative_to(BASE_DIR)} (not found)")
        return 0

    count = 0
    for statement in iter_statements(path.read_text(encoding="utf-8")):
        try:
            cursor.execute(statement)
            # Consume every result set produced by CALL/SELECT statements,
            # otherwise mysql-connector reports "Unread result found".
            while True:
                try:
                    cursor.fetchall()
                except Error:
                    pass
                if not cursor.nextset():
                    break
            count += 1
        except Error as exc:
            # Re-running the setup should not fail on indexes that already
            # exist (MySQL 8 has no CREATE INDEX IF NOT EXISTS).
            if tolerant_indexes and exc.errno in (1061, 1050):
                continue
            raise RuntimeError(
                f"Failed in {path.name}: {exc}\n\nStatement:\n{statement[:600]}"
            ) from exc
    print(f"[ OK ] {path.relative_to(BASE_DIR)} - {count} statements")
    return count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default=os.getenv("DB_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("DB_PORT", "3306")))
    parser.add_argument("--user", default=os.getenv("DB_USER", "root"))
    parser.add_argument("--password", default=os.getenv("DB_PASSWORD", ""))
    parser.add_argument("--database", default=os.getenv("DB_NAME", "payroll_attendance_db"))
    parser.add_argument("--skip-sample", action="store_true")
    parser.add_argument("--only", help="Run a single SQL file relative to project root")
    args = parser.parse_args()

    connection = mysql.connector.connect(
        host=args.host,
        port=args.port,
        user=args.user,
        password=args.password,
        autocommit=True,
    )
    cursor = connection.cursor()
    # schema.sql creates and selects the database; other scripts contain USE.

    try:
        if args.only:
            run_script(cursor, BASE_DIR / args.only)
        else:
            scripts = [s for s in SCRIPT_ORDER if not (args.skip_sample and s.endswith("sample_data.sql"))]
            for script in scripts:
                run_script(cursor, BASE_DIR / script)
    finally:
        cursor.close()
        connection.close()

    print("\nDatabase setup completed successfully.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (Error, RuntimeError) as exc:
        print(f"[FAIL] {exc}", file=sys.stderr)
        sys.exit(1)
