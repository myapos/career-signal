ALTER TABLE careersignal.source_records
    ADD COLUMN normalized_title text,
    ADD COLUMN normalized_company text,
    ADD COLUMN normalization_version text,
    ADD CONSTRAINT source_records_run_external_unique UNIQUE (run_id, external_id);
