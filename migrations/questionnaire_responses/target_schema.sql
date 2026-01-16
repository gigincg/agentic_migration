-- Target Schema for Questionnaire Responses Migration
-- This SQL DDL file creates the target database tables, constraints, and indexes
-- Uses CREATE TABLE IF NOT EXISTS to be idempotent

-- Note: emr_questionnaire table should already exist from configurations/questionnaires
-- This file only creates emr_questionnaireresponse table if it doesn't exist

-- emr_questionnaireresponse table
CREATE TABLE IF NOT EXISTS emr_questionnaireresponse (
    id BIGSERIAL PRIMARY KEY,
    external_id UUID NOT NULL UNIQUE,
    created_date TIMESTAMP WITH TIME ZONE,
    modified_date TIMESTAMP WITH TIME ZONE,
    deleted BOOLEAN NOT NULL DEFAULT FALSE,
    history JSONB NOT NULL DEFAULT '{}',
    meta JSONB NOT NULL DEFAULT '{}',
    subject_id UUID NOT NULL,
    responses JSONB NOT NULL DEFAULT '[]',
    structured_responses JSONB NOT NULL DEFAULT '{}',
    structured_response_type VARCHAR(255),
    questionnaire_id INTEGER,
    patient_id INTEGER NOT NULL,
    encounter_id INTEGER,
    form_submission_id INTEGER,
    created_by_id INTEGER,
    updated_by_id INTEGER,
    
    -- Foreign key constraints
    CONSTRAINT emr_questionnaireresponse_questionnaire_id_fk
        FOREIGN KEY (questionnaire_id)
        REFERENCES emr_questionnaire(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_questionnaireresponse_patient_id_fk
        FOREIGN KEY (patient_id)
        REFERENCES emr_patient(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_questionnaireresponse_encounter_id_fk
        FOREIGN KEY (encounter_id)
        REFERENCES emr_encounter(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_questionnaireresponse_form_submission_id_fk
        FOREIGN KEY (form_submission_id)
        REFERENCES emr_formsubmission(id)
        ON DELETE CASCADE,
    
    CONSTRAINT emr_questionnaireresponse_created_by_id_fk
        FOREIGN KEY (created_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL,
    
    CONSTRAINT emr_questionnaireresponse_updated_by_id_fk
        FOREIGN KEY (updated_by_id)
        REFERENCES users_user(id)
        ON DELETE SET NULL
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_external_id 
    ON emr_questionnaireresponse(external_id);

CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_questionnaire_id 
    ON emr_questionnaireresponse(questionnaire_id);

CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_patient_id 
    ON emr_questionnaireresponse(patient_id);

CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_encounter_id 
    ON emr_questionnaireresponse(encounter_id);

CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_subject_id 
    ON emr_questionnaireresponse(subject_id);

CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_created_date 
    ON emr_questionnaireresponse(created_date);

CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_deleted 
    ON emr_questionnaireresponse(deleted);

-- Index for JSONB queries on meta field
CREATE INDEX IF NOT EXISTS idx_questionnaireresponse_meta_migration_meta 
    ON emr_questionnaireresponse USING GIN ((meta -> 'migration_meta'));

-- Note: emr_questionnaire table should already exist from configurations/questionnaires
-- If it doesn't exist, it should be created separately before running this migration

