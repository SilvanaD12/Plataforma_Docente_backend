@'
-- migrate:up
CREATE TABLE IF NOT EXISTS ep004_referentes (
    id VARCHAR(64) PRIMARY KEY,
    teacher_id VARCHAR(128) NOT NULL,
    unit_id VARCHAR(128) NOT NULL,
    document_id VARCHAR(128) NULL,
    name VARCHAR(200) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    fragment_ids_json TEXT NOT NULL DEFAULT '[]',
    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_ep004_referentes_teacher_id ON ep004_referentes (teacher_id);
CREATE INDEX IF NOT EXISTS idx_ep004_referentes_unit_id ON ep004_referentes (unit_id);
CREATE INDEX IF NOT EXISTS idx_ep004_referentes_document_id ON ep004_referentes (document_id);

-- migrate:down
DROP INDEX IF EXISTS idx_ep004_referentes_document_id;
DROP INDEX IF EXISTS idx_ep004_referentes_unit_id;
DROP INDEX IF EXISTS idx_ep004_referentes_teacher_id;
DROP TABLE IF EXISTS ep004_referentes;
'@ | Set-Content -Encoding UTF8 backend/database/migrations/20261202000001_referents.sql