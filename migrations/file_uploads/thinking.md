# File Uploads Migration - Thinking and Reasoning

## Table Discovery Process

### Initial Search
- User mentioned a table with 200k+ rows for file uploads
- Searched for tables with file-related columns (FILE, DOCUMENT, UPLOAD, etc.)
- Found several candidate tables:
  - SSMMHOS.MEDICAL_RECORDS (4,419 rows) - too small
  - SSMMHOS.SCAN_PAGES (4,527 rows) - too small
  - SSMMEMR.MEDICAL_RECORDS (237,458 rows) - **MATCHES REQUIREMENT**

### Table Selection
**Selected: SSMMEMR.MEDICAL_RECORDS**
- Row count: 237,458 (exceeds 200k requirement)
- Has FILENAME column (though NULL)
- Has OP_NO for patient/encounter linking
- Has date columns (SCAN_DATE, OP_REG_DATE, CHART_DATE)

### Key Finding
- **FILENAME column is NULL for all records**
- Decision: Use MEDRECSEQ as filename identifier
- This aligns with the URL pattern: `baseurl/yyyymm/filename`

## Encounter Linking Strategy

### Problem
MEDICAL_RECORDS does NOT have OP_REGNO directly. We need OP_REGNO to map to encounters.

### Solution: Join with OP_REG_MST
1. **Join Condition**: 
   - `MEDICAL_RECORDS.OP_NO = OP_REG_MST.OP_NO`
   - Date match: `OP_REG_DATE = RE_REGDATE` (preferred)
   - Fallback: `SCAN_DATE = RE_REGDATE` if OP_REG_DATE is NULL

2. **Why This Works**:
   - OP_REG_MST contains OP_REGNO for each patient visit
   - Same patient (OP_NO) on same date (RE_REGDATE) = same encounter
   - OP_REGNO maps to encounter via `emr_encounter.meta->>'source_op_regno'`

3. **Edge Cases**:
   - Multiple OP_REG_MST records may match (same patient, same date)
   - Solution: Take first match
   - Records without OP_NO are skipped
   - Records without date match may not get OP_REGNO

### Encounter Mapping
1. Query target database for encounters with `source_op_regno` in meta
2. Build mapping: `OP_REGNO -> encounter.external_id`
3. Use encounter `external_id` (UUID) as `associating_id` in FileUpload

## URL Construction Logic

### Pattern
`{BASE_URL}/{YYYYMM}/{MEDRECSEQ}`

### Components
1. **BASE_URL**: From `FILE_UPLOAD_BASE_URL` environment variable
2. **YYYYMM**: Extracted from date field
   - Preferred: SCAN_DATE
   - Fallback: OP_REG_DATE
   - Last resort: CHART_DATE
   - Format: YYYYMM (e.g., 201807)
3. **Filename**: MEDRECSEQ as string

### Example
- MEDRECSEQ: 3636
- SCAN_DATE: 2018-07-05
- BASE_URL: https://files.example.com
- Result: `https://files.example.com/201807/3636`

### Rationale
- Date-based folder structure (YYYYMM) is common for file organization
- MEDRECSEQ is unique and stable identifier
- URL stored in meta field for reference

## Field Mapping Decisions

### name Field
- **Source**: MEDRECSEQ
- **Transformation**: Convert to string
- **Rationale**: FILENAME is NULL, MEDRECSEQ is unique identifier

### internal_name Field
- **Source**: Generated
- **Transformation**: UUID + timestamp
- **Format**: `{uuid}{timestamp}`
- **Rationale**: Internal identifier for file management, avoids PII leakage

### associating_id Field
- **Source**: Encounter external_id (via OP_REGNO lookup)
- **Type**: UUID as string
- **Rationale**: Links file to encounter as specified

### file_type Field
- **Value**: "encounter"
- **Rationale**: Hardcoded as specified in requirements

### file_category Field
- **Source**: MEDREC_CATSEQ
- **Mapping**: 
  - `-2` -> "medical_record"
  - Other -> "unspecified"
- **Rationale**: Category indicates type of medical record

### upload_completed Field
- **Value**: true
- **Rationale**: All migrated files are considered completed

### meta Field
Stores:
- Source identifiers (MEDRECSEQ, OP_NO, OP_REGNO)
- Source table reference
- Migration timestamp
- Constructed URL
- YYYYMM for reference

## Data Quality Considerations

### Records Without Encounter Match
- **Issue**: Some records may not have matching OP_REGNO
- **Impact**: These records are skipped
- **Rationale**: `associating_id` is required (NOT NULL constraint)
- **Action**: Log count of skipped records

### Multiple OP_REGNO Matches
- **Issue**: Same patient, same date may have multiple OP_REGNO
- **Impact**: May link file to wrong encounter
- **Solution**: Take first match (ordered by MEDRECSEQ)
- **Note**: This is acceptable as files are typically associated with first encounter of the day

### Date Matching
- **Preference**: OP_REG_DATE match (more accurate)
- **Fallback**: SCAN_DATE match (if OP_REG_DATE is NULL)
- **Rationale**: SCAN_DATE may be different from registration date

## Validation Strategy

### Schema Validation
1. Ensure `emr_fileupload` table exists (create if needed)
2. Verify all constraints are defined

### Data Validation
1. Load SQL file into target database
2. Validate constraints:
   - Primary key uniqueness
   - Foreign key integrity (user references)
   - NOT NULL constraints
   - Unique external_id
3. Validate encounter references:
   - All `associating_id` values must exist in `emr_encounter.external_id`
   - Query for orphaned references

### Success Criteria
- All constraints pass
- No orphaned encounter references
- All required fields populated
- No duplicate external_id values

## Implementation Notes

### Performance Considerations
- Large dataset (237k+ records)
- Join with OP_REG_MST may be expensive
- Consider batching if needed
- Index on OP_NO and dates in source database would help

### Error Handling
- Skip records without MEDRECSEQ
- Skip records without valid encounter match
- Log counts of skipped records
- Continue processing on individual record errors

### Future Enhancements
- Map MEDREC_CATSEQ to more specific file categories
- Handle IP encounters (IP_NO field)
- Map SCAN_USER to created_by_id if user mapping available
- Support multiple files per MEDRECSEQ (if PAGE_NO indicates multiple files)



