-- Create tables for sync logic

CREATE TABLE IF NOT EXISTS sync_mapping (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    salesforce_id VARCHAR(255) UNIQUE NOT NULL,
    sap_id VARCHAR(255) UNIQUE NOT NULL,
    entity_type VARCHAR(50) NOT NULL,
    last_sync_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_hash TEXT,
    sync_status VARCHAR(20) DEFAULT 'synced'
);

CREATE INDEX IF NOT EXISTS idx_sync_mapping_salesforce_id ON sync_mapping(salesforce_id);
CREATE INDEX IF NOT EXISTS idx_sync_mapping_sap_id ON sync_mapping(sap_id);

CREATE TABLE IF NOT EXISTS sync_audit_logs (
    id SERIAL PRIMARY KEY,
    mapping_id UUID REFERENCES sync_mapping(id) ON DELETE CASCADE,
    source_system VARCHAR(50),
    payload JSONB,
    status VARCHAR(20),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_sync_audit_logs_mapping_id ON sync_audit_logs(mapping_id);
