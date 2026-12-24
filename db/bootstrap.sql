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

SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 2
) AS apply_v2 \gset
\if :apply_v2
    \ir migrations/0002_ingestion_observations.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (2);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 3
) AS apply_v3 \gset
\if :apply_v3
    \ir migrations/0003_provider_sync.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (3);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 4
) AS apply_v4 \gset
\if :apply_v4
    \ir migrations/0004_provider_sync_reason.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (4);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 5
) AS apply_v5 \gset
\if :apply_v5
    \ir migrations/0005_optional_job_metadata.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (5);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 6
) AS apply_v6 \gset
\if :apply_v6
    \ir migrations/0006_stale_provider_observations.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (6);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 7
) AS apply_v7 \gset
\if :apply_v7
    \ir migrations/0007_application_role.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (7);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 8
) AS apply_v8 \gset
\if :apply_v8
    \ir migrations/0008_deduplication_operations.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (8);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 9
) AS apply_v9 \gset
\if :apply_v9
    \ir migrations/0009_verified_identity.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (9);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 10
) AS apply_v10 \gset
\if :apply_v10
    \ir migrations/0010_merge_lineage.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (10);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 11
) AS apply_v11 \gset
\if :apply_v11
    \ir migrations/0011_geographic_eligibility.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (11);
\endif
SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 12
) AS apply_v12 \gset
\if :apply_v12
    \ir migrations/0012_skill_evidence.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (12);
\endif

SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 13
) AS apply_v13 \gset
\if :apply_v13
    \ir migrations/0013_description_skill_priorities.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (13);
\endif

SELECT NOT EXISTS (
    SELECT FROM careersignal.schema_migrations WHERE version = 14
) AS apply_v14 \gset
\if :apply_v14
    \ir migrations/0014_candidate_profiles.sql
    INSERT INTO careersignal.schema_migrations (version) VALUES (14);
\endif

COMMIT;
