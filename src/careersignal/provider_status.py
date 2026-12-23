"""Provider health and attribution shared by read interfaces."""

from psycopg import Connection

ATTRIBUTION = {
    "jobicy": ("Jobicy", "https://jobicy.com"),
    "remote-ok": ("Remote OK", "https://remoteok.com"),
    "jooble-gr": ("Jooble Greece", "https://gr.jooble.org"),
}


def provider_status(
    connection: Connection[tuple[object, ...]],
) -> list[dict[str, object]]:
    """Return one status row per live integration with its source credit."""
    rows = connection.execute(
        """
        SELECT s.provider_id, s.status, s.last_attempt_at, s.retry_at,
               r.finished_at, count(o.id), s.reason
        FROM careersignal.provider_sync s
        LEFT JOIN careersignal.ingestion_runs r ON r.id = s.last_success_run_id
        LEFT JOIN careersignal.current_provider_observations o
            ON o.provider_id = s.provider_id
        GROUP BY s.provider_id, s.status, s.last_attempt_at, s.retry_at,
                 r.finished_at, s.reason
        """
    ).fetchall()
    by_id = {row[0]: row[1:] for row in rows}
    result: list[dict[str, object]] = []
    for provider_id, (name, link) in ATTRIBUTION.items():
        status, attempted, retry_at, success, active, reason = by_id.get(
            provider_id, ("never_synced", None, None, None, 0, None)
        )
        result.append(
            {
                "provider": provider_id,
                "attribution": name,
                "provider_url": link,
                "status": status,
                "last_attempt_at": attempted,
                "retry_at": retry_at
                if status == "rate_limited" and reason in (None, "http_429")
                else None,
                "last_success_at": success,
                "current_observations": active,
                "reason": reason,
            }
        )
    return result
