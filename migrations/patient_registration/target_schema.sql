-- Target Schema for Patient Registration Migration
-- This SQL DDL file creates the target database tables, constraints, and indexes
-- Uses CREATE TABLE IF NOT EXISTS to be idempotent
-- Compatible with PostgreSQL

-- emr_patient table
CREATE TABLE IF NOT EXISTS emr_patient (
    id INTEGER PRIMARY KEY,
    external_id UUID NOT NULL UNIQUE,
    created_date TIMESTAMP WITH TIME ZONE,
    modified_date TIMESTAMP WITH TIME ZONE,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    history JSONB NOT NULL DEFAULT '{}',
    meta JSONB NOT NULL DEFAULT '{}',
    name VARCHAR(200) NOT NULL,
    gender VARCHAR(35) NOT NULL,
    phone_number VARCHAR(14) DEFAULT '',
    emergency_phone_number VARCHAR(14) DEFAULT '',
    address TEXT DEFAULT '',
    permanent_address TEXT DEFAULT '',
    pincode INTEGER,
    date_of_birth DATE,
    year_of_birth INTEGER,
    deceased_datetime TIMESTAMP WITH TIME ZONE,
    marital_status VARCHAR(50),
    blood_group VARCHAR(16) DEFAULT '',
    geo_organization_id INTEGER,
    organization_cache INTEGER[] DEFAULT '{}',
    users_cache INTEGER[] DEFAULT '{}',
    instance_identifiers JSONB DEFAULT '[]',
    facility_identifiers JSONB DEFAULT '{}',
    instance_tags INTEGER[] DEFAULT '{}',
    facility_tags JSONB DEFAULT '{}',
    extensions JSONB DEFAULT '{}',
    created_by_id INTEGER,
    updated_by_id INTEGER,
    
    -- Constraints
    CONSTRAINT emr_patient_year_of_birth_check CHECK (year_of_birth >= 1900),
    
    -- Foreign key constraints
    CONSTRAINT emr_patient_geo_organization_id_fk
        FOREIGN KEY (geo_organization_id)
        REFERENCES emr_organization(id)
        ON DELETE SET NULL,
    
    CONSTRAINT emr_patient_created_by_id_fk
        FOREIGN KEY (created_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL,
    
    CONSTRAINT emr_patient_updated_by_id_fk
        FOREIGN KEY (updated_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL
);

-- emr_patientidentifierconfig table
CREATE TABLE IF NOT EXISTS emr_patientidentifierconfig (
    id BIGSERIAL PRIMARY KEY,
    external_id UUID NOT NULL UNIQUE,
    created_date TIMESTAMP WITH TIME ZONE,
    modified_date TIMESTAMP WITH TIME ZONE,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    history JSONB NOT NULL DEFAULT '{}',
    meta JSONB NOT NULL DEFAULT '{}',
    status VARCHAR(255) NOT NULL,
    facility_id INTEGER,
    config JSONB DEFAULT '{}',
    created_by_id INTEGER,
    updated_by_id INTEGER,
    
    -- Foreign key constraints
    CONSTRAINT emr_patientidentifierconfig_facility_id_fk
        FOREIGN KEY (facility_id)
        REFERENCES facility_facility(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_patientidentifierconfig_created_by_id_fk
        FOREIGN KEY (created_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL,
    
    CONSTRAINT emr_patientidentifierconfig_updated_by_id_fk
        FOREIGN KEY (updated_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL
);

-- emr_patientidentifier table
CREATE TABLE IF NOT EXISTS emr_patientidentifier (
    id BIGSERIAL PRIMARY KEY,
    external_id UUID NOT NULL UNIQUE,
    created_date TIMESTAMP WITH TIME ZONE,
    modified_date TIMESTAMP WITH TIME ZONE,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    history JSONB NOT NULL DEFAULT '{}',
    meta JSONB NOT NULL DEFAULT '{}',
    facility_id INTEGER,
    patient_id INTEGER NOT NULL,
    config_id INTEGER NOT NULL,
    value VARCHAR(1024) NOT NULL,
    created_by_id INTEGER,
    updated_by_id INTEGER,
    
    -- Foreign key constraints
    CONSTRAINT emr_patientidentifier_facility_id_fk
        FOREIGN KEY (facility_id)
        REFERENCES facility_facility(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_patientidentifier_patient_id_fk
        FOREIGN KEY (patient_id)
        REFERENCES emr_patient(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_patientidentifier_config_id_fk
        FOREIGN KEY (config_id)
        REFERENCES emr_patientidentifierconfig(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_patientidentifier_created_by_id_fk
        FOREIGN KEY (created_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL,
    
    CONSTRAINT emr_patientidentifier_updated_by_id_fk
        FOREIGN KEY (updated_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL
);

-- Indexes for emr_patient
CREATE INDEX IF NOT EXISTS idx_patient_external_id 
    ON emr_patient(external_id);

CREATE INDEX IF NOT EXISTS idx_patient_name 
    ON emr_patient(name);

CREATE INDEX IF NOT EXISTS idx_patient_phone_number 
    ON emr_patient(phone_number);

CREATE INDEX IF NOT EXISTS idx_patient_date_of_birth 
    ON emr_patient(date_of_birth);

CREATE INDEX IF NOT EXISTS idx_patient_year_of_birth 
    ON emr_patient(year_of_birth);

CREATE INDEX IF NOT EXISTS idx_patient_created_date 
    ON emr_patient(created_date);

CREATE INDEX IF NOT EXISTS idx_patient_deleted 
    ON emr_patient(deleted);

CREATE INDEX IF NOT EXISTS idx_patient_geo_organization_id 
    ON emr_patient(geo_organization_id);

-- Index for JSONB queries on instance_identifiers field (PostgreSQL specific)
CREATE INDEX IF NOT EXISTS idx_patient_instance_identifiers 
    ON emr_patient USING GIN (instance_identifiers);

-- Indexes for emr_patientidentifierconfig
CREATE INDEX IF NOT EXISTS idx_patientidentifierconfig_external_id 
    ON emr_patientidentifierconfig(external_id);

CREATE INDEX IF NOT EXISTS idx_patientidentifierconfig_facility_id 
    ON emr_patientidentifierconfig(facility_id);

CREATE INDEX IF NOT EXISTS idx_patientidentifierconfig_status 
    ON emr_patientidentifierconfig(status);

CREATE INDEX IF NOT EXISTS idx_patientidentifierconfig_deleted 
    ON emr_patientidentifierconfig(deleted);

-- Indexes for emr_patientidentifier
CREATE INDEX IF NOT EXISTS idx_patientidentifier_external_id 
    ON emr_patientidentifier(external_id);

CREATE INDEX IF NOT EXISTS idx_patientidentifier_patient_id 
    ON emr_patientidentifier(patient_id);

CREATE INDEX IF NOT EXISTS idx_patientidentifier_config_id 
    ON emr_patientidentifier(config_id);

CREATE INDEX IF NOT EXISTS idx_patientidentifier_value 
    ON emr_patientidentifier(value);

CREATE INDEX IF NOT EXISTS idx_patientidentifier_deleted 
    ON emr_patientidentifier(deleted);

CREATE INDEX IF NOT EXISTS idx_patientidentifier_facility_id 
    ON emr_patientidentifier(facility_id);

-- Composite index for common queries
CREATE INDEX IF NOT EXISTS idx_patientidentifier_patient_config 
    ON emr_patientidentifier(patient_id, config_id);


