# Clinical Data Tables - Selection and Questionnaire Mapping

## Table Selection Strategy

### Duplicate Tables Analysis

Several tables exist in both SSMMEMR and SSMMHOS schemas. Based on data volume, coverage, and schema purpose:

- **SSMMEMR (EMR Schema)**: Appears to be the primary Electronic Medical Records system with comprehensive OP (Outpatient) clinical data
- **SSMMHOS (HOS Schema)**: Appears to be the Hospital system, may contain IP (Inpatient) focused data or newer/active system

**Selection Criteria:**
1. **Data Volume**: Table with significantly more rows (primary source)
2. **Patient Coverage**: Table with more unique patients
3. **Data Completeness**: Table with more complete date ranges
4. **Schema Purpose**: EMR schema for OP-focused clinical data, HOS schema for IP-focused or active system data

## Selected Tables (Final List)

### SSMMEMR Schema Tables (18 tables)

#### 1. EMR_VITAL_SIGNS
- **Row Count**: 101,071
- **Selected**: SSMMEMR (vs SSMMHOS: 1,884 rows)
- **Reason**: SSMMEMR has 53x more data (101,071 vs 1,884), 36,405 unique patients vs 818
- **Encounter Mapping**: OP_REGNO (direct link)
- **Date Column**: VITAL_SIGNS
- **Questionnaire**: `emr-vital-signs`
- **Clinical Questions** (37 columns):
  - VITAL_SIGNS (date)
  - TEMPERATURE (number)
  - HEIGHT (number)
  - HEART_BEAT (number)
  - RESPIRATION (number)
  - PULSE (number)
  - WEIGHT (number)
  - BMI (number)
  - BP_ARM_LEFT_STANDING_DIA (number)
  - BP_ARM_LEFT_STANDING_SYS (number)
  - BP_ARM_RIGHT_STANDING_DIA (number)
  - BP_ARM_RIGHT_STANDING_SYS (number)
  - BP_ARM_LEFT_SITTING_DIA (number)
  - BP_ARM_LEFT_SITTING_SYS (number)
  - BP_ARM_RIGHT_SITTING_DIA (number)
  - BP_ARM_RIGHT_SITTING_SYS (number)
  - BP_ARM_LEFT_SUPINE_DIA (number)
  - BP_ARM_LEFT_SUPINE_SYS (number)
  - BP_ARM_RIGHT_SUPINE_DIA (number)
  - BP_ARM_RIGHT_SUPINE_SYS (number)
  - BP_LEG_LEFT_STANDING_DIA (number)
  - BP_LEG_LEFT_STANDING_SYS (number)
  - BP_LEG_RIGHT_STANDING_DIA (number)
  - BP_LEG_RIGHT_STANDING_SYS (number)
  - BP_LEG_LEFT_SITTING_DIA (number)
  - BP_LEG_LEFT_SITTING_SYS (number)
  - BP_LEG_RIGHT_SITTING_DIA (number)
  - BP_LEG_RIGHT_SITTING_SYS (number)
  - BP_LEG_LEFT_SUPINE_DIA (number)
  - BP_LEG_LEFT_SUPINE_SYS (number)
  - BP_LEG_RIGHT_SUPINE_DIA (number)
  - BP_LEG_RIGHT_SUPINE_SYS (number)
  - REMARKS (text)
  - BLOOD_GROUP (text)
  - BP_LOWER (number)
  - BP_HIGHER (number)
  - OXYGENSATURATION (number)

#### 2. PRESENT_COMPLAINT
- **Row Count**: 234,386
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: A_DATE (date-based matching)
- **Date Column**: A_DATE
- **Questionnaire**: `present-complaint`
- **Clinical Questions** (1 column):
  - PR_COMPLAINT (text, CLOB)

#### 3. EMR_DIAGNOSIS
- **Row Count**: 90,340
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: A_DATE (date-based matching)
- **Date Column**: A_DATE
- **Questionnaire**: `emr-diagnosis`
- **Clinical Questions** (9 columns):
  - DIAGNOSIS_ID (number)
  - PROVORCONF (text)
  - PROV_DATE (text)
  - CONF_DATE (text)
  - IS_CANCEL (number/boolean)
  - CANCEL_DATE (text)
  - CANCEL_USER (text)
  - IS_SUGERY_REQ (number/boolean)
  - REMARK (text)

#### 4. EMR_CKEDITOR
- **Row Count**: 81,048
- **Selected**: SSMMEMR (vs SSMMHOS: 5,700 rows)
- **Reason**: SSMMEMR has 14x more data (81,048 vs 5,700)
- **Encounter Mapping**: E_DATE (date-based matching)
- **Date Column**: E_DATE
- **Questionnaire**: `emr-ckeditor`
- **Clinical Questions** (2 columns):
  - DESCRIPTION (text, CLOB)
  - DES (text, CLOB)

#### 5. EMR_MEDICIN1
- **Row Count**: 329,088
- **Selected**: SSMMHOS (vs SSMMEMR: 229,855 rows)
- **Reason**: SSMMHOS has 43% more data (329,088 vs 229,855). Both schemas have same unique patients (73,976), but SSMMHOS has more recent data (latest: 2025-11-24 vs 2025-11-24) - appears to be the active/primary system for medicine prescriptions
- **Encounter Mapping**: EDATE (date-based matching)
- **Date Column**: EDATE
- **Questionnaire**: `emr-medicin1`
- **Clinical Questions** (2 columns):
  - OP_NAME (text)
  - ADVICE (text)

#### 6. EMR_MEDICIN2
- **Row Count**: 1,932,589
- **Selected**: SSMMHOS (vs SSMMEMR: 894,191 rows)
- **Reason**: SSMMHOS has 2.2x more data (1,932,589 vs 894,191). Both schemas have same unique patients (53,878). SSMMHOS has more recent data (latest: 2025-11-24) vs SSMMEMR (latest: 2018-08-30) - SSMMHOS is clearly the active/current system for medicine details
- **Encounter Mapping**: EMDATE (date-based matching)
- **Date Column**: EMDATE
- **Questionnaire**: `emr-medicin2`
- **Clinical Questions** (16 columns):
  - IS_QTY (number)
  - QTY (number)
  - PERDAY_QTY (number)
  - DAYS (number)
  - DOSAGE (text)
  - NEW_MEDICINE (text)
  - REMARKS (text)
  - ITNAME (text)
  - MEDICINE_REQ (text)
  - DIRECTION (text)
  - PERCOURSE_QTY (number)
  - FOLLOWED_BY (text)
  - ROUTE_CODE (number)
  - SAMPLE_MED (number)
  - SALE_QTY (number)
  - DOSAGE_TYPE (text)

#### 7. EMR_DET
- **Row Count**: 244,694
- **Selected**: SSMMEMR (vs SSMMHOS: 10,365 rows)
- **Reason**: SSMMEMR has 23x more data (244,694 vs 10,365)
- **Encounter Mapping**: EDATE (date-based matching)
- **Date Column**: EDATE
- **Questionnaire**: `emr-det`
- **Clinical Questions**: None (all columns are identifiers/system fields)
- **Note**: This table appears to be a linking/reference table with no clinical data columns. May need to exclude from questionnaires or use as metadata only.

#### 8. EMR_SERVICE
- **Row Count**: 13,065
- **Selected**: SSMMEMR (vs SSMMHOS: 7,363 rows)
- **Reason**: SSMMEMR has 77% more data (13,065 vs 7,363)
- **Encounter Mapping**: EMR_DATE (date-based matching)
- **Date Column**: EMR_DATE
- **Questionnaire**: `emr-service`
- **Clinical Questions** (11 columns):
  - QTY (number)
  - REMARKS (text)
  - TOOTH (text)
  - COMPLAINT (text)
  - NOTES (text)
  - FRONT (number)
  - BACK (number)
  - LEFT (number)
  - RIGHT (number)
  - TOP (number)
  - STATUS (text)

#### 9. EMR_SERVICE1
- **Row Count**: 9,137
- **Selected**: SSMMEMR (vs SSMMHOS: 4,723 rows)
- **Reason**: SSMMEMR has 93% more data (9,137 vs 4,723)
- **Encounter Mapping**: EDATE (date-based matching)
- **Date Column**: EDATE
- **Questionnaire**: `emr-service1`
- **Clinical Questions** (5 columns - system/operational, may exclude):
  - ALERT (number)
  - SMS (number)
  - SUB_EMP_CO_ID (number)
  - EMP_CO_PLAN1_ID (number)
  - IS_COMPLIMENT_REPEAT (text/boolean)
  - **Note**: These appear to be system/operational fields, not clinical data. May exclude from questionnaire.

#### 10. EMR_REFERENCE
- **Row Count**: 461
- **Selected**: SSMMEMR (vs SSMMHOS: 3 rows)
- **Reason**: SSMMEMR has 153x more data (461 vs 3)
- **Encounter Mapping**: REFFERENCE_DATE (date-based matching)
- **Date Column**: REFFERENCE_DATE
- **Questionnaire**: `emr-reference`
- **Clinical Questions** (2 columns):
  - REMARKS (text)
  - CHARGEABLE (text)

#### 11. FOLLOWUP_ADVICE
- **Row Count**: 126,441
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: A_DATE (date-based matching)
- **Date Column**: A_DATE
- **Questionnaire**: `followup-advice`
- **Clinical Questions** (1 column):
  - ADVICE (text, CLOB)

#### 12. GENRAL_SYS_EXM
- **Row Count**: 70,257
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: A_DATE (date-based matching)
- **Date Column**: A_DATE
- **Questionnaire**: `genral-sys-exm`
- **Clinical Questions** (1 column):
  - EXAMINATION (text, CLOB)

#### 13. PATIENT_ALLERGY
- **Row Count**: 9,582
- **Selected**: SSMMEMR (vs SSMMHOS: 7 rows)
- **Reason**: SSMMEMR has 1,368x more data (9,582 vs 7)
- **Encounter Mapping**: EMDATE (date-based matching)
- **Date Column**: EMDATE
- **Questionnaire**: `patient-allergy`
- **Clinical Questions** (2 columns):
  - ALLERGY (text)
  - ITNAME (text)

#### 14. OUTSIDE_INVESTIGATION
- **Row Count**: 77,054
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: A_DATE (date-based matching)
- **Date Column**: A_DATE
- **Questionnaire**: `outside-investigation`
- **Clinical Questions** (1 column):
  - OUT_INV (text, CLOB)

#### 15. PASTFAMILYHISTORY
- **Row Count**: 47,700
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: E_DATE (date-based matching)
- **Date Column**: E_DATE
- **Questionnaire**: `pastfamilyhistory`
- **Clinical Questions** (1 column):
  - FAMILY_HISTORY (text, CLOB)

#### 16. PROCEDURE_POSTOP
- **Row Count**: 39,930
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: A_DATE (date-based matching)
- **Date Column**: A_DATE
- **Questionnaire**: `procedure-postop`
- **Clinical Questions** (1 column):
  - POST_OP (text, CLOB)

#### 17. PATIENT_DATA_TRANS
- **Row Count**: 36,138
- **Selected**: SSMMEMR (only in EMR schema)
- **Reason**: Only exists in SSMMEMR schema
- **Encounter Mapping**: APPOINTMENT_SEQ (needs analysis - may link to appointment/visit via APPOINTMENT table)
- **Date Column**: UPDATED_DATE (may use for date-based matching)
- **Questionnaire**: `patient-data-trans`
- **Clinical Questions** (3 columns):
  - DURATION (text)
  - UNIT (number)
  - TYPE (text)
  - **Note**: Linked via PATIENT_DATA_MASTER_ID - needs analysis of master table relationship

#### 18. DISCHARGE3_MED
- **Row Count**: 7
- **Selected**: SSMMEMR (vs SSMMHOS: 1 row)
- **Reason**: SSMMEMR has 7x more data (7 vs 1), but both are minimal
- **Encounter Mapping**: DISCHARGE1NO, DISCHARGE3NO (needs analysis - may link to discharge summary/encounter)
- **Date Column**: None
- **Questionnaire**: `discharge3-med`
- **Clinical Questions** (9 columns):
  - MEDICINE (text)
  - QTY (number)
  - DOSAGE (text)
  - NO_DAYS (number)
  - STOPPED (text)
  - NEWITEM (text)
  - UNITS (text)
  - DIRECTION (text)
  - PERDAY_QTY (number)
  - **Note**: Very small dataset (7 rows). May need to analyze DISCHARGE tables to map to encounters.

### SSMMHOS Schema Tables (3 unique tables)

#### 19. PATIENT_REMARKS
- **Row Count**: 522
- **Selected**: SSMMHOS (only in HOS schema)
- **Reason**: Only exists in SSMMHOS schema
- **Encounter Mapping**: CREATE_DATE (date-based matching, patient-level fallback)
- **Date Column**: CREATE_DATE
- **Questionnaire**: `patient-remarks`
- **Clinical Questions** (3 columns):
  - REASON (text)
  - BLOCK_BILL (text)
  - CREATE_DATE (date)

#### 20. MEDICAL_RECORDS
- **Row Count**: 4,419
- **Selected**: SSMMHOS (only in HOS schema)
- **Reason**: Only exists in SSMMHOS schema
- **Encounter Mapping**: OP_REG_DATE (for OP), CHART_DATE (for IP)
- **Date Columns**: OP_REG_DATE, CHART_DATE
- **Questionnaire**: `medical-records`
- **Clinical Questions** (2 columns):
  - REMARKS (text)
  - APPROVE_REMARKS (text)

## Dropped Tables (Duplicates)

### SSMMHOS.EMR_VITAL_SIGNS
- **Row Count**: 1,884
- **Dropped**: Yes
- **Reason**: SSMMEMR has 53x more data (101,071 vs 1,884) and 36,405 unique patients vs 818. SSMMEMR is the primary source for vital signs data.

### SSMMHOS.EMR_CKEDITOR
- **Row Count**: 5,700
- **Dropped**: Yes
- **Reason**: SSMMEMR has 14x more data (81,048 vs 5,700). SSMMEMR is the primary source for clinical notes/descriptions.

### SSMMEMR.EMR_MEDICIN1
- **Row Count**: 229,855
- **Dropped**: Yes
- **Reason**: SSMMHOS has 43% more data (329,088 vs 229,855). Both have same unique patients, but SSMMHOS has more recent/active data. SSMMHOS is the active/primary system for medicine prescriptions.

### SSMMEMR.EMR_MEDICIN2
- **Row Count**: 894,191
- **Dropped**: Yes
- **Reason**: SSMMHOS has 2.2x more data (1,932,589 vs 894,191). Both have same unique patients. SSMMHOS has data through 2025-11-24 vs SSMMEMR only through 2018-08-30 - SSMMHOS is clearly the active/current system for medicine details.

### SSMMHOS.EMR_DET
- **Row Count**: 10,365
- **Dropped**: Yes
- **Reason**: SSMMEMR has 23x more data (244,694 vs 10,365). However, note that EMR_DET may not have clinical data columns.

### SSMMHOS.EMR_SERVICE
- **Row Count**: 7,363
- **Dropped**: Yes
- **Reason**: SSMMEMR has 77% more data (13,065 vs 7,363). SSMMEMR is the primary source for service records.

### SSMMHOS.EMR_SERVICE1
- **Row Count**: 4,723
- **Dropped**: Yes
- **Reason**: SSMMEMR has 93% more data (9,137 vs 4,723). SSMMEMR is the primary source for service records.

### SSMMHOS.PATIENT_ALLERGY
- **Row Count**: 7
- **Dropped**: Yes
- **Reason**: SSMMEMR has 1,368x more data (9,582 vs 7). SSMMEMR is the primary source for allergy records.

### SSMMHOS.EMR_REFERENCE
- **Row Count**: 3
- **Dropped**: Yes
- **Reason**: SSMMEMR has 153x more data (461 vs 3). SSMMEMR is the primary source for reference records.

### SSMMHOS.DISCHARGE3_MED
- **Row Count**: 1
- **Dropped**: Yes
- **Reason**: SSMMEMR has 7x more data (7 vs 1), though both are minimal. SSMMEMR selected for consistency.

## Final Questionnaire List (20 questionnaires)

1. `emr-vital-signs` - SSMMEMR.EMR_VITAL_SIGNS (37 clinical questions)
2. `present-complaint` - SSMMEMR.PRESENT_COMPLAINT (1 clinical question)
3. `emr-diagnosis` - SSMMEMR.EMR_DIAGNOSIS (9 clinical questions)
4. `emr-ckeditor` - SSMMEMR.EMR_CKEDITOR (2 clinical questions)
5. `emr-medicin1` - SSMMHOS.EMR_MEDICIN1 (2 clinical questions)
6. `emr-medicin2` - SSMMHOS.EMR_MEDICIN2 (16 clinical questions)
7. `emr-det` - SSMMEMR.EMR_DET (0 clinical questions - **EXCLUDE** - no clinical data columns)
8. `emr-service` - SSMMEMR.EMR_SERVICE (11 clinical questions)
9. `emr-service1` - SSMMEMR.EMR_SERVICE1 (0-5 clinical questions - **MAY EXCLUDE** - only system/operational fields)
10. `emr-reference` - SSMMEMR.EMR_REFERENCE (2 clinical questions)
11. `followup-advice` - SSMMEMR.FOLLOWUP_ADVICE (1 clinical question)
12. `genral-sys-exm` - SSMMEMR.GENRAL_SYS_EXM (1 clinical question)
13. `patient-allergy` - SSMMEMR.PATIENT_ALLERGY (2 clinical questions)
14. `outside-investigation` - SSMMEMR.OUTSIDE_INVESTIGATION (1 clinical question)
15. `pastfamilyhistory` - SSMMEMR.PASTFAMILYHISTORY (1 clinical question)
16. `procedure-postop` - SSMMEMR.PROCEDURE_POSTOP (1 clinical question)
17. `patient-data-trans` - SSMMEMR.PATIENT_DATA_TRANS (3 clinical questions - needs master table analysis)
18. `discharge3-med` - SSMMEMR.DISCHARGE3_MED (9 clinical questions - very small dataset, needs discharge table analysis)
19. `patient-remarks` - SSMMHOS.PATIENT_REMARKS (3 clinical questions)
20. `medical-records` - SSMMHOS.MEDICAL_RECORDS (2 clinical questions)

## Summary Statistics

- **Total Tables Selected**: 20
- **Total Rows**: ~4.3M rows
- **SSMMEMR Tables**: 17 tables
- **SSMMHOS Tables**: 3 tables (EMR_MEDICIN1, EMR_MEDICIN2, plus 2 unique: PATIENT_REMARKS, MEDICAL_RECORDS)
- **Tables Dropped**: 10 duplicate tables
- **Total Questionnaires**: 18-20 (2 tables may be excluded: EMR_DET, EMR_SERVICE1)
- **Tables Needing Further Analysis**: 2 (PATIENT_DATA_TRANS, DISCHARGE3_MED)

## Excluded Columns (System/Reference Fields)

These columns are **NOT** included in questionnaire questions as they are system/reference fields:

### Common System Fields (excluded from all tables):
- COMPANYCODE, BRANCHCODE, YEARCODE
- OBJECTINFO_ID, VERSION_NO, LEVEL_ID
- CREATED_BY, CREATED_DATE, UPDATED_BY, UPDATED_DATE
- CANCELLED, CANCEL_TIME, CANCEL_USERID, CANCEL_BY, CANCEL_DATE
- APPOINTMENT_ID, APPOINTMENTSEQ
- DO_CODE, DOCTOR_ID (reference codes, not clinical data)
- OP_NO, OP_REGNO, INREGNO, VISITID, ADMIT_NO (identifiers for linking)
- Date columns used for encounter matching (A_DATE, E_DATE, EDATE, EMDATE, EMR_DATE, VITAL_SIGNS, REFFERENCE_DATE, etc.)

### Table-Specific Excluded Fields:
- **EMR_VITAL_SIGNS**: APP_SEQ, VITAL_SIGNS_SEQ, EMR_DETSEQ, ISCANCEL, CANCEL_TIME, CANCEL_COUNTERCODE, CANCEL_USERID
- **EMR_MEDICIN1**: EMRMEDSEQ1, REFNO, IPNO, TOKEN_NO, LOCATION_CODE, COUNTER_ID
- **EMR_MEDICIN2**: EMRMEDSEQ1, EMRMEDSEQ2, ITCODE, CONTENTCODE (reference codes)
- **EMR_SERVICE**: ESERSEQ, ESERSEQ1, EMR_DETSEQ, SVCODE, SER_TRNO, RES1SEQ, SVRATE, BILLED, TEST_DATE, SECTION, EMR_GRP_SEQ, SERV_OR_SERVGRP, SERVICE_COMPANYWISE_FEE_ID, APPROVAL_NO, ACTION, ICDMASTER_ID, PATIENT_ICD_ID, IS_REPEAT, REPEAT_SER_TRANS1_ID, REPEAT_RADIOLOGY_RESULT_ID, SPECIMEN_COLLECTION_ID, DO_CODE
- **EMR_SERVICE1**: ESERSEQ, REQNO, COUNTER_CODE, TOKEN_NO, SMS, ALERT, PAYMENT_MODE, CO_CODE, WARDSEQ, SLNO, DO_CODE, OTHERNO
- **PATIENT_ALLERGY**: PAT_ALSEQ, ALSEQ, ITCODE, CONTENTCODE (reference codes)
- **EMR_REFERENCE**: APPOINTMENTSEQ, APPOINTMENTSEQ_NEW, REFERENCE_DOCODE, REFERENCE_TO_DOCODE, ENTERED_BY, ENTERED_TIME, CANCEL, CANCEL_USERID, CANCEL_TIME
- **PATIENT_DATA_TRANS**: PATIENT_DATA_MASTER_ID, APPOINTMENT_SEQ, UPDATED_BY, UPDATED_DATE
- **DISCHARGE3_MED**: DISCHARGE1NO, DISCHARGE3NO, ITCODE, CONTENTCODE (reference codes)
- **MEDICAL_RECORDS**: MEDRECSEQ, CHART_DOCTOR1, CHART_DOCTOR2, CHART_DOCTOR3, PAGE_NO, TOT_PAGES, MEDREC_CATSEQ, SCAN_DATE, SCAN_USER, IS_APPROVE, APPROVE_DATE, APPROVE_USER, OLD_OPNO, OLD_IP

