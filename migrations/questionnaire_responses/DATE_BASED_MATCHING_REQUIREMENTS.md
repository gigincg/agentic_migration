# Date-Based Encounter Matching - Patient Verification Requirement

## Critical Requirement

**ALL date-based encounter matching MUST verify BOTH conditions:**
1. **Patient Match**: clinical_data.OP_NO = encounter.patient.OP_NO
2. **Date Match**: clinical_data.date_column = encounter.date

**Never match by date alone** - this would risk linking clinical data to the wrong patient's encounter.

## SQL Pattern (Correct Implementation)

```sql
-- CORRECT: Date-based matching with BOTH patient AND date verification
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
  )) = DATE('<clinical_data_date_column>')
  AND e.encounter_class IN ('outpatient', 'emergency')
ORDER BY e.created_date ASC
LIMIT 1;
```

## Why Both Conditions Are Required

### Scenario: Multiple patients with encounters on the same date

**Example:**
- Patient A (OP_NO: 1001) has encounter on 2024-01-15
- Patient B (OP_NO: 1002) has encounter on 2024-01-15
- Clinical data for Patient A dated 2024-01-15

**If we match by date only:**
- ❌ Could incorrectly link Patient A's clinical data to Patient B's encounter
- ❌ Data integrity violation
- ❌ Wrong patient's medical record

**If we match by BOTH patient AND date:**
- ✅ Correctly links Patient A's clinical data to Patient A's encounter
- ✅ Data integrity maintained
- ✅ Correct patient's medical record

## Implementation Checklist

For every date-based encounter matching:

- [ ] Extract OP_NO from clinical data row
- [ ] Extract date from clinical data row (A_DATE, E_DATE, EDATE, etc.)
- [ ] Verify OP_NO is not NULL
- [ ] Verify date is not NULL
- [ ] Query encounters matching **BOTH**:
  - [ ] Patient: encounter.patient.OP_NO = clinical_data.OP_NO
  - [ ] Date: encounter.date = clinical_data.date
- [ ] If multiple matches for same patient on same date, prefer earliest created_date
- [ ] If no match found, set encounter_id = NULL (patient-level data)

## Tables Using Date-Based Matching

All these tables require BOTH patient (OP_NO) AND date matching:

1. PRESENT_COMPLAINT - A_DATE
2. EMR_DIAGNOSIS - A_DATE
3. EMR_CKEDITOR - E_DATE
4. EMR_MEDICIN1 - EDATE
5. EMR_MEDICIN2 - EMDATE
6. EMR_DET - EDATE
7. EMR_SERVICE - EMR_DATE
8. EMR_SERVICE1 - EDATE
9. EMR_REFERENCE - REFFERENCE_DATE
10. FOLLOWUP_ADVICE - A_DATE
11. GENRAL_SYS_EXM - A_DATE
12. PATIENT_ALLERGY - EMDATE
13. OUTSIDE_INVESTIGATION - A_DATE
14. PASTFAMILYHISTORY - E_DATE
15. PROCEDURE_POSTOP - A_DATE
16. PATIENT_REMARKS - CREATE_DATE
17. MEDICAL_RECORDS - OP_REG_DATE/CHART_DATE

## Error Prevention

**Common Mistakes to Avoid:**

1. ❌ Matching by date only without patient verification
2. ❌ Using date from wrong column
3. ❌ Not handling NULL dates
4. ❌ Not handling NULL OP_NO
5. ❌ Not extracting date part (ignoring time component)

**Correct Approach:**
1. ✅ Always verify patient match first (OP_NO)
2. ✅ Then verify date match
3. ✅ Handle NULL values gracefully
4. ✅ Extract date part only (ignore time)
5. ✅ Log cases where no match is found

