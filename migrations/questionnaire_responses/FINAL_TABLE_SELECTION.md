# Final Clinical Data Tables Selection

## Key Understanding: Encounter ID

**OP_REGNO is ALWAYS the Encounter ID**
- `OP_REGNO` from `SSMMHOS.OP_REG_MST` is the encounter ID for all encounters (both OP and IP)
- If an encounter is inpatient, there will be a corresponding `IPREG` row with `IPREG.OPREGNO = OP_REGNO`
- The encounter ID in `emr_encounter` is always `OP_REGNO`, regardless of whether it's OP or IP

## Summary

**Total Tables Selected**: 20 tables
**Total Rows**: ~4.3M rows
**Total Questionnaires**: 18-20 (2 may be excluded)

## Selected Tables by Schema

### SSMMEMR Schema (17 tables)
1. EMR_VITAL_SIGNS (101,071 rows)
2. PRESENT_COMPLAINT (234,386 rows)
3. EMR_DIAGNOSIS (90,340 rows)
4. EMR_CKEDITOR (81,048 rows)
5. EMR_DET (244,694 rows) - **May exclude** (no clinical columns)
6. EMR_SERVICE (13,065 rows)
7. EMR_SERVICE1 (9,137 rows) - **May exclude** (only system fields)
8. EMR_REFERENCE (461 rows)
9. FOLLOWUP_ADVICE (126,441 rows)
10. GENRAL_SYS_EXM (70,257 rows)
11. PATIENT_ALLERGY (9,582 rows)
12. OUTSIDE_INVESTIGATION (77,054 rows)
13. PASTFAMILYHISTORY (47,700 rows)
14. PROCEDURE_POSTOP (39,930 rows)
15. PATIENT_DATA_TRANS (36,138 rows) - **Needs analysis**
16. DISCHARGE3_MED (7 rows) - **Needs analysis**

### SSMMHOS Schema (3 tables)
1. EMR_MEDICIN1 (329,088 rows)
2. EMR_MEDICIN2 (1,932,589 rows)
3. PATIENT_REMARKS (522 rows)
4. MEDICAL_RECORDS (4,419 rows)

## Dropped Duplicate Tables

### SSMMHOS.EMR_VITAL_SIGNS
- **Dropped**: Yes
- **Reason**: SSMMEMR has 53x more data (101,071 vs 1,884) and 36,405 unique patients vs 818. SSMMEMR is the primary source. 4,736 rows overlap between schemas, but SSMMEMR has comprehensive coverage.

### SSMMHOS.EMR_CKEDITOR
- **Dropped**: Yes
- **Reason**: SSMMEMR has 14x more data (81,048 vs 5,700). SSMMEMR is the primary source for clinical notes.

### SSMMEMR.EMR_MEDICIN1
- **Dropped**: Yes
- **Reason**: SSMMHOS has 43% more data (329,088 vs 229,855). Both have same unique patients (73,976), but SSMMHOS has more recent/active data (latest: 2025-11-24). SSMMHOS is the active system.

### SSMMEMR.EMR_MEDICIN2
- **Dropped**: Yes
- **Reason**: SSMMHOS has 2.2x more data (1,932,589 vs 894,191). Both have same unique patients (53,878). SSMMHOS has data through 2025-11-24 vs SSMMEMR only through 2018-08-30. SSMMHOS is clearly the active/current system.

### SSMMHOS.EMR_DET
- **Dropped**: Yes
- **Reason**: SSMMEMR has 23x more data (244,694 vs 10,365). However, EMR_DET may not have clinical data columns and may be excluded entirely.

### SSMMHOS.EMR_SERVICE
- **Dropped**: Yes
- **Reason**: SSMMEMR has 77% more data (13,065 vs 7,363). SSMMEMR is the primary source.

### SSMMHOS.EMR_SERVICE1
- **Dropped**: Yes
- **Reason**: SSMMEMR has 93% more data (9,137 vs 4,723). SSMMEMR is the primary source.

### SSMMHOS.PATIENT_ALLERGY
- **Dropped**: Yes
- **Reason**: SSMMEMR has 1,368x more data (9,582 vs 7). SSMMEMR is the primary source.

### SSMMHOS.EMR_REFERENCE
- **Dropped**: Yes
- **Reason**: SSMMEMR has 153x more data (461 vs 3). SSMMEMR is the primary source.

### SSMMHOS.DISCHARGE3_MED
- **Dropped**: Yes
- **Reason**: SSMMEMR has 7x more data (7 vs 1), though both are minimal. Selected SSMMEMR for consistency.

## Questionnaire Mapping

| # | Questionnaire Slug | Source Table | Schema | Encounter Mapping | Clinical Questions |
|---|-------------------|--------------|--------|------------------|-------------------|
| 1 | emr-vital-signs | EMR_VITAL_SIGNS | SSMMEMR | OP_REGNO (direct) | 37 questions |
| 2 | present-complaint | PRESENT_COMPLAINT | SSMMEMR | A_DATE (date-based) | 1 question (CLOB) |
| 3 | emr-diagnosis | EMR_DIAGNOSIS | SSMMEMR | A_DATE (date-based) | 9 questions |
| 4 | emr-ckeditor | EMR_CKEDITOR | SSMMEMR | E_DATE (date-based) | 2 questions (CLOB) |
| 5 | emr-medicin1 | EMR_MEDICIN1 | SSMMHOS | EDATE (date-based) | 2 questions |
| 6 | emr-medicin2 | EMR_MEDICIN2 | SSMMHOS | EMDATE (date-based) | 16 questions |
| 7 | emr-det | EMR_DET | SSMMEMR | EDATE (date-based) | **0 questions - EXCLUDE** |
| 8 | emr-service | EMR_SERVICE | SSMMEMR | EMR_DATE (date-based) | 11 questions |
| 9 | emr-service1 | EMR_SERVICE1 | SSMMEMR | EDATE (date-based) | **0-5 questions - MAY EXCLUDE** |
| 10 | emr-reference | EMR_REFERENCE | SSMMEMR | REFFERENCE_DATE (date-based) | 2 questions |
| 11 | followup-advice | FOLLOWUP_ADVICE | SSMMEMR | A_DATE (date-based) | 1 question (CLOB) |
| 12 | genral-sys-exm | GENRAL_SYS_EXM | SSMMEMR | A_DATE (date-based) | 1 question (CLOB) |
| 13 | patient-allergy | PATIENT_ALLERGY | SSMMEMR | EMDATE (date-based) | 2 questions |
| 14 | outside-investigation | OUTSIDE_INVESTIGATION | SSMMEMR | A_DATE (date-based) | 1 question (CLOB) |
| 15 | pastfamilyhistory | PASTFAMILYHISTORY | SSMMEMR | E_DATE (date-based) | 1 question (CLOB) |
| 16 | procedure-postop | PROCEDURE_POSTOP | SSMMEMR | A_DATE (date-based) | 1 question (CLOB) |
| 17 | patient-data-trans | PATIENT_DATA_TRANS | SSMMEMR | APPOINTMENT_SEQ (needs analysis) | 3 questions |
| 18 | discharge3-med | DISCHARGE3_MED | SSMMEMR | DISCHARGE1NO/DISCHARGE3NO (needs analysis) | 9 questions |
| 19 | patient-remarks | PATIENT_REMARKS | SSMMHOS | CREATE_DATE (date-based) | 3 questions |
| 20 | medical-records | MEDICAL_RECORDS | SSMMHOS | OP_REG_DATE/CHART_DATE (date-based) | 2 questions |

## Encounter Mapping Summary

### Direct OP_REGNO Link (1 table)
- EMR_VITAL_SIGNS

### Date-Based Matching (17 tables)

**CRITICAL**: All date-based matching requires **BOTH patient (OP_NO) AND date** to match.

- **A_DATE**: PRESENT_COMPLAINT, EMR_DIAGNOSIS, FOLLOWUP_ADVICE, GENRAL_SYS_EXM, OUTSIDE_INVESTIGATION, PROCEDURE_POSTOP (6 tables)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.A_DATE
  
- **E_DATE**: EMR_CKEDITOR, PASTFAMILYHISTORY (2 tables)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.E_DATE
  
- **EDATE**: EMR_MEDICIN1, EMR_DET, EMR_SERVICE1 (3 tables)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EDATE
  
- **EMDATE**: EMR_MEDICIN2, PATIENT_ALLERGY (2 tables)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMDATE
  
- **EMR_DATE**: EMR_SERVICE (1 table)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.EMR_DATE
  
- **REFFERENCE_DATE**: EMR_REFERENCE (1 table)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.REFFERENCE_DATE
  
- **CREATE_DATE**: PATIENT_REMARKS (1 table)
  - Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.CREATE_DATE
  
- **OP_REG_DATE/CHART_DATE**: MEDICAL_RECORDS (1 table)
  - OP Match: OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** OP_REG_MST.RE_REGDATE = clinical_data.OP_REG_DATE
  - IP Match: IPREG.OPREGNO → OP_REG_MST.OP_REGNO → OP_REG_MST.OP_NO = clinical_data.OP_NO **AND** IPREG.IPREGDATE = clinical_data.CHART_DATE

### Needs Analysis (2 tables)
- PATIENT_DATA_TRANS (APPOINTMENT_SEQ)
- DISCHARGE3_MED (DISCHARGE1NO, DISCHARGE3NO)

## Total Clinical Questions by Questionnaire

1. **emr-vital-signs**: 37 questions (vitals, BP measurements, etc.)
2. **present-complaint**: 1 question (CLOB text)
3. **emr-diagnosis**: 9 questions
4. **emr-ckeditor**: 2 questions (CLOB text)
5. **emr-medicin1**: 2 questions
6. **emr-medicin2**: 16 questions
7. **emr-service**: 11 questions
8. **emr-reference**: 2 questions
9. **followup-advice**: 1 question (CLOB text)
10. **genral-sys-exm**: 1 question (CLOB text)
11. **patient-allergy**: 2 questions
12. **outside-investigation**: 1 question (CLOB text)
13. **pastfamilyhistory**: 1 question (CLOB text)
14. **procedure-postop**: 1 question (CLOB text)
15. **patient-data-trans**: 3 questions
16. **discharge3-med**: 9 questions
17. **patient-remarks**: 3 questions
18. **medical-records**: 2 questions

**Total**: ~103 clinical questions across 18-20 questionnaires

