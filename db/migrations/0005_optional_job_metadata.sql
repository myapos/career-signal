ALTER TABLE careersignal.source_records
    ADD COLUMN employment_type text,
    ADD COLUMN seniority text,
    ADD COLUMN salary_min numeric CHECK (salary_min > 0),
    ADD COLUMN salary_max numeric CHECK (salary_max > 0),
    ADD COLUMN salary_currency text CHECK (salary_currency ~ '^[A-Z]{3}$'),
    ADD COLUMN salary_period text
        CHECK (salary_period IN ('hour', 'day', 'week', 'month', 'year')),
    ADD CHECK (salary_min <= salary_max),
    ADD CHECK (
        ((salary_min IS NOT NULL OR salary_max IS NOT NULL)
            AND salary_currency IS NOT NULL AND salary_period IS NOT NULL)
        OR
        (salary_min IS NULL AND salary_max IS NULL
            AND salary_currency IS NULL AND salary_period IS NULL)
    );

CREATE OR REPLACE VIEW careersignal.current_provider_observations AS
SELECT observation.*
FROM careersignal.provider_sync sync
JOIN careersignal.source_records observation
    ON observation.run_id = sync.last_success_run_id
WHERE sync.status = 'healthy';
