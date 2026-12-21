ALTER TABLE careersignal.source_records
    ADD COLUMN canonical_anchor_source_id uuid
        REFERENCES careersignal.source_records,
    ADD CHECK (canonical_anchor_source_id <> id);

CREATE INDEX source_records_canonical_anchor
    ON careersignal.source_records (canonical_anchor_source_id);

CREATE TABLE careersignal.merge_event_sources (
    event_id bigint NOT NULL REFERENCES careersignal.merge_events,
    source_record_id uuid NOT NULL REFERENCES careersignal.source_records,
    previous_provenance jsonb NOT NULL,
    PRIMARY KEY (event_id, source_record_id)
);

INSERT INTO careersignal.merge_event_sources
    (event_id, source_record_id, previous_provenance)
SELECT id, second_source_id, previous_provenance FROM careersignal.merge_events;

GRANT SELECT, INSERT ON careersignal.merge_event_sources TO careersignal_app;
GRANT UPDATE (canonical_anchor_source_id)
    ON careersignal.source_records TO careersignal_app;
