# Implementation Notes for Questionnaire Responses Migration

## Critical Requirements

### 1. Encounter ID Understanding

**OP_REGNO is ALWAYS the Encounter ID**
- `OP_REGNO` from `SSMMHOS.OP_REG_MST` is the encounter ID for all encounters (both OP and IP)
- If an encounter is inpatient, there will be a corresponding `IPREG` row with `IPREG.OPREGNO = OP_REGNO`
- The encounter ID in `emr_encounter` is always `OP_REGNO`, regardless of whether it's OP or IP
- When clinical data has `OP_REGNO`, use it directly: `encounter_id = OP_REGNO`
- When clinical data has `INREGNO`, first map to `OP_REGNO` via `IPREG.OPREGNO`, then use: `encounter_id = OP_REGNO`

### 2. Date-Based Matching with Patient Verification

**ALL date-based encounter matching MUST verify BOTH conditions:**
1. **Patient Match**: `clinical_data.OP_NO = encounter.patient.OP_NO`
2. **Date Match**: `clinical_data.date_column = encounter.date`

**Never match by date alone** - this would risk linking clinical data to the wrong patient's encounter.

### 3. Migration Metadata in Meta Field

Every `QuestionnaireResponse` record must include migration metadata in the `meta` field:

```json
{
  "migration_meta": {
    "source_table": "SSMMEMR.PRESENT_COMPLAINT",
    "source_fields": {
      "OP_NO": "OP_NO",
      "A_DATE": "A_DATE",
      "COMPLAINT": "COMPLAINT",
      "ROWID": "ROWID"
    }
  }
}
```

The `source_fields` object should include:
- Patient identifier (`OP_NO`)
- Encounter identifier (`OP_REGNO`, `INREGNO`, or date column used)
- All clinical data columns included in the questionnaire response
- Primary key (e.g., `ROWID`)

## Implementation Checklist

For each clinical data table:

- [ ] Identify source table schema and name
- [ ] Identify all source columns to be migrated
- [ ] Determine encounter linking strategy:
  - [ ] Direct `OP_REGNO` link (if available)
  - [ ] Direct `INREGNO` link (map to `OP_REGNO` first)
  - [ ] Date-based matching (with BOTH patient and date verification)
  - [ ] Patient-level only (if no encounter found)
- [ ] Generate Questionnaire record (or reference existing)
- [ ] Generate QuestionnaireResponse records with:
  - [ ] `external_id` (deterministic UUID)
  - [ ] `questionnaire_id` (from Questionnaire)
  - [ ] `subject_id` (patient or encounter external_id)
  - [ ] `responses` (JSON array of question/answer pairs)
  - [ ] `patient_id` (from OP_NO lookup)
  - [ ] `encounter_id` (from encounter linking strategy)
  - [ ] `meta.migration_meta` (source_table and source_fields)
- [ ] Validate all constraints
- [ ] Test against target test database

## SQL Generation Pattern

```sql
INSERT INTO emr_questionnaireresponse (
    external_id,
    questionnaire_id,
    subject_id,
    responses,
    structured_responses,
    patient_id,
    encounter_id,
    history,
    meta,
    created_date,
    modified_date,
    deleted
) VALUES (
    '<deterministic_uuid>'::uuid,
    (SELECT id FROM emr_questionnaire WHERE slug = '<questionnaire_slug>'),
    '<patient_or_encounter_external_id>'::uuid,
    '<responses_json>'::jsonb,
    '{}'::jsonb,
    (SELECT id FROM emr_patient WHERE external_id = '<patient_external_id>'::uuid),
    <encounter_id>,  -- NULL if patient-level only
    '{}'::jsonb,
    '{
        "migration_meta": {
            "source_table": "SCHEMA.TABLE_NAME",
            "source_fields": {
                "OP_NO": "OP_NO",
                "OP_REGNO": "OP_REGNO",  -- if available
                "A_DATE": "A_DATE",  -- date column used
                "COLUMN1": "COLUMN1",  -- clinical data columns
                "ROWID": "ROWID"  -- primary key
            }
        }
    }'::jsonb,
    NOW(),
    NOW(),
    FALSE
);
```

## Encounter Linking Priority

1. **Direct OP_REGNO**: Use `OP_REGNO` directly as `encounter_id`
2. **Direct INREGNO**: Map `INREGNO` → `OP_REGNO` via `IPREG`, then use `OP_REGNO` as `encounter_id`
3. **Date-based with Patient Verification**: Match by BOTH `OP_NO` AND date
4. **Patient-level only**: Set `encounter_id = NULL` if no encounter found

## Validation Requirements

Before finalizing migration:

- [ ] All `QuestionnaireResponse` records have valid `patient_id`
- [ ] All `encounter_id` values (when not NULL) reference valid encounters
- [ ] All `encounter_id` values match the correct patient (verify patient_id matches)
- [ ] All `meta.migration_meta.source_table` values are correct
- [ ] All `meta.migration_meta.source_fields` include required fields
- [ ] All constraints pass validation in target test database
- [ ] Row counts match between source and target (accounting for filtering)

