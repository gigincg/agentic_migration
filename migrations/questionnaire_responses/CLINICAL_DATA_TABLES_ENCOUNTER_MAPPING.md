# Clinical Data Tables - Complete Inventory with Encounter Mapping

## Summary

**Total Clinical Data Tables with Data: 30 tables**
- **SSMMEMR Schema**: 18 tables (~2.0M rows)
- **SSMMHOS Schema**: 12 tables (~2.3M rows)

## Key Understanding: Encounter ID

**OP_REGNO is ALWAYS the Encounter ID**
- `OP_REGNO` from `SSMMHOS.OP_REG_MST` is the encounter ID for all encounters (both OP and IP)
- If an encounter is inpatient, there will be a corresponding `IPREG` row with `IPREG.OPREGNO = OP_REGNO`
- The encounter ID in `emr_encounter` is always `OP_REGNO`, regardless of whether it's OP or IP

## SSMMEMR Schema Clinical Data Tables

### 1. EMR_VITAL_SIGNS
- **Row Count**: 101,071
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **OP_REGNO** (direct link)
- **Date Column**: VITAL_SIGNS (fallback if OP_REGNO is NULL)
- **Mapping Strategy**: 
  1. Direct: OP_REGNO → OP_REG_MST.OP_REGNO (OP visit/encounter)
  2. Fallback: Date-based matching using VITAL_SIGNS date

### 2. PRESENT_COMPLAINT
- **Row Count**: 234,386
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **A_DATE** (date-based matching)
- **Date Column**: A_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE (patient and date must both match)

### 3. EMR_DIAGNOSIS
- **Row Count**: 90,340
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **A_DATE** (date-based matching)
- **Date Column**: A_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE (patient and date must both match)

### 4. EMR_CKEDITOR
- **Row Count**: 81,048
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **E_DATE** (date-based matching)
- **Date Column**: E_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.E_DATE (patient and date must both match)

### 5. EMR_MEDICIN1
- **Row Count**: 229,855
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EDATE** (date-based matching)
- **Date Column**: EDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE (patient and date must both match)

### 6. EMR_MEDICIN2
- **Row Count**: 894,191
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EMDATE** (date-based matching)
- **Date Column**: EMDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMDATE (patient and date must both match)

### 7. EMR_DET
- **Row Count**: 244,694
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EDATE** (date-based matching)
- **Date Column**: EDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE (patient and date must both match)

### 8. EMR_SERVICE
- **Row Count**: 13,065
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EMR_DATE** (date-based matching)
- **Date Column**: EMR_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMR_DATE (patient and date must both match)

### 9. EMR_SERVICE1
- **Row Count**: 9,137
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EDATE** (date-based matching)
- **Date Column**: EDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE (patient and date must both match)

### 10. EMR_REFERENCE
- **Row Count**: 461
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **REFFERENCE_DATE** (date-based matching)
- **Date Column**: REFFERENCE_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.REFFERENCE_DATE (patient and date must both match)

### 11. FOLLOWUP_ADVICE
- **Row Count**: 126,441
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **A_DATE** (date-based matching)
- **Date Column**: A_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE (patient and date must both match)

### 12. GENRAL_SYS_EXM
- **Row Count**: 70,257
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **A_DATE** (date-based matching)
- **Date Column**: A_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE (patient and date must both match)

### 13. PATIENT_ALLERGY
- **Row Count**: 9,582
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EMDATE** (date-based matching)
- **Date Column**: EMDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMDATE (patient and date must both match)

### 14. OUTSIDE_INVESTIGATION
- **Row Count**: 77,054
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **A_DATE** (date-based matching)
- **Date Column**: A_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE (patient and date must both match)

### 15. PASTFAMILYHISTORY
- **Row Count**: 47,700
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **E_DATE** (date-based matching)
- **Date Column**: E_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.E_DATE (patient and date must both match)

### 16. PROCEDURE_POSTOP
- **Row Count**: 39,930
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **A_DATE** (date-based matching)
- **Date Column**: A_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE (patient and date must both match)

### 17. PATIENT_DATA_TRANS
- **Row Count**: 36,138
- **Patient Link**: OP_NO (via PATIENT_DATA_MASTER_ID - needs join)
- **Encounter Mapping Attribute**: **APPOINTMENT_SEQ** (needs analysis - may link to appointment/visit)
- **Date Column**: None (has APPOINTMENT_SEQ)
- **Mapping Strategy**: TBD - needs analysis of PATIENT_DATA_MASTER table and APPOINTMENT_SEQ relationship

### 18. DISCHARGE3_MED
- **Row Count**: 7
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **DISCHARGE1NO, DISCHARGE3NO** (needs analysis - may link to discharge/encounter)
- **Date Column**: None
- **Mapping Strategy**: TBD - needs analysis of DISCHARGE tables to map DISCHARGE1NO/DISCHARGE3NO to encounter

## SSMMHOS Schema Clinical Data Tables

### 1. EMR_VITAL_SIGNS
- **Row Count**: 1,884
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **OP_REGNO** (direct link)
- **Date Column**: VITAL_SIGNS (fallback if OP_REGNO is NULL)
- **Mapping Strategy**: 
  1. Direct: OP_REGNO → OP_REG_MST.OP_REGNO (OP visit/encounter)
  2. Fallback: Date-based matching using VITAL_SIGNS date

### 2. EMR_CKEDITOR
- **Row Count**: 5,700
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **E_DATE** (date-based matching)
- **Date Column**: E_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.E_DATE (patient and date must both match)

### 3. EMR_MEDICIN1
- **Row Count**: 329,088
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EDATE** (date-based matching)
- **Date Column**: EDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE (patient and date must both match)

### 4. EMR_MEDICIN2
- **Row Count**: 1,932,589
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EMDATE** (date-based matching)
- **Date Column**: EMDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMDATE (patient and date must both match)

### 5. EMR_DET
- **Row Count**: 10,365
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EDATE** (date-based matching)
- **Date Column**: EDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE (patient and date must both match)

### 6. EMR_SERVICE
- **Row Count**: 7,363
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EMR_DATE** (date-based matching)
- **Date Column**: EMR_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMR_DATE (patient and date must both match)

### 7. EMR_SERVICE1
- **Row Count**: 4,723
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EDATE** (date-based matching)
- **Date Column**: EDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE (patient and date must both match)

### 8. PATIENT_ALLERGY
- **Row Count**: 7
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **EMDATE** (date-based matching)
- **Date Column**: EMDATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMDATE (patient and date must both match)

### 9. PATIENT_REMARKS
- **Row Count**: 522
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **CREATE_DATE** (date-based matching - patient-level fallback)
- **Date Column**: CREATE_DATE
- **Mapping Strategy**: 
  1. Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.CREATE_DATE (patient and date must both match)
  2. If no match, patient-level data (encounter_id = NULL)

### 10. MEDICAL_RECORDS
- **Row Count**: 4,419
- **Patient Link**: OP_NO, IP_NO
- **Encounter Mapping Attribute**: **OP_REG_DATE** (date-based matching for OP), **CHART_DATE** (for IP)
- **Date Columns**: OP_REG_DATE, CHART_DATE, SCAN_DATE
- **Mapping Strategy**: 
  1. If OP_NO exists: Date-based matching using OP_REG_DATE - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.OP_REG_DATE (patient and date must both match)
  2. If IP_NO exists: Date-based matching using CHART_DATE - find IP visit where **BOTH** IPREG.OPREGNO → OP_REG_MST.OP_REGNO → OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** IPREG.IPREGDATE = clinical_data.CHART_DATE (patient and date must both match)

### 11. EMR_REFERENCE
- **Row Count**: 3
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **REFFERENCE_DATE** (date-based matching)
- **Date Column**: REFFERENCE_DATE
- **Mapping Strategy**: Date-based matching - find OP visit where **BOTH** OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.REFFERENCE_DATE (patient and date must both match)

### 12. DISCHARGE3_MED
- **Row Count**: 1
- **Patient Link**: OP_NO
- **Encounter Mapping Attribute**: **DISCHARGE1NO, DISCHARGE3NO** (needs analysis - may link to discharge/encounter)
- **Date Column**: None
- **Mapping Strategy**: TBD - needs analysis of DISCHARGE tables to map DISCHARGE1NO/DISCHARGE3NO to encounter

## Encounter Mapping Summary

### Direct OP_REGNO Link (2 tables)
- SSMMEMR.EMR_VITAL_SIGNS
- SSMMHOS.EMR_VITAL_SIGNS

### Date-Based Matching (26 tables)

#### Using A_DATE (7 tables)
- SSMMEMR.PRESENT_COMPLAINT
- SSMMEMR.EMR_DIAGNOSIS
- SSMMEMR.FOLLOWUP_ADVICE
- SSMMEMR.GENRAL_SYS_EXM
- SSMMEMR.OUTSIDE_INVESTIGATION
- SSMMEMR.PROCEDURE_POSTOP

#### Using E_DATE (2 tables)
- SSMMEMR.EMR_CKEDITOR
- SSMMEMR.PASTFAMILYHISTORY
- SSMMHOS.EMR_CKEDITOR

#### Using EDATE (5 tables)
- SSMMEMR.EMR_MEDICIN1
- SSMMEMR.EMR_DET
- SSMMEMR.EMR_SERVICE1
- SSMMHOS.EMR_MEDICIN1
- SSMMHOS.EMR_DET
- SSMMHOS.EMR_SERVICE1

#### Using EMDATE (3 tables)
- SSMMEMR.EMR_MEDICIN2
- SSMMEMR.PATIENT_ALLERGY
- SSMMHOS.EMR_MEDICIN2
- SSMMHOS.PATIENT_ALLERGY

#### Using EMR_DATE (2 tables)
- SSMMEMR.EMR_SERVICE
- SSMMHOS.EMR_SERVICE

#### Using REFFERENCE_DATE (2 tables)
- SSMMEMR.EMR_REFERENCE
- SSMMHOS.EMR_REFERENCE

#### Using CREATE_DATE (1 table)
- SSMMHOS.PATIENT_REMARKS

#### Using OP_REG_DATE / CHART_DATE (1 table)
- SSMMHOS.MEDICAL_RECORDS

### Needs Further Analysis (2 tables)
- SSMMEMR.PATIENT_DATA_TRANS (APPOINTMENT_SEQ)
- SSMMEMR.DISCHARGE3_MED (DISCHARGE1NO, DISCHARGE3NO)
- SSMMHOS.DISCHARGE3_MED (DISCHARGE1NO, DISCHARGE3NO)

## Date-Based Matching SQL Pattern

For all date-based matching tables:

**CRITICAL**: Date-based matching requires **BOTH patient (OP_NO) AND date** to match.

```sql
-- Step 1: Find OP visit matching BOTH patient (OP_NO) AND date
-- This ensures we link to the correct patient's encounter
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

-- Step 2: If no OP visit found, try IP visit matching BOTH patient (OP_NO) AND date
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
  AND e.encounter_class = 'inpatient'
ORDER BY e.created_date ASC
LIMIT 1;
```

**IMPORTANT**: Never match by date alone. Always require patient (OP_NO) match to prevent linking clinical data to wrong patient's encounter.

## Direct OP_REGNO Link SQL Pattern

```sql
-- Direct link to OP visit
SELECT id 
FROM emr_encounter 
WHERE id = <OP_REGNO>
  AND encounter_class IN ('outpatient', 'emergency');
```

