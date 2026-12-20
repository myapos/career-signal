CREATE TABLE careersignal.providers (
    id text PRIMARY KEY,
    enabled boolean NOT NULL DEFAULT false,
    description_retention interval NOT NULL DEFAULT interval '0 seconds',
    CHECK (description_retention BETWEEN interval '0 seconds' AND interval '24 hours')
);

CREATE TABLE careersignal.ingestion_runs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_id text NOT NULL REFERENCES careersignal.providers,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    UNIQUE (id, provider_id),
    CHECK (finished_at >= started_at)
);

CREATE TABLE careersignal.canonical_jobs (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    title text NOT NULL,
    company text NOT NULL
);

CREATE TABLE careersignal.source_records (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_id text NOT NULL REFERENCES careersignal.providers,
    run_id uuid NOT NULL,
    external_id text NOT NULL,
    canonical_job_id uuid REFERENCES careersignal.canonical_jobs,
    source_url text NOT NULL,
    observed_at timestamptz NOT NULL DEFAULT now(),
    payload_hash text,
    FOREIGN KEY (run_id, provider_id) REFERENCES careersignal.ingestion_runs (id, provider_id),
    UNIQUE (canonical_job_id, id)
);

CREATE INDEX source_records_external_identity
    ON careersignal.source_records (provider_id, external_id, observed_at DESC);

CREATE TABLE careersignal.job_field_provenance (
    canonical_job_id uuid NOT NULL REFERENCES careersignal.canonical_jobs,
    field_name text NOT NULL,
    source_record_id uuid NOT NULL,
    transformation_version text NOT NULL,
    PRIMARY KEY (canonical_job_id, field_name, source_record_id),
    FOREIGN KEY (canonical_job_id, source_record_id)
        REFERENCES careersignal.source_records (canonical_job_id, id)
);

CREATE TABLE careersignal.duplicate_candidates (
    first_source_id uuid NOT NULL REFERENCES careersignal.source_records,
    second_source_id uuid NOT NULL REFERENCES careersignal.source_records,
    rule_version text NOT NULL,
    evidence jsonb NOT NULL,
    decision text NOT NULL DEFAULT 'pending'
        CHECK (decision IN ('pending', 'accepted', 'rejected', 'reversed')),
    PRIMARY KEY (first_source_id, second_source_id, rule_version),
    CHECK (first_source_id < second_source_id)
);
