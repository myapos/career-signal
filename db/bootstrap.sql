BEGIN;
SELECT pg_advisory_xact_lock(75432);
CREATE SCHEMA IF NOT EXISTS careersignal;
CREATE TABLE IF NOT EXISTS careersignal.schema_migrations (
    version integer PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
);

SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 1
) AS apply_v1 \gset
\if :apply_v1
    \ir migrations/0001_job_records.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (1);
\endif
COMMIT;
