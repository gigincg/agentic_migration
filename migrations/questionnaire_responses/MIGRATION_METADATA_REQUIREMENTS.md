# Migration Metadata Requirements

## Overview

Every target model in the CARE EMR system inherits from `EMRBaseModel`, which includes a `meta` JSON field. This field must be used to store migration metadata for traceability and audit purposes.

## Meta Field Structure

The `meta` field is a JSONField with default `{}`. For migrated records, we store migration metadata in a `migration_meta` key within the `meta` object.

## Required Migration Metadata

For all migrated `QuestionnaireResponse` records, the `meta` field must include:

```json
{
  "migration_meta": {
    "source_table": "<schema>.<table_name>",
    "source_fields": {
      "<field_name>": "<source_column_name>",
      ...
    }
  }
}
```

### Example

For a `QuestionnaireResponse` migrated from `SSMMEMR.PRESENT_COMPLAINT`:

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

## Implementation in SQL

When generating SQL INSERT statements for `emr_questionnaireresponse`, include the `meta` field:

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
    '<uuid>',
    <questionnaire_id>,
    '<subject_uuid>',
    '<responses_json>'::jsonb,
    '{}'::jsonb,
    <patient_id>,
    <encounter_id>,
    '{}'::jsonb,
    '{
        "migration_meta": {
            "source_table": "SSMMEMR.PRESENT_COMPLAINT",
            "source_fields": {
                "OP_NO": "OP_NO",
                "A_DATE": "A_DATE",
                "COMPLAINT": "COMPLAINT",
                "ROWID": "ROWID"
            }
        }
    }'::jsonb,
    NOW(),
    NOW(),
    FALSE
);
```

## Source Fields Mapping

The `source_fields` object should include:
- **Patient identifier**: `OP_NO` (always present)
- **Encounter identifier**: `OP_REGNO`, `INREGNO`, `VISITID`, or date column used for matching
- **Date column**: The date column used for encounter matching (if applicable)
- **All clinical data columns**: All columns from the source table that are included in the questionnaire response
- **Primary key**: The source table's primary key (e.g., `ROWID`)

## Benefits

1. **Traceability**: Can trace any migrated record back to its source table and row
2. **Audit**: Complete audit trail of what data was migrated from where
3. **Debugging**: Easy to identify source data when investigating issues
4. **Data Quality**: Can verify migration completeness and accuracy
5. **Re-migration**: Can identify which records need to be re-migrated if source data changes

## Consistency Across Migrations

This pattern should be applied consistently across all migrations:
- **Patients**: Store `source_table` and `source_fields` in `meta.migration_meta`
- **Encounters**: Store `source_table` and `source_fields` in `meta.migration_meta`
- **Questionnaire Responses**: Store `source_table` and `source_fields` in `meta.migration_meta`
- **All other migrated entities**: Follow the same pattern

## Example for Each Clinical Data Table

### EMR_VITAL_SIGNS
```json
{
  "migration_meta": {
    "source_table": "SSMMEMR.EMR_VITAL_SIGNS",
    "source_fields": {
      "OP_NO": "OP_NO",
      "OP_REGNO": "OP_REGNO",
      "VITAL_SIGNS": "VITAL_SIGNS",
      "ROWID": "ROWID"
    }
  }
}
```

### PRESENT_COMPLAINT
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

### EMR_MEDICIN2
```json
{
  "migration_meta": {
    "source_table": "SSMMHOS.EMR_MEDICIN2",
    "source_fields": {
      "OP_NO": "OP_NO",
      "EMDATE": "EMDATE",
      "MEDICINE": "MEDICINE",
      "DOSAGE": "DOSAGE",
      "ROWID": "ROWID"
    }
  }
}
```

## Validation

The migration process should validate that:
1. `meta` field is present and is a valid JSON object
2. `meta.migration_meta` exists
3. `meta.migration_meta.source_table` is not empty
4. `meta.migration_meta.source_fields` is not empty
5. All required source fields are included in `source_fields`

