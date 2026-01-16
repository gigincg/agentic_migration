# Clinical Data Tables Analysis

## Complete Inventory of Clinical Data Tables

This document contains the complete analysis of all clinical data tables identified in SSMMEMR and SSMMHOS schemas.

## Summary Statistics

- **Total Tables Analyzed**: 28 tables with clinical data
- **Total Rows**: ~4.5+ million rows
- **SSMMEMR Schema**: 18 tables
- **SSMMHOS Schema**: 10 tables

## SSMMEMR Schema Clinical Data Tables

### 1. EMR_VITAL_SIGNS
- **Row Count**: 101,071
- **Encounter Link**: Direct (OP_REGNO)
- **Date Column**: VITAL_SIGNS
- **Patient Link**: OP_NO
- **Clinical Columns**: Temperature, BP (multiple positions), Pulse, Weight, Height, BMI, Respiration, Heart Beat, Oxygen Saturation, Blood Group, Remarks
- **Total Columns**: 48
- **Subject Type**: encounter

### 2. PRESENT_COMPLAINT
- **Row Count**: 234,386
- **Encounter Link**: Date-based (A_DATE)
- **Date Column**: A_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: PR_COMPLAINT (CLOB), DOCTOR_ID, APPOINTMENT_ID
- **Total Columns**: 12
- **Subject Type**: encounter

### 3. EMR_DIAGNOSIS
- **Row Count**: 90,340
- **Encounter Link**: Date-based (A_DATE)
- **Date Column**: A_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: DIAGNOSIS_ID, PROVORCONF, PROV_DATE, CONF_DATE, REMARK, IS_SUGERY_REQ
- **Total Columns**: 19
- **Subject Type**: encounter

### 4. EMR_CKEDITOR
- **Row Count**: 81,048
- **Encounter Link**: Date-based (E_DATE)
- **Date Column**: E_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: DESCRIPTION (CLOB), DES (CLOB), DOC_CODE, FLAG
- **Total Columns**: 8
- **Subject Type**: encounter

### 5. EMR_MEDICIN1
- **Row Count**: 229,855
- **Encounter Link**: Date-based (EDATE)
- **Date Column**: EDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: ADVICE, DO_CODE, REFNO, IPNO, TOKEN_NO, APPOINTMENTSEQ, LOCATION_CODE, REMARKS
- **Total Columns**: 22
- **Subject Type**: encounter

### 6. EMR_MEDICIN2
- **Row Count**: 894,191
- **Encounter Link**: Date-based (EMDATE)
- **Date Column**: EMDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: ITCODE, ITNAME, QTY, PERDAY_QTY, DAYS, DOSAGE, NEW_MEDICINE, REMARKS, MEDICINE_REQ, DIRECTION, PERCOURSE_QTY, FOLLOWED_BY, ROUTE_CODE, SAMPLE_MED, SALE_QTY, DOSAGE_TYPE, CONTENTCODE
- **Total Columns**: 25
- **Subject Type**: encounter

### 7. EMR_DET
- **Row Count**: 244,694
- **Encounter Link**: Date-based (EDATE)
- **Date Column**: EDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: MODU_NO, EMR_DETSEQ, FLAG
- **Total Columns**: 5
- **Subject Type**: encounter

### 8. EMR_SERVICE
- **Row Count**: 13,065
- **Encounter Link**: Date-based (EMR_DATE)
- **Date Column**: EMR_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: SVCODE, QTY, SVRATE, REMARKS, BILLED, TEST_DATE, SECTION, SERV_OR_SERVGRP, APPROVAL_NO, ACTION, TOOTH, COMPLAINT, ICDMASTER_ID, NOTES, PATIENT_ICD_ID, FRONT, BACK, LEFT, RIGHT, TOP, STATUS, IS_REPEAT, REPEAT_SER_TRANS1_ID, REPEAT_RADIOLOGY_RESULT_ID, SPECIMEN_COLLECTION_ID, SER_TRNO, RES1SEQ, EMR_GRP_SEQ, CANCELLED, CANCELLED_TIME, CANCELLED_BY, DO_CODE
- **Total Columns**: 41
- **Subject Type**: encounter

### 9. EMR_SERVICE1
- **Row Count**: 9,137
- **Encounter Link**: Date-based (EDATE)
- **Date Column**: EDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: IP_NO, SEX, AGE, AGE_MONTHS, AGE_DAYS, SRDIVCODE, OP_NAME, DOCTORNAME, PLACE, IS_SV_ENTERED, REQNO, COUNTER_CODE, TOKEN_NO, SMS, ALERT, REMARKS, PAYMENT_MODE, CO_CODE, WARDSEQ, APPOINTMENTSEQ, SLNO, DO_CODE, OTHERNO, CANCELLED, CANCELLED_BY, CANCELLED_TIME
- **Total Columns**: 37
- **Subject Type**: encounter

### 10. EMR_REFERENCE
- **Row Count**: 461
- **Encounter Link**: Date-based (REFFERENCE_DATE)
- **Date Column**: REFFERENCE_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: REFERENCE_DOCODE, REFERENCE_TO_DOCODE, REMARKS, CHARGEABLE, ENTERED_BY, ENTERED_TIME, CANCEL, CANCEL_USERID, CANCEL_TIME, APPOINTMENTSEQ, APPOINTMENTSEQ_NEW
- **Total Columns**: 14
- **Subject Type**: encounter

### 11. FOLLOWUP_ADVICE
- **Row Count**: 126,441 (estimated)
- **Encounter Link**: Date-based (A_DATE)
- **Date Column**: A_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: ADVICE (CLOB), DOCTOR_ID, APPOINTMENT_ID
- **Total Columns**: 12
- **Subject Type**: encounter

### 12. GENRAL_SYS_EXM
- **Row Count**: 70,257 (estimated)
- **Encounter Link**: Date-based (A_DATE)
- **Date Column**: A_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: EXAMINATION (CLOB), DOCTOR_ID, APPOINTMENT_ID
- **Total Columns**: 12
- **Subject Type**: encounter

### 13. PATIENT_ALLERGY
- **Row Count**: 9,582
- **Encounter Link**: Date-based (EMDATE)
- **Date Column**: EMDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: ALLERGY, ITCODE, ITNAME, CONTENTCODE, ALSEQ, DO_CODE, CANCEL, CANCELED_BY, CANCEL_TIME
- **Total Columns**: 13
- **Subject Type**: encounter

### 14. OUTSIDE_INVESTIGATION
- **Row Count**: 77,054 (estimated)
- **Encounter Link**: Date-based (A_DATE)
- **Date Column**: A_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: OUT_INV (CLOB), DOCTOR_ID, APPOINTMENT_ID
- **Total Columns**: 12
- **Subject Type**: encounter

### 15. PASTFAMILYHISTORY
- **Row Count**: 47,700 (estimated)
- **Encounter Link**: Date-based (E_DATE)
- **Date Column**: E_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: FAMILY_HISTORY (CLOB), DOCTOR_ID
- **Total Columns**: 11
- **Subject Type**: encounter

### 16. PROCEDURE_POSTOP
- **Row Count**: 39,930 (estimated)
- **Encounter Link**: Date-based (A_DATE)
- **Date Column**: A_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: POST_OP (CLOB), DOCTOR_ID, APPOINTMENT_ID
- **Total Columns**: 12
- **Subject Type**: encounter

### 17. PATIENT_DATA_TRANS
- **Row Count**: 36,138
- **Encounter Link**: TBD (needs analysis - linked via PATIENT_DATA_MASTER_ID)
- **Patient Link**: OP_NO (via PATIENT_DATA_MASTER_ID)
- **Clinical Columns**: TYPE, DURATION, UNIT, APPOINTMENT_SEQ
- **Total Columns**: 7
- **Subject Type**: TBD

### 18. DISCHARGE3_MED
- **Row Count**: 7
- **Encounter Link**: TBD (has DISCHARGE1NO, DISCHARGE3NO - may link to discharge/encounter)
- **Patient Link**: OP_NO
- **Clinical Columns**: MEDICINE, QTY, DOSAGE, NO_DAYS, STOPPED, NEWITEM, UNITS, DIRECTION, PERDAY_QTY, STOCK, ITCODE, CONTENTCODE
- **Total Columns**: 17
- **Subject Type**: TBD

## SSMMHOS Schema Clinical Data Tables

### 1. EMR_VITAL_SIGNS
- **Row Count**: 1,884
- **Encounter Link**: Direct (OP_REGNO)
- **Date Column**: VITAL_SIGNS
- **Patient Link**: OP_NO
- **Clinical Columns**: Same as SSMMEMR + GRBS, SATURISATION
- **Total Columns**: 45
- **Subject Type**: encounter

### 2. EMR_CKEDITOR
- **Row Count**: 5,700
- **Encounter Link**: Date-based (E_DATE)
- **Date Column**: E_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: DESCRIPTION (CLOB), DESCRIPTION1, DOC_CODE, UPDATED_DATE
- **Total Columns**: 8
- **Subject Type**: encounter

### 3. EMR_MEDICIN1
- **Row Count**: 329,088
- **Encounter Link**: Date-based (EDATE)
- **Date Column**: EDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: ADVICE, DO_CODE, REFNO, IPNO, OP_NAME, OTHERNO, CANCELLED, APPROVED, APPROVED_BY, APPROVED_DT, APPOINTMENTSEQ, COUNTER_CODE, TOKEN_NO, CANCELLED_BY, CANCELLED_DATE, LOCATION_CODE, REMARKS
- **Total Columns**: 27
- **Subject Type**: encounter

### 4. EMR_MEDICIN2
- **Row Count**: 1,932,589
- **Encounter Link**: Date-based (EMDATE)
- **Date Column**: EMDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: Similar to SSMMEMR.EMR_MEDICIN2 + BATCH_NO, EXPR_DATE
- **Total Columns**: 27
- **Subject Type**: encounter

### 5. EMR_DET
- **Row Count**: 10,365
- **Encounter Link**: Date-based (EDATE)
- **Date Column**: EDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: MODU_NO, EMR_DETSEQ
- **Total Columns**: 4
- **Subject Type**: encounter

### 6. EMR_SERVICE
- **Row Count**: 7,363
- **Encounter Link**: Date-based (EMR_DATE)
- **Date Column**: EMR_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: Similar to SSMMEMR.EMR_SERVICE (fewer columns)
- **Total Columns**: 24
- **Subject Type**: encounter

### 7. EMR_SERVICE1
- **Row Count**: 4,723
- **Encounter Link**: Date-based (EDATE)
- **Date Column**: EDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: Similar to SSMMEMR.EMR_SERVICE1
- **Total Columns**: 30
- **Subject Type**: encounter

### 8. PATIENT_ALLERGY
- **Row Count**: 7
- **Encounter Link**: Date-based (EMDATE)
- **Date Column**: EMDATE
- **Patient Link**: OP_NO
- **Clinical Columns**: ALLERGY, ITCODE, ITNAME, CONTENTCODE, ALSEQ, DO_CODE, CANCEL, CANCELED_BY, CANCEL_TIME
- **Total Columns**: 13
- **Subject Type**: encounter

### 9. PATIENT_REMARKS
- **Row Count**: 522
- **Encounter Link**: TBD (no clear date column - has CREATE_DATE)
- **Patient Link**: OP_NO
- **Clinical Columns**: REASON, BLOCK_BILL, CREATE_DATE, CREATE_USER, CANCELED, CANCEL_BY, CANCEL_DATE
- **Total Columns**: 10
- **Subject Type**: TBD (likely patient-level)

### 10. MEDICAL_RECORDS
- **Row Count**: 4,419
- **Encounter Link**: TBD (has OP_REG_DATE, CHART_DATE, SCAN_DATE - may use OP_REG_DATE)
- **Patient Link**: OP_NO, IP_NO
- **Clinical Columns**: CHART_DOCTOR1, CHART_DOCTOR2, CHART_DOCTOR3, PAGE_NO, TOT_PAGES, MEDREC_CATSEQ, SCAN_DATE, SCAN_USER, IS_APPROVE, APPROVE_DATE, APPROVE_USER, REMARKS, APPROVE_REMARKS, OLD_OPNO, CHART_DATE, OP_REG_DATE, OLD_IP
- **Total Columns**: 23
- **Subject Type**: TBD

### 11. EMR_REFERENCE
- **Row Count**: 3
- **Encounter Link**: Date-based (REFFERENCE_DATE)
- **Date Column**: REFFERENCE_DATE
- **Patient Link**: OP_NO
- **Clinical Columns**: Same as SSMMEMR.EMR_REFERENCE
- **Total Columns**: 14
- **Subject Type**: encounter

### 12. DISCHARGE3_MED
- **Row Count**: 1
- **Encounter Link**: TBD (has DISCHARGE1NO, DISCHARGE3NO)
- **Patient Link**: OP_NO
- **Clinical Columns**: Similar to SSMMEMR.DISCHARGE3_MED
- **Total Columns**: 16
- **Subject Type**: TBD

## Encounter Linking Strategy Summary

**IMPORTANT: Encounters = Visits**
- **OP Encounters/Visits**: Source table is `SSMMHOS.OP_REG_MST` - OP_REGNO is the visit/encounter ID
- **IP Encounters/Visits**: Source table is `SSMMHOS.IPREG` - INREGNO is the visit/encounter ID
- All IP encounters (11,411) have OPREGNO linking to OP_REG_MST.OP_REGNO
- OP_REG_MST is NOT just patient registration - it IS the visit/encounter table for OP

### Direct Identifier Mapping

#### OP_REGNO → OP Visit/Encounter
- Links directly to `SSMMHOS.OP_REG_MST` (OP visit table)
- Encounter ID = OP_REGNO
- Tables with OP_REGNO:
  - SSMMEMR.EMR_VITAL_SIGNS
  - SSMMHOS.EMR_VITAL_SIGNS

#### INREGNO or ADMIT_NO → IP Visit/Encounter
- Links directly to `SSMMHOS.IPREG` (IP visit table)
- Encounter ID = INREGNO
- Tables with INREGNO/ADMIT_NO: TBD (need to check clinical data tables)

#### VISITID → Visit/Encounter
- VISITID maps to OP_REGNO (OP visit) or INREGNO (IP visit)
- SQL_VISITRECORD1_* tables have VISITID but are currently empty (0 rows)
- If VISITID exists in clinical data, need mapping logic

### Date-Based Matching (Fallback)
When no direct identifier exists, match by patient and date:
- **A_DATE**: PRESENT_COMPLAINT, EMR_DIAGNOSIS, FOLLOWUP_ADVICE, GENRAL_SYS_EXM, OUTSIDE_INVESTIGATION, PROCEDURE_POSTOP
- **E_DATE**: EMR_CKEDITOR, PASTFAMILYHISTORY
- **EDATE**: EMR_MEDICIN1, EMR_DET, EMR_SERVICE1
- **EMDATE**: EMR_MEDICIN2, PATIENT_ALLERGY
- **EMR_DATE**: EMR_SERVICE
- **VITAL_SIGNS**: EMR_VITAL_SIGNS (also has OP_REGNO - direct link preferred)
- **REFFERENCE_DATE**: EMR_REFERENCE

**Date Matching Logic:**
1. Extract date from clinical data row
2. Find visit/encounter for same patient (OP_NO) on same date:
   - Check OP visits first: `OP_REG_MST.OP_NO = clinical_data.OP_NO AND OP_REG_MST.RE_REGDATE = clinical_date`
   - Check IP visits if no OP match: `IPREG.OPREGNO → OP_REG_MST.OP_REGNO → OP_REG_MST.OP_NO = clinical_data.OP_NO AND IPREG.IPREGDATE = clinical_date`
3. Use matched visit/encounter ID (OP_REGNO for OP, INREGNO for IP)

### Needs Further Analysis
- PATIENT_DATA_TRANS (linked via PATIENT_DATA_MASTER_ID)
- PATIENT_REMARKS (no clear encounter date)
- MEDICAL_RECORDS (multiple date columns - OP_REG_DATE likely)
- DISCHARGE3_MED (has DISCHARGE1NO, DISCHARGE3NO identifiers - may link to discharge/encounter)

## Data Patterns Identified

1. **CLOB Fields**: Many tables use CLOB for large text fields (DESCRIPTION, ADVICE, EXAMINATION, etc.)
2. **Date Columns**: Various naming conventions (A_DATE, E_DATE, EDATE, EMDATE, EMR_DATE, VITAL_SIGNS, REFFERENCE_DATE)
3. **Identifier Columns**: OP_NO (patient), OP_REGNO (encounter), VISITID, ADMIT_NO, APPOINTMENT_ID
4. **System Columns**: COMPANYCODE, BRANCHCODE, YEARCODE, CREATED_BY, UPDATED_BY, CANCELLED, etc.
5. **Clinical Columns**: Vary by table type (vitals, medicines, services, complaints, etc.)

## Next Steps

1. Complete analysis of tables with TBD encounter linking
2. Generate Questionnaire records for all 28 tables
3. Create QuestionnaireResponse migration script
4. Implement encounter linking logic (direct and date-based)
5. Generate SQL INSERT statements for all responses

