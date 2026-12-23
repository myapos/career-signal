ALTER TABLE careersignal.source_records ADD COLUMN eligibility_text text;

-- Older Jobicy observations stored jobGeo in the location column.
UPDATE careersignal.source_records
SET eligibility_text = nullif(btrim(location_text), ''),
    location_text = NULL
WHERE provider_id = 'jobicy' AND location_text IS NOT NULL;

CREATE OR REPLACE VIEW careersignal.current_provider_observations AS
SELECT o.id, o.provider_id, o.run_id, o.external_id, o.canonical_job_id,
       o.source_url, o.observed_at, o.payload_hash, o.normalized_title,
       o.normalized_company, o.normalization_version, o.original_title,
       o.original_company, o.location_text, o.work_policy,
       o.employment_type, o.seniority, o.salary_min, o.salary_max,
       o.salary_currency, o.salary_period, sync.status AS provider_status,
       o.eligibility_text
FROM careersignal.provider_sync sync
JOIN careersignal.source_records o ON o.run_id = sync.last_success_run_id
WHERE sync.status IN ('healthy', 'degraded');
