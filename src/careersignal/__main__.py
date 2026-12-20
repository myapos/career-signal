"""Local command-line entry point."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from uuid import UUID, uuid4

import psycopg

from careersignal.ingestion import ingest
from careersignal.ingestion_repository import PostgresIngestionStore
from careersignal.jobicy import JobicyProvider
from careersignal.jooble import JoobleGreeceProvider
from careersignal.provider_sync import synchronize
from careersignal.providers import FictionalProvider, JobProvider
from careersignal.remote_ok import RemoteOKProvider

_ATTRIBUTION = {
    "jobicy": ("Jobicy", "https://jobicy.com"),
    "remote-ok": ("Remote OK", "https://remoteok.com"),
    "jooble-gr": ("Jooble Greece", "https://gr.jooble.org"),
}


def _show_provider_status(database_url: str) -> int:
    with psycopg.connect(database_url, connect_timeout=3) as connection:
        rows = connection.execute(
            """
            SELECT s.provider_id, s.status, s.last_attempt_at, s.retry_at,
                   r.finished_at, count(o.id), s.reason
            FROM careersignal.provider_sync s
            LEFT JOIN careersignal.ingestion_runs r
                ON r.id = s.last_success_run_id
            LEFT JOIN careersignal.current_provider_observations o
                ON o.provider_id = s.provider_id
            GROUP BY s.provider_id, s.status, s.last_attempt_at, s.retry_at,
                     r.finished_at, s.reason
            """
        ).fetchall()
    by_id = {row[0]: row[1:] for row in rows}
    for provider_id, (name, link) in _ATTRIBUTION.items():
        status, attempted, retry_at, success, active, reason = by_id.get(
            provider_id, ("never_synced", None, None, None, 0, None)
        )
        print(
            json.dumps(
                {
                    "provider": provider_id,
                    "attribution": name,
                    "provider_url": link,
                    "status": status,
                    "last_attempt_at": attempted,
                    "retry_at": (
                        retry_at
                        if status == "rate_limited"
                        and reason in (None, "http_429")
                        else None
                    ),
                    "last_success_at": success,
                    "current_observations": active,
                    "reason": reason,
                },
                default=str,
            )
        )
    return 0


def _show_listings(database_url: str, provider_id: str) -> int:
    with psycopg.connect(database_url, connect_timeout=3) as connection:
        rows = connection.execute(
            """
            SELECT normalized_title, normalized_company, location_text,
                   work_policy, source_url, employment_type, seniority,
                   salary_min, salary_max, salary_currency, salary_period,
                   provider_status
            FROM careersignal.current_provider_observations
            WHERE provider_id = %s
            ORDER BY external_id
            LIMIT 20
            """,
            (provider_id,),
        ).fetchall()
    name, _ = _ATTRIBUTION[provider_id]
    for row in rows:
        (
            title,
            company,
            location,
            work_policy,
            link,
            employment_type,
            seniority,
            salary_min,
            salary_max,
            salary_currency,
            salary_period,
            provider_status,
        ) = row
        print(
            json.dumps(
                {
                    "title": title,
                    "company": company,
                    "location": location,
                    "work_policy": work_policy,
                    "source_url": link,
                    "attribution": name,
                    "employment_type": employment_type,
                    "seniority": seniority,
                    "salary_min": salary_min,
                    "salary_max": salary_max,
                    "salary_currency": salary_currency,
                    "salary_period": salary_period,
                    "provider_status": provider_status,
                    "stale": provider_status == "degraded",
                },
                default=str,
            )
        )
    return 0


def database_readiness(database_url: str | None) -> str:
    """Check connectivity and the required schema migration."""
    if not database_url:
        return "missing_configuration"

    try:
        with psycopg.connect(database_url, connect_timeout=3) as connection:
            connection.execute("SET LOCAL statement_timeout = '3s'")
            row = connection.execute(
                "SELECT EXISTS ("
                "SELECT 1 FROM careersignal.schema_migrations "
                "WHERE version = 7)"
            ).fetchone()
            if not row or not row[0]:
                return "schema_not_ready"
            for query in (
                "SELECT id, title, company "
                "FROM careersignal.canonical_jobs LIMIT 0",
                "SELECT source_url FROM careersignal.source_records LIMIT 0",
                "SELECT field_name "
                "FROM careersignal.job_field_provenance LIMIT 0",
                "SELECT status FROM careersignal.provider_sync LIMIT 0",
                "SELECT provider_status "
                "FROM careersignal.current_provider_observations LIMIT 0",
            ):
                connection.execute(query)
            return "ready"
    except psycopg.errors.UndefinedTable:
        return "schema_not_ready"
    except psycopg.errors.UndefinedColumn:
        return "schema_not_ready"
    except psycopg.errors.InsufficientPrivilege:
        return "database_permissions_missing"
    except (psycopg.Error, ValueError):
        return "database_check_failed"


def main() -> int:
    """Dispatch local commands and return their process exit status."""
    parser = argparse.ArgumentParser(prog="python -m careersignal")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("db-health")
    ingest_parser = subcommands.add_parser("ingest-fictional")
    ingest_parser.add_argument("--run-id", type=UUID)
    live_parser = subcommands.add_parser("ingest")
    live_parser.add_argument("provider", choices=_ATTRIBUTION)
    live_parser.add_argument("--run-id", type=UUID)
    live_parser.add_argument("--keywords")
    live_parser.add_argument("--tag", help="Preview a Jobicy keyword search")
    subcommands.add_parser("provider-status")
    listings = subcommands.add_parser("provider-listings")
    listings.add_argument("provider", choices=_ATTRIBUTION)
    args = parser.parse_args()

    database_url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    if args.command in {"ingest", "provider-status", "provider-listings"}:
        if not database_url:
            parser.error("Set CAREERSIGNAL_DATABASE_URL")
        try:
            if args.command == "provider-status":
                return _show_provider_status(database_url)
            if args.command == "provider-listings":
                return _show_listings(database_url, args.provider)
            provider: JobProvider
            max_pages = 20
            page_interval = 0.0
            preview = False
            if args.provider == "jobicy":
                provider = JobicyProvider(tag=args.tag)
                page_interval = 1 / 30
                preview = bool(args.tag)
            elif args.provider == "remote-ok":
                provider = RemoteOKProvider()
            else:
                key = os.getenv("JOOBLE_GR_API_KEY", "")
                if not key.strip() or not (args.keywords or "").strip():
                    parser.error("Set JOOBLE_GR_API_KEY and pass --keywords")
                provider = JoobleGreeceProvider(key, args.keywords)
                max_pages = 4
            run_id = args.run_id or uuid4()
            with psycopg.connect(
                database_url, connect_timeout=3
            ) as connection:
                outcome = synchronize(
                    connection,
                    provider,
                    run_id,
                    max_pages=max_pages,
                    page_interval=page_interval,
                    preview=preview,
                )
            print(
                json.dumps(
                    {
                        "provider": provider.provider_id,
                        "run_id": str(run_id),
                        "status": outcome.status,
                        "observations": outcome.observations,
                        "retry_at": outcome.retry_at,
                        "reason": outcome.reason,
                        "hint": (
                            "Narrow the provider query and retry."
                            if outcome.reason == "page_limit_reached"
                            else None
                        ),
                    },
                    default=str,
                )
            )
            return (
                0
                if outcome.status
                in {"healthy", "already_completed", "preview"}
                else 1
            )
        except (psycopg.errors.UndefinedColumn, psycopg.errors.UndefinedTable):
            print(
                json.dumps(
                    {
                        "event": "provider_operation_failed",
                        "reason": "schema_not_ready",
                        "hint": "Apply the current database migrations.",
                    }
                ),
                file=sys.stderr,
            )
            return 1
        except (psycopg.Error, ValueError):
            print(
                json.dumps({"event": "provider_operation_failed"}),
                file=sys.stderr,
            )
            return 1
    if args.command == "ingest-fictional":
        if not database_url:
            parser.error("Set CAREERSIGNAL_DATABASE_URL")
        run_id = args.run_id or uuid4()
        try:
            with psycopg.connect(
                database_url, connect_timeout=3
            ) as connection:
                result = ingest(
                    FictionalProvider(),
                    PostgresIngestionStore(connection),
                    run_id,
                )
        except (psycopg.Error, ValueError):
            print(
                json.dumps(
                    {"event": "ingestion_failed", "run_id": str(run_id)}
                ),
                file=sys.stderr,
            )
            return 1
        print(
            json.dumps(
                {
                    "run_id": str(run_id),
                    "observations": result.observations,
                    "already_completed": result.already_completed,
                }
            )
        )
        return 0

    status = database_readiness(database_url)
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
