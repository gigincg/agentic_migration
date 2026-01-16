# Questionnaires Configuration

## Overview

This directory contains the configuration for creating `Questionnaire` records that represent clinical data tables from the source system.

## Purpose

Each clinical data table from the source Oracle database becomes a `Questionnaire` in CARE. The questionnaire defines the structure of the data (questions mapped from table columns) and how it should be stored and displayed.

## Source Data

From `migrations/patients/source_map.yml`, we identified **25 clinical data tables** with data:

### SSMMEMR Schema (18 tables)
- `EMR_CKEDITOR` (81,048 rows)
- `PRESENT_COMPLAINT` (234,386 rows)
- `EMR_VITAL_SIGNS` (101,071 rows)
- `EMR_DIAGNOSIS` (90,340 rows)
- `EMR_MEDICIN1` (229,855 rows)
- `EMR_MEDICIN2` (894,191 rows)
- `EMR_SERVICE` (13,065 rows)
- `EMR_SERVICE1` (9,137 rows)
- `EMR_REFERENCE` (461 rows)
- `EMR_DET` (244,694 rows)
- `PATIENT_ALLERGY` (9,582 rows)
- `FOLLOWUP_ADVICE` (126,441 rows)
- `GENRAL_SYS_EXM` (70,257 rows)
- `PASTFAMILYHISTORY` (47,700 rows)
- `DISCHARGE3_MED` (7 rows)
- `OUTSIDE_INVESTIGATION` (77,054 rows)
- `PROCEDURE_POSTOP` (39,930 rows)
- `PATIENT_DATA_MASTER` (195 rows)
- `PATIENT_DATA_TRANS` (36,138 rows)

### SSMMHOS Schema (7 tables)
- `EMR_CKEDITOR` (5,700 rows)
- `EMR_VITAL_SIGNS` (1,884 rows)
- `EMR_MEDICIN1` (329,088 rows)
- `EMR_MEDICIN2` (1,932,589 rows)
- `EMR_DET` (10,365 rows)
- `EMR_SERVICE` (7,363 rows)
- `EMR_SERVICE1` (4,723 rows)
- `EMR_REFERENCE` (3 rows)
- `PATIENT_ALLERGY` (7 rows)
- `PATIENT_REMARKS` (522 rows)
- `MEDICAL_RECORDS` (4,419 rows)
- `DISCHARGE3_MED` (1 row)

## Questionnaire Structure

Each questionnaire is created by:

1. **Inspecting source table columns**: Query the Oracle database to get column names and types
2. **Identifying identifier columns**: Exclude columns like `OP_NO`, `OP_REGNO`, `INREGNO`, date columns used for linking
3. **Creating questions**: Each remaining column becomes a question in the questionnaire
4. **Determining question type**: Map Oracle data types to questionnaire question types
5. **Setting subject type**: 
   - `"encounter"` if table has `encounter_link` (direct identifier or date-based)
   - `"patient"` if table has no encounter link

## Questionnaire Fields

Each questionnaire record contains:

- **external_id**: Deterministic UUID (`uuid.uuid5(uuid.NAMESPACE_OID, f"questionnaire-{schema}-{table}")`)
- **version**: `"1.0"` (initial version)
- **slug**: Generated from table name (e.g., `"emr-vital-signs-ssmmemr"`)
- **title**: Human-readable title (e.g., `"Vital Signs (SSMMEMR)"`)
- **description**: Description of the clinical data type
- **subject_type**: `"patient"` or `"encounter"`
- **status**: `"active"` (to enable usage)
- **questions**: JSON structure containing question definitions
- **organization_cache**: Empty array (default)
- **internal_organization_cache**: Empty array (default)
- **tags**: Empty array (default)

## Question Structure

Each question in the `questions` JSON array contains:

```json
{
  "id": "<deterministic-uuid>",
  "type": "<question-type>",
  "text": "<column-name>",
  "required": false,
  "options": []
}
```

Question types:
- `"text"`: VARCHAR2, CHAR, CLOB columns
- `"number"`: NUMBER columns
- `"date"`: DATE columns
- `"boolean"`: CHAR(1) with Y/N values

## Encounter Linking

Questionnaires are linked to encounters based on the source table's `encounter_link` strategy:

1. **Direct identifier link** (e.g., `OP_REGNO`): Subject type = `"encounter"`
2. **Date-based fallback**: Subject type = `"encounter"` (matched by date)
3. **No encounter link**: Subject type = `"patient"` (patient-level data)

## Output

**File**: `output/questionnaires.sql`

Contains SQL INSERT statements for all questionnaire records. Each INSERT includes:
- Deterministic `external_id` for reference by clinical data migration
- Complete `questions` JSON structure
- Proper `subject_type` based on encounter linking strategy

## Generation

Questionnaires are generated using the `generate_questionnaires.py` script:

```bash
python configurations/questionnaires/generate_questionnaires.py
```

This script:
1. Reads clinical data table metadata from `migrations/questionnaire_responses/source_meta.yml`
2. Queries source database to get column metadata for each table
3. Identifies identifier columns (OP_NO, OP_REGNO, date columns, etc.)
4. Creates questions from remaining columns
5. Determines subject_type based on encounter linking strategy
6. Generates SQL INSERT statements for all questionnaires
7. Writes output to `output/questionnaires.sql`

## Usage

1. **Generate questionnaires**: Run `python configurations/questionnaires/generate_questionnaires.py`
2. **Load questionnaires**: Execute `output/questionnaires.sql` in target database
3. **Run clinical data migration**: Execute `migrations/questionnaire_responses/process.py` (references questionnaires via slug)

## Example

```sql
INSERT INTO emr_questionnaire (
    external_id,
    version,
    slug,
    title,
    description,
    subject_type,
    status,
    questions,
    organization_cache,
    internal_organization_cache,
    tags,
    created_date,
    modified_date,
    deleted
) VALUES (
    '550e8400-e29b-41d4-a716-446655440000',  -- Generated UUID
    '1.0',
    'emr-vital-signs-ssmmemr',
    'Vital Signs (SSMMEMR)',
    'Vital signs measurements from SSMMEMR schema',
    'encounter',  -- Has OP_REGNO link
    'active',
    '[
        {"id": "...", "type": "number", "text": "BP_SYSTOLIC", "required": false},
        {"id": "...", "type": "number", "text": "BP_DIASTOLIC", "required": false},
        {"id": "...", "type": "number", "text": "PULSE", "required": false}
    ]'::jsonb,
    '{}'::integer[],
    '{}'::integer[],
    '{}'::integer[],
    NOW(),
    NOW(),
    false
);
```


