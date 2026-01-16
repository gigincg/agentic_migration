# Questionnaire Responses Migration - Improvements

## Date: 2026-01-15

## Changes Made

### 1. Fixed ID Mapping Strategy
- **patient_id**: Changed from direct OP_NO to `OP_NO * 100` (to handle decimal OP_NO values)
- **encounter_id**: Remains as direct OP_REGNO mapping
- **subject_id**: Now ALWAYS uses patient's external_id (not encounter's external_id)
  - This is the correct behavior for questionnaire responses
  - Subject is the patient, not the encounter

### 2. Fixed Timestamp Handling
- **Before**: Used `NOW()` for all created_date and modified_date
- **After**: Extract timestamps from source data
  - Checks multiple possible field names (CREATE_DATE, CREATED_DATE, etc.)
  - Falls back to NOW() only if no source timestamp exists
  - Logs timestamp mapping in migration_meta

#### Timestamp Field Priority (Creation):
1. CREATE_DATE, CREATED_DATE, CREATEDATE, CREATION_DATE
2. INSERT_DATE, INSERTED_DATE, INSERTDATE
3. DATE_CREATED, DATE_INSERTED
4. REG_DATE, REGISTRATION_DATE, REGDATE

#### Timestamp Field Priority (Modification):
1. UPDATE_DATE, UPDATED_DATE, UPDATEDATE, MODIFICATION_DATE
2. MODIFY_DATE, MODIFIED_DATE, MODIFYDATE
3. DATE_UPDATED, DATE_MODIFIED
4. LAST_UPDATED, LAST_MODIFIED, LASTUPDATED, LASTMODIFIED
5. Falls back to creation timestamp if not found

### 3. Fixed Audit Fields
- **Before**: `created_by_id` and `updated_by_id` were NULL
- **After**: Use `MIGRATION_USER_ID` from environment variable
  - Defaults to 1 if not set in .env
  - Represents the system user performing the migration

### 4. Enhanced migration_meta
- Added `source_primary_key` field (ROWID from source)
- Added `timestamp_mapping` field when custom timestamps are used
- Example:
  ```json
  {
    "migration_meta": {
      "source_table": "SSMMEMR.EMR_VITAL_SIGNS",
      "source_primary_key": "12345",
      "source_fields": { ... },
      "timestamp_mapping": {
        "created_date": "CREATE_DATE",
        "modified_date": "UPDATE_DATE"
      }
    }
  }
  ```

### 5. Improved Logging
- Added unbuffered output (line buffering)
- Added clear table headers before each table starts
- Added progress logging every 5000 rows or 30 seconds
- Shows timestamp for each log message
- Prominently displays which table is being migrated

### 6. Processing Model Changes
- Removed multi-threading (was causing tracking issues)
- Sequential processing for easier debugging
- Separate output file per source table
  - Format: `{schema}_{table_name}.sql`
  - Example: `ssmmemr_emr_vital_signs.sql`

## Updated Cursor Rules

Added new section to `.cursorrules`:

### Timestamp and Audit Fields Strategy
- Timestamps MUST be taken from source data (not NOW())
- created_by_id and updated_by_id MUST use MIGRATION_USER_ID from .env
- These rules apply to ALL migrations

## Environment Variable Required

Add to `.env`:
```
MIGRATION_USER_ID=1
```

This represents the system user ID performing the migration. Defaults to 1 if not set.

## SQL Output Changes

### Before:
```sql
INSERT INTO emr_questionnaireresponse (...) 
VALUES (
    ...,
    NOW(),  -- created_date
    NOW(),  -- modified_date
    NULL,   -- created_by_id
    NULL    -- updated_by_id
);
```

### After:
```sql
INSERT INTO emr_questionnaireresponse (...) 
VALUES (
    ...,
    '2023-05-15 10:30:00',  -- created_date from source
    '2023-06-20 14:45:00',  -- modified_date from source
    1,                       -- created_by_id from MIGRATION_USER_ID
    1                        -- updated_by_id from MIGRATION_USER_ID
);
```

## Impact

These changes ensure:
1. ✅ Preserves original timestamps from source system
2. ✅ Proper audit trail with migration user ID
3. ✅ Correct patient ID handling (OP_NO * 100)
4. ✅ Correct subject_id (always patient, not encounter)
5. ✅ Better traceability with enhanced migration_meta
6. ✅ Easier debugging with improved logging
7. ✅ Separate output files for easier inspection

## Applies To

These patterns should be applied to ALL future migrations:
- Patient registration
- Encounters
- Inventory
- File uploads
- Any other migration that creates records with audit fields

