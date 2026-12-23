DO $$
BEGIN
    IF (SELECT count(*) FROM careersignal.schema_migrations) <> 12
        OR (SELECT count(*) FROM careersignal.providers) <> 1
        OR (SELECT count(*) FROM careersignal.ingestion_runs) <> 1
        OR (SELECT count(*) FROM careersignal.canonical_jobs) <> 1
        OR (SELECT count(*) FROM careersignal.source_records) <> 1
        OR (SELECT count(*) FROM careersignal.job_field_provenance) <> 2 THEN
        RAISE EXCEPTION 'Unexpected migration or seed row counts';
    END IF;
END
$$;
