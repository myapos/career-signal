"""Local command-line entry point."""

import argparse
import json
import os
import sys
from datetime import UTC, datetime
from uuid import UUID, uuid4

import psycopg

from careersignal.data_quality import quality_report
from careersignal.dedup_evaluation import evaluate_deduplication
from careersignal.dedup_repository import (
    list_candidates,
    materialize_current_jobs,
    merge_pair,
    record_verified_identity,
    reverse_merge,
    scan_candidates,
)
from careersignal.jobicy import JobicyProvider
from careersignal.jooble import JoobleGreeceProvider
from careersignal.provider_sync import synchronize
from careersignal.providers import FictionalProvider, JobProvider
from careersignal.read_models import current_jobs, job_detail, recent_runs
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
                "WHERE version = 10)"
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


def _dedup_command(args: argparse.Namespace, database_url: str) -> int:
    try:
        with psycopg.connect(database_url, connect_timeout=3) as connection:
            result: object
            if args.command == "dedup-scan":
                result = {
                    "assessed": scan_candidates(connection, limit=args.limit)
                }
            elif args.command == "dedup-merge":
                result = {
                    "merge_event_id": merge_pair(
                        connection, args.first, args.second
                    )
                }
            elif args.command == "dedup-reverse":
                reverse_merge(connection, args.event_id)
                result = {"reversed_merge_event_id": args.event_id}
            elif args.command == "quality-report":
                result = quality_report(connection)
            elif args.command == "canonicalize":
                result = {
                    "linked": materialize_current_jobs(
                        connection, limit=args.limit
                    )
                }
            elif args.command == "dedup-verify-identity":
                record_verified_identity(
                    connection,
                    args.source_id,
                    args.employer_id,
                    args.evidence_url,
                    requisition_id=args.requisition_id,
                    employer_job_url=args.employer_job_url,
                )
                result = {"verified_source_id": args.source_id}
            elif args.command == "jobs":
                result = current_jobs(connection)
            elif args.command == "job":
                result = job_detail(connection, args.job_id)
            elif args.command == "ingestion-runs":
                result = recent_runs(connection)
            else:
                result = list_candidates(
                    connection,
                    limit=args.limit,
                    offset=args.offset,
                    pending_only=args.pending_only,
                )
        print(json.dumps(result, default=str))
        return 0
    except ValueError as error:
        print(json.dumps({"error": str(error)}), file=sys.stderr)
    except psycopg.Error:
        print(
            json.dumps({"error": "database_operation_failed"}), file=sys.stderr
        )
    return 1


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
    scan = subcommands.add_parser("dedup-scan")
    scan.add_argument("--limit", type=int, default=100)
    candidates = subcommands.add_parser("dedup-candidates")
    candidates.add_argument("--limit", type=int, default=100)
    candidates.add_argument("--offset", type=int, default=0)
    candidates.add_argument("--pending-only", action="store_true")
    merge = subcommands.add_parser("dedup-merge")
    merge.add_argument("first", type=UUID)
    merge.add_argument("second", type=UUID)
    reverse = subcommands.add_parser("dedup-reverse")
    reverse.add_argument("event_id", type=int)
    subcommands.add_parser("quality-report")
    materialize = subcommands.add_parser("canonicalize")
    materialize.add_argument("--limit", type=int, default=100)
    evidence = subcommands.add_parser("dedup-verify-identity")
    evidence.add_argument("source_id", type=UUID)
    evidence.add_argument("--employer-id", required=True)
    evidence.add_argument("--evidence-url", required=True)
    evidence.add_argument("--requisition-id")
    evidence.add_argument("--employer-job-url")
    subcommands.add_parser("dedup-evaluate")
    subcommands.add_parser("jobs")
    job = subcommands.add_parser("job")
    job.add_argument("job_id", type=UUID)
    subcommands.add_parser("ingestion-runs")
    args = parser.parse_args()

    if args.command == "dedup-evaluate":
        print(json.dumps(evaluate_deduplication()))
        return 0
    database_url = os.getenv("CAREERSIGNAL_DATABASE_URL")
    if args.command.startswith("dedup-") or args.command in {
        "quality-report",
        "canonicalize",
        "jobs",
        "job",
        "ingestion-runs",
    }:
        if not database_url:
            parser.error("Set CAREERSIGNAL_DATABASE_URL")
        return _dedup_command(args, database_url)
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
                result = synchronize(connection, FictionalProvider(), run_id)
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
                    "already_completed": result.status == "already_completed",
                    "status": result.status,
                }
            )
        )
        return 0 if result.status in {"healthy", "already_completed"} else 1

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
