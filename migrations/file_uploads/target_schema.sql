-- Target Schema for File Uploads Migration
-- This SQL DDL file creates the target database table, constraints, and indexes
-- Uses CREATE TABLE IF NOT EXISTS to be idempotent
-- Compatible with PostgreSQL, MySQL, and SQLite (based on TARGET_DB_TYPE)

-- emr_fileupload table
CREATE TABLE IF NOT EXISTS emr_fileupload (
    id BIGSERIAL PRIMARY KEY,
    external_id UUID NOT NULL UNIQUE,
    created_date TIMESTAMP WITH TIME ZONE,
    modified_date TIMESTAMP WITH TIME ZONE,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    history JSONB NOT NULL DEFAULT '{}',
    meta JSONB NOT NULL DEFAULT '{}',
    name VARCHAR(2000) NOT NULL,
    internal_name VARCHAR(2000) NOT NULL,
    associating_id VARCHAR(100) NOT NULL,
    file_type VARCHAR(100) NOT NULL,
    file_category VARCHAR(100) NOT NULL,
    upload_completed BOOLEAN NOT NULL DEFAULT FALSE,
    is_archived BOOLEAN NOT NULL DEFAULT FALSE,
    archive_reason TEXT,
    archived_datetime TIMESTAMP WITH TIME ZONE,
    archived_by_id INTEGER,
    created_by_id INTEGER,
    updated_by_id INTEGER,
    
    -- Foreign key constraints
    CONSTRAINT emr_fileupload_archived_by_id_fk
        FOREIGN KEY (archived_by_id)
        REFERENCES users_user(id)
        ON DELETE PROTECT,
    
    CONSTRAINT emr_fileupload_created_by_id_fk
        FOREIGN KEY (created_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL,
    
    CONSTRAINT emr_fileupload_updated_by_id_fk
        FOREIGN KEY (updated_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_fileupload_external_id 
    ON emr_fileupload(external_id);

CREATE INDEX IF NOT EXISTS idx_fileupload_associating_id 
    ON emr_fileupload(associating_id);

CREATE INDEX IF NOT EXISTS idx_fileupload_file_type 
    ON emr_fileupload(file_type);

CREATE INDEX IF NOT EXISTS idx_fileupload_file_category 
    ON emr_fileupload(file_category);

CREATE INDEX IF NOT EXISTS idx_fileupload_created_date 
    ON emr_fileupload(created_date);

CREATE INDEX IF NOT EXISTS idx_fileupload_deleted 
    ON emr_fileupload(deleted);

CREATE INDEX IF NOT EXISTS idx_fileupload_upload_completed 
    ON emr_fileupload(upload_completed);

CREATE INDEX IF NOT EXISTS idx_fileupload_is_archived 
    ON emr_fileupload(is_archived);

-- Composite index for common queries
CREATE INDEX IF NOT EXISTS idx_fileupload_type_associating 
    ON emr_fileupload(file_type, associating_id);

-- Index for JSONB queries on meta field (PostgreSQL specific)
-- Note: This will be ignored by MySQL/SQLite but won't cause errors
CREATE INDEX IF NOT EXISTS idx_fileupload_meta_source 
    ON emr_fileupload USING GIN ((meta -> 'source_medrecseq'));

-- Note: The associating_id field references encounter.external_id (UUID as string)
-- This is a logical foreign key but not enforced by database constraint
-- Validation should be performed in application logic or migration validation



