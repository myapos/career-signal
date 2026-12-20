CREATE TABLE careersignal.provider_sync (
    provider_id text PRIMARY KEY REFERENCES careersignal.providers,
    status text NOT NULL CHECK (status IN ('healthy', 'degraded', 'rate_limited')),
    last_attempt_at timestamptz NOT NULL,
    retry_at timestamptz,
    last_success_run_id uuid,
    FOREIGN KEY (last_success_run_id, provider_id)
        REFERENCES careersignal.ingestion_runs (id, provider_id)
);

ALTER TABLE careersignal.source_records
    ADD COLUMN original_title text,
    ADD COLUMN original_company text,
    ADD COLUMN location_text text,
    ADD COLUMN work_policy text NOT NULL DEFAULT 'unknown'
        CHECK (work_policy IN ('remote', 'hybrid', 'onsite', 'unknown'));

CREATE VIEW careersignal.current_provider_observations AS
SELECT observation.*
FROM careersignal.provider_sync sync
JOIN careersignal.source_records observation
    ON observation.run_id = sync.last_success_run_id
WHERE sync.status = 'healthy';
