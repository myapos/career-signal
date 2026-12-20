BEGIN;
INSERT INTO careersignal.providers (id) VALUES ('fictional') ON CONFLICT DO NOTHING;
INSERT INTO careersignal.ingestion_runs (id, provider_id, started_at, finished_at)
VALUES ('00000000-0000-4000-8000-000000000001', 'fictional', '2026-01-01Z', '2026-01-01Z')
ON CONFLICT DO NOTHING;
INSERT INTO careersignal.canonical_jobs (id, title, company)
VALUES ('00000000-0000-4000-8000-000000000002', 'Backend Engineer', 'Example Observatory')
ON CONFLICT DO NOTHING;
INSERT INTO careersignal.source_records
    (id, provider_id, run_id, external_id, canonical_job_id, source_url, observed_at)
VALUES (
    '00000000-0000-4000-8000-000000000003', 'fictional',
    '00000000-0000-4000-8000-000000000001', 'example-backend',
    '00000000-0000-4000-8000-000000000002',
    'https://example.invalid/jobs/backend', '2026-01-01Z'
) ON CONFLICT DO NOTHING;
INSERT INTO careersignal.job_field_provenance
    (canonical_job_id, field_name, source_record_id, transformation_version)
VALUES (
    '00000000-0000-4000-8000-000000000002', 'title',
    '00000000-0000-4000-8000-000000000003', 'seed-v1'
), (
    '00000000-0000-4000-8000-000000000002', 'company',
    '00000000-0000-4000-8000-000000000003', 'seed-v1'
) ON CONFLICT DO NOTHING;
COMMIT;
