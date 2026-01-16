# Configurations - Reasoning and Decisions

## Overview

This document explains why each type of configuration is needed and how they support the migration process.

## 1. Questionnaires

### Why Questionnaires Are Needed

In CARE, clinical data is represented as `Questionnaire` and `QuestionnaireResponse` records. Each source clinical data table (e.g., `EMR_VITAL_SIGNS`, `PRESENT_COMPLAINT`, `EMR_DIAGNOSIS`) must have a corresponding `Questionnaire` that defines:
- The structure of the data (questions mapped from table columns)
- The subject type (patient or encounter)
- Metadata for display and search

### Source Data Analysis

From `migrations/patients/source_map.yml`, we identified **25 clinical data tables** with data:
- SSMMEMR schema: 18 tables (~2.5M rows)
- SSMMHOS schema: 7 tables (~2.0M rows)

Each table needs:
1. A `Questionnaire` record (one per table)
2. `QuestionnaireResponse` records (one per row in source table)

### Questionnaire Structure

Each questionnaire is created from a source table by:
1. **Identifying columns**: All columns except identifiers (OP_NO, OP_REGNO, dates, etc.)
2. **Creating questions**: Each column becomes a question in the questionnaire
3. **Determining question type**: Based on column data type (text, number, date, etc.)
4. **Setting subject type**: 
   - `"encounter"` if table has `encounter_link` (direct or date-based)
   - `"patient"` if table has no encounter link

### Example: EMR_VITAL_SIGNS Questionnaire

**Source Table**: `SSMMEMR.EMR_VITAL_SIGNS`
- Columns: `OP_NO`, `OP_REGNO`, `VITAL_SIGNS` (date), `BP_SYSTOLIC`, `BP_DIASTOLIC`, `PULSE`, `TEMPERATURE`, etc.
- **Questionnaire Questions**: All columns except `OP_NO`, `OP_REGNO`, `VITAL_SIGNS` (identifiers)
- **Subject Type**: `"encounter"` (has `OP_REGNO` link)

### ID Generation

- **External ID**: `uuid.uuid5(uuid.NAMESPACE_OID, f"questionnaire-{schema}-{table}")`
- **Slug**: Generated from table name (e.g., `"emr-vital-signs-ssmmemr"`)
- **Title**: Human-readable title (e.g., `"Vital Signs (SSMMEMR)"`)

### Benefits

1. **Flexible Schema**: Can represent any clinical data structure
2. **Searchable**: Questionnaire responses are searchable via JSON queries
3. **Standardized**: All clinical data follows the same pattern
4. **Extensible**: New questions can be added without schema changes

## 2. Patient Identifier Configs

### Why Patient Identifier Configs Are Needed

The source system has multiple patient identifier types:
- `OP_NO`: Primary patient number (NUMBER)
- `OLD_OPNO`: Legacy patient number (VARCHAR2(10))
- `ABHA_NO`: ABHA (Ayushman Bharat Health Account) number (VARCHAR2(50))
- `KHID`: KHID identifier (VARCHAR2(50))

In CARE, patient identifiers are stored as `PatientIdentifier` records, which reference a `PatientIdentifierConfig` that defines:
- The identifier system/type
- Validation rules (regex, uniqueness, required)
- Display name
- Whether it's auto-maintained

### Source Data Analysis

From `migrations/patients/source_meta.yml`:
- `OP_NO`: Present in all patient records (304,922 rows)
- `OLD_OPNO`: May be present in some records
- `ABHA_NO`: May be present in some records (health identifier)
- `KHID`: May be present in some records

### Identifier Config Structure

Each identifier type needs a `PatientIdentifierConfig` with:
- **status**: `"active"` (to enable usage)
- **facility**: `NULL` (instance-level identifiers)
- **config**: JSON containing:
  - `system`: Unique system identifier (e.g., `"op-no"`, `"abha-no"`)
  - `display`: Human-readable name (e.g., `"OP Number"`, `"ABHA Number"`)
  - `use`: Identifier use type (e.g., `"usual"`, `"official"`)
  - `required`: Whether identifier is required
  - `unique`: Whether identifier must be unique
  - `regex`: Validation pattern (if applicable)
  - `description`: Description of the identifier

### Identifier Configs to Create

1. **OP_NO** (Primary Patient Number)
   - System: `"op-no"`
   - Display: `"OP Number"`
   - Use: `"official"`
   - Required: `true`
   - Unique: `true`
   - Regex: `"^[0-9]+$"` (numeric)

2. **OLD_OPNO** (Legacy Patient Number)
   - System: `"old-opno"`
   - Display: `"Old OP Number"`
   - Use: `"usual"`
   - Required: `false`
   - Unique: `false`
   - Regex: `"^[A-Z0-9]+$"` (alphanumeric)

3. **ABHA_NO** (ABHA Number)
   - System: `"abha-no"`
   - Display: `"ABHA Number"`
   - Use: `"official"`
   - Required: `false`
   - Unique: `true`
   - Regex: ABHA format (if known)

4. **KHID** (KHID Identifier)
   - System: `"khid"`
   - Display: `"KHID"`
   - Use: `"usual"`
   - Required: `false`
   - Unique: `false`
   - Regex: Alphanumeric pattern

### ID Generation

- **External ID**: `uuid.uuid5(uuid.NAMESPACE_OID, f"patient-identifier-{system}")`
- **Deterministic**: Same system always generates same UUID

### Benefits

1. **Structured Storage**: Identifiers stored in `PatientIdentifier` table, not just JSON
2. **Searchable**: Can search patients by identifier type
3. **Validated**: Regex validation ensures data quality
4. **Uniqueness**: Can enforce uniqueness where required (OP_NO, ABHA_NO)
5. **Standardized**: Follows FHIR identifier patterns

### Usage in Migration

During patient registration migration:
1. Create `PatientIdentifierConfig` records (if not already created)
2. For each patient, create `PatientIdentifier` records for each identifier type that has a value
3. Link `PatientIdentifier` to `PatientIdentifierConfig` via `config_id`

## 3. Patient Tag Configs

### Why Patient Tag Configs Are Needed (Future Use)

Tags allow categorizing or marking patients for various purposes:
- Clinical categories (e.g., "Diabetic", "Hypertensive")
- Administrative categories (e.g., "VIP", "Insurance")
- Research categories (e.g., "Study Participant")

### Current Status

**Not currently used in migration**, but included for future extensibility.

### Tag Config Structure

If tags are needed, each tag needs a `TagConfig` with:
- **resource**: `"patient"` (indicates this tag applies to patients)
- **status**: `"active"` (to enable usage)
- **display**: Human-readable tag name
- **category**: Tag category (e.g., `"clinical"`, `"admin"`, `"research"`)
- **description**: Description of what the tag represents
- **facility**: `NULL` (instance-level) or specific facility
- **organization**: `NULL` (instance-level) or specific organization

### ID Generation

- **External ID**: `uuid.uuid5(uuid.NAMESPACE_OID, f"patient-tag-{slug}")`
- **Slug**: Generated from display name (e.g., `"diabetic"` → `"diabetic"`)

### Benefits (When Used)

1. **Categorization**: Easy filtering and grouping of patients
2. **Search**: Can search patients by tags
3. **Reporting**: Can generate reports by tag categories
4. **Workflow**: Can trigger workflows based on tags

## Configuration Creation Strategy

### Execution Order

1. **Patient Identifier Configs** (create first)
   - Required before patient migration
   - Can be created independently
   
2. **Questionnaires** (create before or during clinical data migration)
   - Required before creating QuestionnaireResponse records
   - Can be created in batch for all clinical tables
   
3. **Patient Tag Configs** (optional, create as needed)
   - Not required for initial migration
   - Can be added later if tags are needed

### Idempotency

All configurations use deterministic UUIDs, so:
- Re-running configuration creation is safe (won't create duplicates)
- Can check if config exists before creating
- Same source always generates same UUID

### Validation

Before creating configurations:
1. Check if config already exists (by `external_id`)
2. Validate required fields
3. Ensure uniqueness where required (e.g., questionnaire slug, identifier system)

## Dependencies

- **Questionnaires**: No dependencies
- **Patient Identifier Configs**: No dependencies
- **Patient Tag Configs**: No dependencies

All configurations are standalone and can be created independently.

## Output Format

All configurations are output as SQL INSERT statements:
- `questionnaires/output/questionnaires.sql`
- `patient_identifiers/output/patient_identifier_configs.sql`
- `patient_tags/output/patient_tag_configs.sql` (if needed)

Each SQL file contains:
- INSERT statements for configuration records
- Comments explaining each configuration
- References to source data (for traceability)




