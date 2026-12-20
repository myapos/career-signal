CREATE OR REPLACE VIEW careersignal.current_provider_observations AS
SELECT observation.*, sync.status AS provider_status
FROM careersignal.provider_sync sync
JOIN careersignal.source_records observation
    ON observation.run_id = sync.last_success_run_id
WHERE sync.status IN ('healthy', 'degraded');
