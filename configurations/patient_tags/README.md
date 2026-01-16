# Patient Tag Configs Configuration

## Overview

This directory contains the configuration for creating `TagConfig` records for patient tags. Currently, patient tags are **not used in the migration**, but this directory is included for future extensibility.

## Purpose

Tags allow categorizing or marking patients for various purposes:
- **Clinical categories**: "Diabetic", "Hypertensive", "Allergic to Penicillin"
- **Administrative categories**: "VIP", "Insurance Patient", "Cash Patient"
- **Research categories**: "Study Participant", "Control Group"
- **Behavioral categories**: "Non-compliant", "High-risk"

## Current Status

**Not currently used in the migration.**

Patient tags are optional and can be added later if needed for:
- Filtering and searching patients
- Generating reports by category
- Triggering workflows based on tags
- Administrative organization

## Tag Config Structure

If tags are needed, each `TagConfig` record contains:

- **external_id**: Deterministic UUID (`uuid.uuid5(uuid.NAMESPACE_OID, f"patient-tag-{slug}")`)
- **resource**: `"patient"` (indicates this tag applies to patients)
- **status**: `"active"` or `"archived"`
- **display**: Human-readable tag name (e.g., `"Diabetic"`)
- **description**: Description of what the tag represents
- **category**: Tag category (see categories below)
- **priority**: Display priority (default: 100)
- **facility**: `NULL` (instance-level) or specific facility
- **facility_organization**: `NULL` or specific facility organization
- **organization**: `NULL` (instance-level) or specific organization
- **parent**: `NULL` or parent tag config (for hierarchical tags)
- **slug**: Generated from display name (e.g., `"diabetic"`)

## Tag Categories

Following CARE's `TagCategoryChoices` enum:
- `"diet"`: Dietary restrictions or preferences
- `"drug"`: Drug-related tags (allergies, medications)
- `"lab"`: Laboratory-related tags
- `"admin"`: Administrative tags
- `"contact"`: Contact-related tags
- `"clinical"`: Clinical condition tags
- `"behavioral"`: Behavioral tags
- `"research"`: Research-related tags
- `"advance_directive"`: Advance directive tags
- `"safety"`: Safety-related tags

## Example Tag Configs (If Needed)

### Clinical Tags
- **Diabetic**
  - Category: `"clinical"`
  - Display: `"Diabetic"`
  - Description: `"Patient has diabetes"`
  
- **Hypertensive**
  - Category: `"clinical"`
  - Display: `"Hypertensive"`
  - Description: `"Patient has hypertension"`

### Drug Tags
- **Allergic to Penicillin**
  - Category: `"drug"`
  - Display: `"Allergic to Penicillin"`
  - Description: `"Patient has penicillin allergy"`

### Administrative Tags
- **VIP Patient**
  - Category: `"admin"`
  - Display: `"VIP Patient"`
  - Description: `"VIP patient requiring special attention"`

## Output

**File**: `output/patient_tag_configs.sql`

Currently empty. If tags are needed, this file will contain SQL INSERT statements for tag config records.

## Usage (When Needed)

1. **Create tag configs**: Run `patient_tag_configs.sql` to create tag configuration records
2. **Assign tags to patients**: During or after patient migration, assign tags to patients via `PatientTag` records (or similar mechanism)

## Example (If Tags Are Added)

```sql
INSERT INTO emr_tagconfig (
    external_id,
    resource,
    status,
    display,
    description,
    category,
    priority,
    facility_id,
    facility_organization_id,
    organization_id,
    parent_id,
    slug,
    created_date,
    modified_date,
    deleted
) VALUES (
    '550e8400-e29b-41d4-a716-446655440000',  -- Generated UUID
    'patient',
    'active',
    'Diabetic',
    'Patient has diabetes',
    'clinical',
    100,
    NULL,  -- Instance-level
    NULL,
    NULL,
    NULL,  -- No parent
    'diabetic',
    NOW(),
    NOW(),
    false
);
```

## Future Considerations

If patient tags are needed in the future:
1. Analyze source data for tag-like fields (e.g., `CASUALITY_PATIENT`, status flags)
2. Map source tags to CARE tag categories
3. Create tag configs for each tag type
4. Assign tags to patients during migration

## Dependencies

- No dependencies (standalone configuration)
- Can be created independently of other migrations




