CREATE TABLE careersignal.verified_vacancy_identity (
    source_record_id uuid PRIMARY KEY REFERENCES careersignal.source_records,
    employer_id text NOT NULL CHECK (btrim(employer_id) <> ''),
    requisition_id text CHECK (btrim(requisition_id) <> ''),
    employer_job_url text,
    evidence_url text NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK (requisition_id IS NOT NULL OR employer_job_url IS NOT NULL)
);

CREATE INDEX verified_vacancy_requisition
    ON careersignal.verified_vacancy_identity (employer_id, requisition_id);
CREATE INDEX verified_vacancy_url
    ON careersignal.verified_vacancy_identity (employer_job_url);

ALTER TABLE careersignal.duplicate_candidates
    ADD COLUMN assessed_at timestamptz NOT NULL DEFAULT clock_timestamp();

GRANT SELECT, INSERT ON careersignal.verified_vacancy_identity
    TO careersignal_app;
GRANT UPDATE (evidence, assessed_at) ON careersignal.duplicate_candidates
    TO careersignal_app;
