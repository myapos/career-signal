CREATE TABLE careersignal.merge_events (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_source_id uuid NOT NULL,
    second_source_id uuid NOT NULL,
    rule_version text NOT NULL,
    previous_job_id uuid NOT NULL REFERENCES careersignal.canonical_jobs,
    target_job_id uuid NOT NULL REFERENCES careersignal.canonical_jobs,
    previous_provenance jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    reversed_at timestamptz,
    FOREIGN KEY (first_source_id, second_source_id, rule_version)
        REFERENCES careersignal.duplicate_candidates,
    CHECK (previous_job_id <> target_job_id)
);

CREATE INDEX source_records_canonical_job
    ON careersignal.source_records (canonical_job_id);

GRANT SELECT, INSERT ON careersignal.duplicate_candidates,
    careersignal.merge_events TO careersignal_app;
GRANT UPDATE (decision) ON careersignal.duplicate_candidates
    TO careersignal_app;
GRANT UPDATE (reversed_at) ON careersignal.merge_events TO careersignal_app;
GRANT INSERT (title, company) ON careersignal.canonical_jobs TO careersignal_app;
GRANT UPDATE (canonical_job_id) ON careersignal.source_records TO careersignal_app;
GRANT INSERT, DELETE ON careersignal.job_field_provenance TO careersignal_app;
