"""Local command-line entry point."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from uuid import uuid4

import psycopg


def database_readiness(database_url: str | None) -> str:
    if not database_url:
        return "missing_configuration"

    try:
        with psycopg.connect(database_url, connect_timeout=3) as connection:
            connection.execute("SET LOCAL statement_timeout = '3s'")
            row = connection.execute(
                "SELECT EXISTS (SELECT 1 FROM careersignal.schema_migrations WHERE version = 1)"
            ).fetchone()
            return "ready" if row and row[0] else "schema_not_ready"
    except psycopg.errors.UndefinedTable:
        return "schema_not_ready"
    except (psycopg.Error, ValueError):
        return "database_check_failed"


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m careersignal")
    parser.add_argument("command", choices=["db-health"])
    parser.parse_args()

    status = database_readiness(os.getenv("CAREERSIGNAL_DATABASE_URL"))
    print(
        json.dumps(
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "event": "database_readiness",
                "correlation_id": uuid4().hex,
                "status": status,
            }
        ),
        file=sys.stderr,
    )
    return 0 if status == "ready" else 1


if __name__ == "__main__":
    raise SystemExit(main())
