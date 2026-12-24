CREATE TABLE careersignal.candidate_accounts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    google_subject text NOT NULL UNIQUE
        CHECK (length(google_subject) BETWEEN 1 AND 255),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE careersignal.candidate_profiles (
    account_id uuid PRIMARY KEY
        REFERENCES careersignal.candidate_accounts(id) ON DELETE CASCADE,
    skills text[] NOT NULL DEFAULT ARRAY[]::text[],
    experience text NOT NULL DEFAULT '',
    experience_years integer CHECK (
        experience_years IS NULL OR experience_years BETWEEN 0 AND 60
    ),
    seniority text NOT NULL DEFAULT ''
        CHECK (seniority IN (
            '', 'entry', 'junior', 'mid', 'senior',
            'lead', 'principal', 'executive'
        )),
    domain text NOT NULL DEFAULT '',
    goals text NOT NULL DEFAULT '',
    location text NOT NULL DEFAULT '',
    work_policy text NOT NULL DEFAULT ''
        CHECK (work_policy IN ('', 'remote', 'hybrid', 'onsite')),
    employment_type text NOT NULL DEFAULT ''
        CHECK (employment_type IN (
            '', 'full_time', 'part_time', 'contract',
            'freelance', 'internship', 'temporary'
        )),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (cardinality(skills) <= 100)
);

GRANT SELECT, INSERT, DELETE
    ON careersignal.candidate_accounts TO careersignal_app;
GRANT SELECT, INSERT, UPDATE, DELETE
    ON careersignal.candidate_profiles TO careersignal_app;
