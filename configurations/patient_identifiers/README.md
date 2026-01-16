# Patient Identifier Configs Configuration

## Overview

This directory contains the configuration for creating `PatientIdentifierConfig` records that define the patient identifier types from the source system.

## Purpose

The source system has multiple patient identifier types that need to be configured in CARE:
- `OP_NO`: Primary patient number
- `OLD_OPNO`: Legacy patient number
- `ABHA_NO`: ABHA (Ayushman Bharat Health Account) number
- `KHID`: KHID identifier

These configurations enable:
- Structured storage of patient identifiers in `PatientIdentifier` table
- Validation of identifier values (regex, uniqueness)
- Search and lookup by identifier type
- Standardized identifier management

## Source Data

From `migrations/patients/source_meta.yml`:
- **OP_NO**: Present in all patient records (304,922 rows) - Primary key
- **OLD_OPNO**: May be present in some records (VARCHAR2(10))
- **ABHA_NO**: May be present in some records (VARCHAR2(50)) - Health identifier
- **KHID**: May be present in some records (VARCHAR2(50))

## Identifier Config Structure

Each `PatientIdentifierConfig` record contains:

- **external_id**: Deterministic UUID (`uuid.uuid5(uuid.NAMESPACE_OID, f"patient-identifier-{system}")`)
- **status**: `"active"` (to enable usage)
- **facility**: `NULL` (instance-level identifiers)
- **config**: JSON containing identifier configuration

## Config JSON Structure

The `config` JSON field contains:

```json
{
  "use": "<identifier-use>",
  "description": "<description>",
  "system": "<unique-system-identifier>",
  "required": <boolean>,
  "unique": <boolean>,
  "regex": "<validation-pattern>",
  "display": "<human-readable-name>",
  "retrieve_config": {
    "retrieve_with_yob": <boolean>,
    "retrieve_partial_search": <boolean>
  },
  "default_value": null,
  "auto_maintained": false
}
```

## Identifier Configs to Create

### 1. OP_NO (Primary Patient Number)

- **System**: `"op-no"`
- **Display**: `"OP Number"`
- **Use**: `"official"` (primary identifier)
- **Required**: `true` (all patients have OP_NO)
- **Unique**: `true` (OP_NO is unique)
- **Regex**: `"^[0-9]+$"` (numeric only)
- **Description**: `"Primary patient number from source system"`

### 2. OLD_OPNO (Legacy Patient Number)

- **System**: `"old-opno"`
- **Display**: `"Old OP Number"`
- **Use**: `"usual"` (secondary identifier)
- **Required**: `false` (not all patients have OLD_OPNO)
- **Unique**: `false` (may not be unique)
- **Regex**: `"^[A-Z0-9]+$"` (alphanumeric)
- **Description**: `"Legacy patient number from source system"`

### 3. ABHA_NO (ABHA Number)

- **System**: `"abha-no"`
- **Display**: `"ABHA Number"`
- **Use**: `"official"` (government health identifier)
- **Required**: `false` (not all patients have ABHA_NO)
- **Unique**: `true` (ABHA numbers should be unique)
- **Regex**: ABHA format (typically `"^[0-9]{14}$"` or similar, verify actual format)
- **Description**: `"Ayushman Bharat Health Account number"`

### 4. KHID (KHID Identifier)

- **System**: `"khid"`
- **Display**: `"KHID"`
- **Use**: `"usual"` (secondary identifier)
- **Required**: `false` (not all patients have KHID)
- **Unique**: `false` (may not be unique)
- **Regex**: `"^[A-Z0-9]+$"` (alphanumeric)
- **Description**: `"KHID identifier from source system"`

## Identifier Use Types

Following FHIR identifier use types:
- `"usual"`: The identifier recommended for display
- `"official"`: The identifier considered to be most trusted
- `"temp"`: A temporary identifier
- `"secondary"`: An identifier that was assigned in secondary use

## Output

**File**: `output/patient_identifier_configs.sql`

Contains SQL INSERT statements for all patient identifier config records. Each INSERT includes:
- Deterministic `external_id` for reference by patient migration
- Complete `config` JSON structure with validation rules
- `status = 'active'` to enable usage

## Usage

1. **Before patient migration**: Run `patient_identifier_configs.sql` to create all identifier config records
2. **During patient migration**: 
   - Reference identifier configs via `external_id` when creating `PatientIdentifier` records
   - Create `PatientIdentifier` records for each identifier type that has a value for the patient

## Example

```sql
INSERT INTO emr_patientidentifierconfig (
    external_id,
    status,
    facility_id,
    config,
    created_date,
    modified_date,
    deleted
) VALUES (
    '550e8400-e29b-41d4-a716-446655440000',  -- Generated UUID for "op-no"
    'active',
    NULL,  -- Instance-level
    '{
        "use": "official",
        "description": "Primary patient number from source system",
        "system": "op-no",
        "required": true,
        "unique": true,
        "regex": "^[0-9]+$",
        "display": "OP Number",
        "retrieve_config": {
            "retrieve_with_yob": false,
            "retrieve_partial_search": false
        },
        "default_value": null,
        "auto_maintained": false
    }'::jsonb,
    NOW(),
    NOW(),
    false
);
```

## Patient Identifier Creation

During patient migration, for each patient with identifier values:

```sql
-- Create PatientIdentifier for OP_NO
INSERT INTO emr_patientidentifier (
    external_id,
    facility_id,
    patient_id,
    config_id,
    value,
    created_date,
    modified_date,
    deleted
) VALUES (
    '<uuid>',
    NULL,
    (SELECT id FROM emr_patient WHERE external_id = '<patient_uuid>'),
    (SELECT id FROM emr_patientidentifierconfig WHERE external_id = '<op-no-config-uuid>'),
    '<op_no_value>',
    NOW(),
    NOW(),
    false
);
```

## Validation

- **Regex validation**: Identifier values must match the regex pattern
- **Uniqueness**: For `unique: true` identifiers, ensure no duplicates
- **Required**: For `required: true` identifiers, ensure all patients have a value




