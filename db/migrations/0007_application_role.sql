CREATE ROLE careersignal_app
    NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;

GRANT USAGE ON SCHEMA careersignal TO careersignal_app;

GRANT SELECT ON
    careersignal.schema_migrations,
    careersignal.canonical_jobs,
    careersignal.source_records,
    careersignal.job_field_provenance,
    careersignal.ingestion_runs,
    careersignal.provider_sync,
    careersignal.current_provider_observations
TO careersignal_app;

GRANT INSERT (id) ON careersignal.providers TO careersignal_app;
GRANT INSERT (id, provider_id, started_at), UPDATE (finished_at)
    ON careersignal.ingestion_runs TO careersignal_app;
GRANT INSERT ON careersignal.source_records TO careersignal_app;
GRANT INSERT, UPDATE ON careersignal.provider_sync TO careersignal_app;
