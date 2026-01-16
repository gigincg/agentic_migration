# Encounter Linking Strategy for Questionnaire Responses

## Key Understanding

**Encounters = Visits**

- **OP_REGNO is ALWAYS the Encounter ID**: `OP_REGNO` from `SSMMHOS.OP_REG_MST` is the encounter ID for all encounters (both OP and IP)
  - Primary Key: `OP_REGNO` (this IS the visit/encounter ID)
  - This is NOT just patient registration - it IS the visit/encounter table
  - Total: 771,768 unique OP visits
  
- **IP Encounters/Visits**: `SSMMHOS.IPREG` table
  - **CRITICAL**: An `IPREG` row exists for an `OP_REGNO` when that `OP_REGNO` is an inpatient encounter
  - `IPREG.OPREGNO` references `OP_REG_MST.OP_REGNO` (same encounter ID)
  - `IPREG.INREGNO` is a secondary identifier, but the encounter ID is still `OP_REGNO`
  - Total: 11,411 unique IP visits (all linked to OP_REGNO)
  
**Summary**: 
- All encounters use `OP_REGNO` as the encounter ID
- If an encounter is inpatient, there will be a corresponding `IPREG` row with `IPREG.OPREGNO = OP_REGNO`
- The encounter ID in `emr_encounter` is always `OP_REGNO`, regardless of whether it's OP or IP

## Encounter Linking Priority

### Priority 1: Direct Identifier Mapping

#### 1a. OP_REGNO → Encounter (OP or IP)
```sql
-- Clinical data has OP_REGNO
-- Direct link to encounter (OP_REGNO is always the encounter ID)
SELECT id FROM emr_encounter 
WHERE id = <OP_REGNO>
```

**Note**: `OP_REGNO` is the encounter ID for both OP and IP encounters. If the encounter is inpatient, there will be a corresponding `IPREG` row, but the encounter ID is still `OP_REGNO`.

**Tables with OP_REGNO:**
- SSMMEMR.EMR_VITAL_SIGNS
- SSMMHOS.EMR_VITAL_SIGNS

#### 1b. INREGNO or ADMIT_NO → Encounter (via OP_REGNO)
```sql
-- Clinical data has INREGNO or ADMIT_NO
-- First map to OP_REGNO via IPREG table, then link to encounter
-- Step 1: Find OP_REGNO from IPREG
SELECT OPREGNO FROM SSMMHOS.IPREG WHERE INREGNO = <INREGNO>
-- Step 2: Link to encounter (OP_REGNO is the encounter ID)
SELECT id FROM emr_encounter WHERE id = <OP_REGNO>
```

**Note**: Even for IP encounters, the encounter ID is `OP_REGNO`. `INREGNO` is a secondary identifier that must be mapped to `OP_REGNO` first.

**Tables with INREGNO/ADMIT_NO:** TBD (need to check if any clinical data tables have these)

#### 1c. VISITID → Visit/Encounter
```sql
-- Clinical data has VISITID
-- Need to map VISITID to OP_REGNO or INREGNO
-- SQL_VISITRECORD1_* tables have VISITID but are empty (0 rows)
-- If VISITID exists, create mapping: VISITID → OP_REGNO or INREGNO
```

**Tables with VISITID:** SQL_VISITRECORD1_* tables (currently empty)

### Priority 2: Date-Based Matching

When no direct identifier exists, match by patient and date:

```sql
-- Step 1: Extract date from clinical data
-- Date columns vary: A_DATE, E_DATE, EDATE, EMDATE, EMR_DATE, VITAL_SIGNS, REFFERENCE_DATE

-- Step 2: Find OP visit matching BOTH patient (OP_NO) AND date
-- CRITICAL: Both conditions must match to ensure correct patient's encounter
SELECT e.id 
FROM emr_encounter e
JOIN emr_patient p ON e.patient_id = p.id
WHERE 
  -- PATIENT MATCH: Must match the patient from clinical data (OP_NO)
  p.external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{OP_NO}')
  AND 
  -- DATE MATCH: Clinical data date must match encounter date
  DATE(COALESCE(
    (e.period->>'start')::date,
    e.created_date::date
  )) = DATE(clinical_data_date)
  AND e.encounter_class IN ('outpatient', 'emergency')
ORDER BY e.created_date ASC
LIMIT 1;

-- Step 3: If no OP visit found, try IP visit matching BOTH patient (OP_NO) AND date
SELECT e.id 
FROM emr_encounter e
JOIN emr_patient p ON e.patient_id = p.id
WHERE 
  -- PATIENT MATCH: Must match the patient from clinical data (OP_NO)
  p.external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{OP_NO}')
  AND 
  -- DATE MATCH: Clinical data date must match encounter date
  DATE(COALESCE(
    (e.period->>'start')::date,
    e.created_date::date
  )) = DATE(clinical_data_date)
  AND e.encounter_class = 'inpatient'
ORDER BY e.created_date ASC
LIMIT 1;
```

**Date Column Mapping:**
- **A_DATE**: PRESENT_COMPLAINT, EMR_DIAGNOSIS, FOLLOWUP_ADVICE, GENRAL_SYS_EXM, OUTSIDE_INVESTIGATION, PROCEDURE_POSTOP
- **E_DATE**: EMR_CKEDITOR, PASTFAMILYHISTORY
- **EDATE**: EMR_MEDICIN1, EMR_DET, EMR_SERVICE1
- **EMDATE**: EMR_MEDICIN2, PATIENT_ALLERGY
- **EMR_DATE**: EMR_SERVICE
- **VITAL_SIGNS**: EMR_VITAL_SIGNS (also has OP_REGNO - direct link preferred)
- **REFFERENCE_DATE**: EMR_REFERENCE

### Priority 3: Patient-Level Only

If no encounter found via any method:
- Leave `encounter_id` as NULL
- Subject type = "patient"
- Link only to patient (OP_NO)

## Implementation Logic

```python
def get_encounter_id(clinical_data_row, table_config):
    """
    Determine encounter_id for clinical data row.
    
    Priority:
    1. Direct OP_REGNO → OP visit
    2. Direct INREGNO/ADMIT_NO → IP visit
    3. VISITID → map to OP_REGNO or INREGNO
    4. Date-based matching with BOTH patient (OP_NO) AND date match (OP first, then IP)
    5. NULL (patient-level data)
    """
    op_no = clinical_data_row.get('OP_NO')
    
    if not op_no:
        # Cannot link without patient identifier
        return None
    
    # Priority 1a: Direct OP_REGNO
    if 'OP_REGNO' in clinical_data_row and clinical_data_row['OP_REGNO']:
        op_regno = clinical_data_row['OP_REGNO']
        # Lookup encounter: id = OP_REGNO, encounter_class = 'outpatient' or 'emergency'
        # Still verify patient match for safety
        encounter = lookup_op_encounter(op_regno)
        if encounter and verify_patient_match(encounter, op_no):
            return encounter['id']
    
    # Priority 1b: Direct INREGNO or ADMIT_NO
    if 'INREGNO' in clinical_data_row and clinical_data_row['INREGNO']:
        inregno = clinical_data_row['INREGNO']
        encounter = lookup_ip_encounter(inregno)
        if encounter and verify_patient_match(encounter, op_no):
            return encounter['id']
    
    if 'ADMIT_NO' in clinical_data_row and clinical_data_row['ADMIT_NO']:
        admit_no = clinical_data_row['ADMIT_NO']
        # Map ADMIT_NO to INREGNO if needed
        inregno = map_admit_no_to_inregno(admit_no)
        encounter = lookup_ip_encounter(inregno)
        if encounter and verify_patient_match(encounter, op_no):
            return encounter['id']
    
    # Priority 1c: VISITID
    if 'VISITID' in clinical_data_row and clinical_data_row['VISITID']:
        visitid = clinical_data_row['VISITID']
        # Map VISITID to OP_REGNO or INREGNO
        op_regno = map_visitid_to_opregno(visitid)
        if op_regno:
            encounter = lookup_op_encounter(op_regno)
            if encounter and verify_patient_match(encounter, op_no):
                return encounter['id']
        inregno = map_visitid_to_inregno(visitid)
        if inregno:
            encounter = lookup_ip_encounter(inregno)
            if encounter and verify_patient_match(encounter, op_no):
                return encounter['id']
    
    # Priority 2: Date-based matching with BOTH patient AND date
    date_column = table_config.get('date_column')  # A_DATE, E_DATE, etc.
    if date_column and date_column in clinical_data_row:
        clinical_date = clinical_data_row[date_column]
        
        if not clinical_date:
            return None
        
        # Try OP visit first - MUST match BOTH patient (OP_NO) AND date
        op_encounter = find_encounter_by_patient_and_date(
            op_no, 
            clinical_date, 
            encounter_class='outpatient'
        )
        if op_encounter:
            return op_encounter['id']
        
        # Try IP visit - MUST match BOTH patient (OP_NO) AND date
        ip_encounter = find_encounter_by_patient_and_date(
            op_no, 
            clinical_date, 
            encounter_class='inpatient'
        )
        if ip_encounter:
            return ip_encounter['id']
    
    # Priority 3: No encounter found
    return None

def find_encounter_by_patient_and_date(op_no, clinical_date, encounter_class):
    """
    Find encounter matching BOTH patient (OP_NO) AND date.
    
    This ensures we never link clinical data to wrong patient's encounter.
    """
    # Lookup patient_id from OP_NO
    patient_id = get_patient_id_from_op_no(op_no)
    if not patient_id:
        return None
    
    # Find encounter for this specific patient on this specific date
    query = """
        SELECT e.id 
        FROM emr_encounter e
        WHERE e.patient_id = %s
          AND DATE(COALESCE(
            (e.period->>'start')::date,
            e.created_date::date
          )) = DATE(%s)
          AND e.encounter_class = %s
        ORDER BY e.created_date ASC
        LIMIT 1
    """
    # Execute query with patient_id, clinical_date, encounter_class
    # Returns encounter if found, None otherwise
    return execute_query(query, (patient_id, clinical_date, encounter_class))

def verify_patient_match(encounter, op_no):
    """
    Verify that encounter belongs to the patient identified by OP_NO.
    Additional safety check for direct identifier links.
    """
    patient_id = get_patient_id_from_op_no(op_no)
    return encounter.get('patient_id') == patient_id
```

## SQL Lookup Queries

### Lookup Encounter by OP_REGNO
```sql
-- OP_REGNO is always the encounter ID (works for both OP and IP)
SELECT id 
FROM emr_encounter 
WHERE id = <OP_REGNO>
```

### Lookup IP Encounter by INREGNO (via OP_REGNO)
```sql
-- Step 1: Map INREGNO to OP_REGNO
SELECT OPREGNO FROM SSMMHOS.IPREG WHERE INREGNO = <INREGNO>
-- Step 2: Lookup encounter using OP_REGNO (which is the encounter ID)
SELECT id FROM emr_encounter WHERE id = <OP_REGNO>
```

### Date-Based Lookup
```sql
-- OP Visit
SELECT e.id 
FROM emr_encounter e
JOIN emr_patient p ON e.patient_id = p.id
WHERE p.external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{OP_NO}')
  AND DATE(COALESCE(
    (e.period->>'start')::date,
    e.created_date::date
  )) = DATE('<clinical_date>')
  AND e.encounter_class IN ('outpatient', 'emergency')
ORDER BY e.created_date ASC
LIMIT 1;

-- IP Visit (if OP not found)
SELECT e.id 
FROM emr_encounter e
JOIN emr_patient p ON e.patient_id = p.id
WHERE p.external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{OP_NO}')
  AND DATE(COALESCE(
    (e.period->>'start')::date,
    e.created_date::date
  )) = DATE('<clinical_date>')
  AND e.encounter_class = 'inpatient'
ORDER BY e.created_date ASC
LIMIT 1;
```

## Notes

1. **OP_REGNO is ALWAYS the Encounter ID**: `OP_REGNO` from `OP_REG_MST` is the encounter ID for all encounters (both OP and IP)
2. **IPREG exists for Inpatient Encounters**: An `IPREG` row exists for an `OP_REGNO` when that `OP_REGNO` is an inpatient encounter. The encounter ID is still `OP_REGNO`.
3. **IPREG.OPREGNO links to OP_REG_MST.OP_REGNO**: All IP encounters reference the same `OP_REGNO` as their encounter ID
4. **Date matching is fallback**: Only use when no direct identifier exists
5. **CRITICAL - Patient Match Required**: Date-based matching **MUST** include patient (OP_NO) match. Never match by date alone - always require both patient AND date to match to prevent linking clinical data to wrong patient's encounter
6. **Prefer OP over IP**: When date matching, try OP visits first
7. **Multiple matches**: If multiple encounters for same patient on same date, prefer earliest created_date

