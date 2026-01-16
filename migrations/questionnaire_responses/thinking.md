# Thinking: Questionnaire Responses Migration

## Overview

This migration transforms clinical data from source Oracle database tables into CARE's Questionnaire and QuestionnaireResponse model. Each clinical data table becomes a Questionnaire (defining structure), and each row becomes a QuestionnaireResponse (storing data).

## Table Selection Rationale

### Clinical Data Tables Identified

We identified **30 clinical data tables** across two schemas:
- **SSMMEMR Schema**: 18 tables (~2.0M rows)
- **SSMMHOS Schema**: 12 tables (~2.3M rows)

### Selection Criteria

A table was considered "clinical data" if it contains:
1. **Patient information collected by healthcare providers** (nurses, doctors)
2. **Observations, examinations, procedures, or assessments**
3. **Data linked to patients via OP_NO**
4. **Data that may be linked to encounters/visits**

### Tables Included

All tables with data that meet the criteria above were included. This includes:
- Vital signs measurements
- Presenting complaints
- Diagnoses
- Medications
- Clinical notes
- Examinations
- Procedures
- Allergies
- Family history
- Follow-up advice
- Outside investigations
- Medical records

### Tables Excluded

Tables excluded from migration:
- **Empty tables** (0 rows) - SQL_VISITRECORD1_* tables
- **System/reference tables** - Not clinical data
- **Billing/financial tables** - Separate migration domain
- **Administrative tables** - Not clinical observations

## Encounter Linking Strategy

### Key Understanding: OP_REGNO is Always the Encounter ID

**Critical insight**: `OP_REGNO` from `SSMMHOS.OP_REG_MST` is the encounter ID for **all encounters** (both OP and IP).

- If an encounter is inpatient, there will be a corresponding `IPREG` row with `IPREG.OPREGNO = OP_REGNO`
- The encounter ID in `emr_encounter` is always `OP_REGNO`, regardless of whether it's OP or IP
- This simplifies encounter linking significantly

### Linking Priority

We use a three-tier priority system:

#### Priority 1: Direct OP_REGNO Link

**When**: Clinical data table has `OP_REGNO` column

**How**: Use `OP_REGNO` directly as `encounter_id`
- `OP_REGNO` is the encounter ID
- No lookup needed - direct mapping

**Tables using this strategy**:
- SSMMEMR.EMR_VITAL_SIGNS
- SSMMHOS.EMR_VITAL_SIGNS

**Fallback**: If `OP_REGNO` is NULL, fall back to date-based matching

#### Priority 2: Date-Based Matching with Patient Verification

**When**: No direct `OP_REGNO` link available

**How**: Match by **BOTH patient (OP_NO) AND date**
- **CRITICAL**: Both conditions must match
- Never match by date alone - this would risk linking to wrong patient's encounter

**SQL Pattern**:
```sql
SELECT e.id 
FROM emr_encounter e
JOIN emr_patient p ON e.patient_id = p.id
WHERE 
  -- PATIENT MATCH: Must match the patient from clinical data
  p.external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{OP_NO}')
  AND 
  -- DATE MATCH: Clinical data date must match encounter date
  DATE(COALESCE(
    (e.period->>'start')::date,
    e.created_date::date
  )) = DATE('<clinical_data_date_column>')
  AND e.encounter_class IN ('outpatient', 'emergency')
ORDER BY e.created_date ASC
LIMIT 1;
```

**Date columns used**:
- A_DATE: PRESENT_COMPLAINT, EMR_DIAGNOSIS, FOLLOWUP_ADVICE, GENRAL_SYS_EXM, OUTSIDE_INVESTIGATION, PROCEDURE_POSTOP
- E_DATE: EMR_CKEDITOR, PASTFAMILYHISTORY
- EDATE: EMR_MEDICIN1, EMR_DET, EMR_SERVICE1
- EMDATE: EMR_MEDICIN2, PATIENT_ALLERGY
- EMR_DATE: EMR_SERVICE
- REFFERENCE_DATE: EMR_REFERENCE
- CREATE_DATE: PATIENT_REMARKS
- OP_REG_DATE/CHART_DATE: MEDICAL_RECORDS

**Why patient verification is critical**:
- Multiple patients can have encounters on the same date
- Matching by date alone could link Patient A's clinical data to Patient B's encounter
- This would violate data integrity and create incorrect medical records

#### Priority 3: Patient-Level Only

**When**: No encounter found via any method

**How**: Set `encounter_id = NULL`
- Link only to patient (via `patient_id`)
- `subject_id` = patient external_id
- Still valid - some clinical data is patient-level, not encounter-specific

## Column Selection and Transformation

### Identifier Columns (Excluded from Responses)

These columns are used for linking but not included in questionnaire responses:
- `OP_NO`: Patient identifier
- `OP_REGNO`: Encounter identifier (when available)
- `ROWID`: Primary key
- `INREGNO`, `ADMIT_NO`, `VISITID`: Alternative encounter identifiers
- `APPOINTMENT_SEQ`: Appointment identifier (needs analysis)

### Clinical Data Columns (Included in Responses)

All other columns are included as questions in the questionnaire:
- Each column becomes a question
- Question ID: `uuid.uuid5(uuid.NAMESPACE_DNS, f"{schema}.{table}.{column.lower()}")`
- Link ID: Column name (lowercase)
- Value: Column value (as string)

### Data Type Handling

- **Strings**: Direct mapping, escaped for SQL
- **Numbers**: Converted to string for JSON storage
- **Dates**: Converted to ISO format strings
- **CLOBs**: Handled as large text strings
- **NULLs**: Excluded from responses (only non-null values included)

## Migration Metadata

### Why Store Migration Metadata?

Every migrated record includes `migration_meta` in the `meta` field:
- **Traceability**: Can trace any record back to source table and row
- **Audit**: Complete audit trail of what data was migrated from where
- **Debugging**: Easy to identify source data when investigating issues
- **Data Quality**: Can verify migration completeness and accuracy
- **Re-migration**: Can identify which records need to be re-migrated if source data changes

### Metadata Structure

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

The `source_fields` object includes:
- Patient identifier (`OP_NO`)
- Encounter identifier (`OP_REGNO` or date column used)
- All clinical data columns included in the questionnaire response
- Primary key (`ROWID`)

## Questionnaire Generation

### Pre-Created Questionnaires

Questionnaires are pre-created in `configurations/questionnaires/output/questionnaires.sql`. Each clinical data table has a corresponding questionnaire with:
- **Slug**: `{schema}-{table-name}` (e.g., `ssmmemr-present-complaint`)
- **Title**: Human-readable title
- **Description**: Description of the clinical data
- **Subject Type**: `encounter` (if linked to encounter) or `patient` (if patient-level only)
- **Questions**: One question per clinical data column

### Question ID Generation

Question IDs are generated deterministically:
- `uuid.uuid5(uuid.NAMESPACE_DNS, f"{schema}.{table}.{column.lower()}")`
- This ensures the same question ID is used in both Questionnaire and QuestionnaireResponse
- Allows proper linking between questions and responses

## Edge Cases and Decisions

### Multiple Encounters on Same Date

**Problem**: A patient may have multiple encounters on the same date.

**Solution**: Prefer earliest `created_date` when multiple matches found.

**Rationale**: The earliest encounter is most likely the one where the clinical data was captured.

### Missing Encounter Links

**Problem**: Some clinical data may not have a matching encounter.

**Solution**: Set `encounter_id = NULL`, link only to patient.

**Rationale**: Some clinical data is patient-level (e.g., family history, allergies) and doesn't need an encounter link.

### Empty Clinical Data Rows

**Problem**: Some rows may have no clinical data (all columns are NULL or identifiers only).

**Solution**: Skip these rows - don't create empty QuestionnaireResponse records.

**Rationale**: Empty responses provide no value and would clutter the database.

### Tables Needing Further Analysis

**Problem**: Some tables have encounter linking attributes that need analysis:
- `PATIENT_DATA_TRANS`: Uses `APPOINTMENT_SEQ`
- `DISCHARGE3_MED`: Uses `DISCHARGE1NO`, `DISCHARGE3NO`

**Solution**: Skip these tables for now, document for future analysis.

**Rationale**: Need to understand the relationship between these identifiers and encounters before linking.

## Validation Strategy

### Pre-Migration Validation

1. **Questionnaire Existence**: Verify questionnaires exist for all clinical data tables
2. **Patient Existence**: Verify all `OP_NO` values have corresponding patients
3. **Encounter Existence**: Verify all `OP_REGNO` values have corresponding encounters (for direct links)

### Post-Migration Validation

1. **Constraint Validation**: Verify all foreign keys, unique constraints, NOT NULL constraints
2. **Referential Integrity**: Verify all `patient_id` and `encounter_id` values reference valid records
3. **Row Counts**: Compare source row counts with target response counts (accounting for filtering)
4. **Migration Metadata**: Verify all records have `migration_meta` with correct `source_table` and `source_fields`

## Performance Considerations

### Batch Processing

- Process tables sequentially (not in parallel) to avoid overwhelming source database
- Generate SQL statements in memory, write to file at end
- Load data into target database in single transaction (if possible)

### Query Optimization

- Use indexed columns for lookups (`external_id`, `slug`)
- Date-based matching uses indexes on `patient_id` and date columns
- Limit date-based queries to specific date ranges when possible

### Memory Management

- Process tables one at a time
- Don't load all data into memory at once
- Stream results when possible

## Future Enhancements

### Potential Improvements

1. **Parallel Processing**: Process multiple tables in parallel (with connection pooling)
2. **Incremental Migration**: Track migrated records to support incremental updates
3. **Data Quality Checks**: Add validation for clinical data values (e.g., vital signs ranges)
4. **Error Recovery**: Implement retry logic for failed queries
5. **Progress Tracking**: Add progress bars for long-running migrations

### Tables Needing Analysis

1. **PATIENT_DATA_TRANS**: Analyze `APPOINTMENT_SEQ` relationship to encounters
2. **DISCHARGE3_MED**: Analyze `DISCHARGE1NO`/`DISCHARGE3NO` relationship to encounters
3. **MEDICAL_RECORDS**: Handle both OP and IP cases with appropriate date columns

## Conclusion

This migration transforms clinical data from a structured relational format into CARE's flexible Questionnaire/QuestionnaireResponse model. The key challenges were:

1. **Encounter Linking**: Determining which encounter a clinical data record belongs to
2. **Data Transformation**: Converting relational columns into questionnaire questions/responses
3. **Data Integrity**: Ensuring patient and encounter links are correct
4. **Traceability**: Maintaining ability to trace migrated records back to source

The solution uses a priority-based encounter linking strategy with patient verification to ensure data integrity, and stores comprehensive migration metadata for traceability and audit purposes.

