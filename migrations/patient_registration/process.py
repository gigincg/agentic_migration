#!/usr/bin/env python3
"""
Patient Registration Migration Process

This script:
1. Loads YAML specifications
2. Queries source database for patient demographics from OP_MASTER
3. Transforms data according to source_map.yml
4. Generates SQL INSERT statements for:
   - emr_patient records
   - emr_patientidentifierconfig record (SSMM ID)
   - emr_patientidentifier records (one per patient with OP_NO)
5. Validates against target database
"""

import os
import sys
import json
import yaml
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional
from decimal import Decimal

# Add project root to path for database utilities
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import shared database query utility
from core.db_query import execute_query
from core.target_db import ensure_schema, execute_sql_file, execute_target_query, get_target_db_type
from core.constraint_validator import validate_all_constraints

def load_yaml(filepath: Path) -> Dict[str, Any]:
    """Load and parse a YAML file."""
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)

def sql_escape_string(value: str) -> str:
    """Escape string for SQL insertion."""
    if value is None:
        return 'NULL'
    # Replace single quotes with double single quotes
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"

def sql_format_value(value: Any, field_type: str) -> str:
    """Format a value for SQL insertion based on field type."""
    if value is None:
        return 'NULL'
    
    if field_type == 'uuid':
        if isinstance(value, uuid.UUID):
            return f"'{str(value)}'"
        return f"'{str(value)}'"
    elif field_type == 'string' or field_type == 'text':
        return sql_escape_string(value)
    elif field_type == 'integer' or field_type == 'number':
        try:
            return str(int(value))
        except (ValueError, TypeError):
            return 'NULL'
    elif field_type == 'boolean':
        if isinstance(value, bool):
            return 'TRUE' if value else 'FALSE'
        if isinstance(value, str):
            return 'TRUE' if value.upper() in ('Y', 'YES', '1', 'TRUE') else 'FALSE'
        return 'FALSE'
    elif field_type == 'date':
        if isinstance(value, date):
            return f"'{value.isoformat()}'"
        if isinstance(value, datetime):
            return f"'{value.date().isoformat()}'"
        if isinstance(value, str):
            try:
                dt = datetime.strptime(value[:10], '%Y-%m-%d')
                return f"'{dt.date().isoformat()}'"
            except:
                return 'NULL'
        return 'NULL'
    elif field_type == 'datetime':
        if isinstance(value, datetime):
            return f"'{value.isoformat()}'"
        if isinstance(value, date):
            return f"'{value.isoformat()} 00:00:00'"
        if isinstance(value, str):
            try:
                dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
                return f"'{dt.isoformat()}'"
            except:
                return 'NULL'
        return 'NULL'
    elif field_type == 'json' or field_type == 'array':
        if isinstance(value, (dict, list)):
            return sql_escape_string(json.dumps(value, default=str))
        if isinstance(value, str):
            try:
                json.loads(value)
                return sql_escape_string(value)
            except:
                return sql_escape_string(json.dumps(value))
        return sql_escape_string(json.dumps(value))
    else:
        return sql_escape_string(str(value))

def sql_format_array(value: List[int]) -> str:
    """Format PostgreSQL integer array."""
    if not value:
        return "ARRAY[]::integer[]"
    return f"ARRAY[{','.join(map(str, value))}]::integer[]"

def fetch_patients_from_source() -> List[Dict[str, Any]]:
    """Fetch patient demographics from OP_MASTER."""
    query = """
        SELECT 
            OP_NO,
            OP_NAME,
            OP_SEX,
            OP_AGE,
            AGE_DAYS,
            AGE_MONTHS,
            DOB_APROX,
            OP_ADDR1,
            OP_ADDR2,
            OP_ADDR3,
            PHONE,
            MOBILE,
            PIN,
            MARITAL_STATUS,
            BLOOD_GROUP,
            EMAIL,
            REG_DATE,
            OLD_OPNO,
            ABHA_NO,
            KHID
        FROM SSMMHOS.OP_MASTER
        WHERE OP_NO IS NOT NULL
        ORDER BY OP_NO
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    return result['rows']

def map_gender(source_sex: Any) -> str:
    """Map source gender codes to target gender values."""
    if source_sex is None:
        return 'other'
    
    sex_str = str(source_sex).strip().upper()
    
    if sex_str in ('M', '1'):
        return 'male'
    elif sex_str in ('F', '2'):
        return 'female'
    elif sex_str in ('T', '3'):
        return 'transgender'
    else:
        return 'other'

def calculate_year_of_birth(row: Dict[str, Any]) -> Optional[int]:
    """Calculate year of birth from available age fields."""
    # Priority 1: Extract year from DOB_APROX if available
    dob_aprox = row.get('DOB_APROX') or row.get('dob_aprox')
    if dob_aprox:
        if isinstance(dob_aprox, date):
            return dob_aprox.year
        elif isinstance(dob_aprox, datetime):
            return dob_aprox.year
        elif isinstance(dob_aprox, str):
            try:
                dt = datetime.strptime(dob_aprox[:10], '%Y-%m-%d')
                return dt.year
            except:
                pass
    
    # Priority 2: Calculate from REG_DATE and OP_AGE
    reg_date = row.get('REG_DATE') or row.get('reg_date')
    op_age = row.get('OP_AGE') or row.get('op_age')
    
    if reg_date and op_age:
        try:
            if isinstance(reg_date, datetime):
                reg_year = reg_date.year
            elif isinstance(reg_date, date):
                reg_year = reg_date.year
            elif isinstance(reg_date, str):
                reg_year = datetime.strptime(reg_date[:10], '%Y-%m-%d').year
            else:
                reg_year = None
            
            if reg_year:
                age = int(float(op_age))
                return reg_year - age
        except (ValueError, TypeError):
            pass
    
    # Priority 3: Calculate from AGE_MONTHS
    age_months = row.get('AGE_MONTHS') or row.get('age_months')
    if reg_date and age_months:
        try:
            if isinstance(reg_date, datetime):
                reg_year = reg_date.year
            elif isinstance(reg_date, date):
                reg_year = reg_date.year
            elif isinstance(reg_date, str):
                reg_year = datetime.strptime(reg_date[:10], '%Y-%m-%d').year
            else:
                reg_year = None
            
            if reg_year:
                months = int(float(age_months))
                return reg_year - (months // 12)
        except (ValueError, TypeError):
            pass
    
    # Priority 4: Calculate from AGE_DAYS
    age_days = row.get('AGE_DAYS') or row.get('age_days')
    if reg_date and age_days:
        try:
            if isinstance(reg_date, datetime):
                reg_year = reg_date.year
            elif isinstance(reg_date, date):
                reg_year = reg_date.year
            elif isinstance(reg_date, str):
                reg_year = datetime.strptime(reg_date[:10], '%Y-%m-%d').year
            else:
                reg_year = None
            
            if reg_year:
                days = int(float(age_days))
                return reg_year - (days // 365)
        except (ValueError, TypeError):
            pass
    
    return None

def build_instance_identifiers(row: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build instance_identifiers JSON array from source fields."""
    identifiers = []
    
    # OLD_OPNO
    old_opno = row.get('OLD_OPNO') or row.get('old_opno')
    if old_opno:
        identifiers.append({
            'system': 'old_opno',
            'value': str(old_opno)
        })
    
    # ABHA_NO
    abha_no = row.get('ABHA_NO') or row.get('abha_no')
    if abha_no:
        identifiers.append({
            'system': 'abha_no',
            'value': str(abha_no)
        })
    
    # KHID
    khid = row.get('KHID') or row.get('khid')
    if khid:
        identifiers.append({
            'system': 'khid',
            'value': str(khid)
        })
    
    return identifiers

def generate_patient_identifier_config_sql(migration_user_id: int) -> str:
    """Generate SQL INSERT for SSMM ID patient identifier config."""
    # Generate deterministic UUID for SSMM ID config
    config_external_id = uuid.uuid5(uuid.NAMESPACE_OID, 'patient-identifier-config-ssmm-id')
    
    config_json = {
        "use": "official",
        "description": "SSMM Hospital Patient ID from source OP_NO",
        "system": "ssmm-id",
        "required": True,
        "unique": True,
        "regex": "^[0-9]+$",
        "display": "SSMM ID",
        "retrieve_config": {
            "retrieve_with_yob": False,
            "retrieve_partial_search": False
        },
        "default_value": None,
        "auto_maintained": False
    }
    
    now = datetime.now().isoformat()
    
    sql = f"""
-- PatientIdentifierConfig for SSMM ID
INSERT INTO emr_patientidentifierconfig (
    external_id, status, facility_id, config,
    history, meta, created_date, modified_date, deleted,
    created_by_id, updated_by_id
) VALUES (
    {sql_format_value(config_external_id, 'uuid')},
    'active',
    NULL,
    {sql_format_value(config_json, 'json')},
    {sql_format_value({}, 'json')},
    {sql_format_value({'migration_source': 'patient_registration', 'migration_date': now}, 'json')},
    NOW(),
    NOW(),
    FALSE,
    NULL,
    NULL
)
ON CONFLICT (external_id) DO UPDATE SET
    status = EXCLUDED.status,
    config = EXCLUDED.config,
    modified_date = NOW(),
    updated_by_id = EXCLUDED.updated_by_id;
"""
    return sql

def get_ssmm_id_config_external_id() -> uuid.UUID:
    """Get the external_id for SSMM ID patient identifier config."""
    return uuid.uuid5(uuid.NAMESPACE_OID, 'patient-identifier-config-ssmm-id')

def generate_patient_sql(
    patients: List[Dict[str, Any]],
    migration_user_id: int
) -> tuple[List[str], List[str]]:
    """
    Generate SQL INSERT statements for patients and patient identifiers.
    Returns: (patient_sql_statements, patient_identifier_sql_statements)
    """
    patient_sql_statements = []
    patient_identifier_sql_statements = []
    skipped_count = 0
    
    ssmm_config_external_id = get_ssmm_id_config_external_id()
    
    for row in patients:
        op_no = row.get('OP_NO') or row.get('op_no')
        op_name = row.get('OP_NAME') or row.get('op_name')
        
        if not op_no or not op_name:
            skipped_count += 1
            continue
        
        # Generate patient ID: OP_NO * 100
        # Handle decimal OP_NO values (e.g., 115.0, 115.1) by multiplying the full decimal value
        try:
            patient_id = int(float(op_no) * 100)
        except (ValueError, TypeError):
            skipped_count += 1
            continue
        
        # Generate external_id deterministically
        external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{op_no}')
        
        # Map fields
        name = str(op_name).strip()
        gender = map_gender(row.get('OP_SEX') or row.get('op_sex'))
        
        # Phone: prefer PHONE, fallback to MOBILE
        phone = row.get('PHONE') or row.get('phone')
        mobile = row.get('MOBILE') or row.get('mobile')
        phone_number = phone if phone else (mobile if mobile else '')
        if phone_number and isinstance(phone_number, (int, float, Decimal)):
            phone_number = str(int(phone_number))
        
        # Address: concatenate OP_ADDR1, OP_ADDR2, OP_ADDR3
        addr1 = row.get('OP_ADDR1') or row.get('op_addr1') or ''
        addr2 = row.get('OP_ADDR2') or row.get('op_addr2') or ''
        addr3 = row.get('OP_ADDR3') or row.get('op_addr3') or ''
        address_parts = [str(a).strip() for a in [addr1, addr2, addr3] if a]
        address = '\n'.join(address_parts) if address_parts else ''
        
        # PIN
        pin = row.get('PIN') or row.get('pin')
        pincode = int(pin) if pin else None
        
        # Date of birth
        dob_aprox = row.get('DOB_APROX') or row.get('dob_aprox')
        date_of_birth = dob_aprox if dob_aprox else None
        
        # Year of birth
        year_of_birth = calculate_year_of_birth(row)
        
        # Marital status
        marital_status = row.get('MARITAL_STATUS') or row.get('marital_status')
        
        # Blood group
        blood_group = row.get('BLOOD_GROUP') or row.get('blood_group') or ''
        
        # Instance identifiers
        instance_identifiers = build_instance_identifiers(row)
        
        # Timestamps from REG_DATE
        reg_date = row.get('REG_DATE') or row.get('reg_date')
        created_date = reg_date if reg_date else datetime.now()
        modified_date = created_date
        
        # Meta data
        meta = {
            'source_op_no': int(float(op_no)),
            'source_table': 'SSMMHOS.OP_MASTER',
            'migration_date': datetime.now().isoformat()
        }
        
        # Build patient SQL
        patient_sql = f"""
INSERT INTO emr_patient (
    id, external_id, name, gender, phone_number, emergency_phone_number,
    address, permanent_address, pincode, date_of_birth, year_of_birth,
    deceased_datetime, marital_status, blood_group, geo_organization_id,
    organization_cache, users_cache, instance_identifiers, facility_identifiers,
    instance_tags, facility_tags, extensions, history, meta,
    created_date, modified_date, deleted, created_by_id, updated_by_id
) VALUES (
    {patient_id},
    {sql_format_value(external_id, 'uuid')},
    {sql_format_value(name, 'string')},
    {sql_format_value(gender, 'string')},
    {sql_format_value(phone_number, 'string')},
    {sql_format_value('', 'string')},
    {sql_format_value(address, 'text')},
    {sql_format_value('', 'text')},
    {sql_format_value(pincode, 'integer')},
    {sql_format_value(date_of_birth, 'date')},
    {sql_format_value(year_of_birth, 'integer')},
    NULL,
    {sql_format_value(marital_status, 'string')},
    {sql_format_value(blood_group, 'string')},
    NULL,
    {sql_format_array([])},
    {sql_format_array([])},
    {sql_format_value(instance_identifiers, 'json')},
    {sql_format_value({}, 'json')},
    {sql_format_array([])},
    {sql_format_value({}, 'json')},
    {sql_format_value({}, 'json')},
    {sql_format_value({}, 'json')},
    {sql_format_value(meta, 'json')},
    {sql_format_value(created_date, 'datetime')},
    {sql_format_value(modified_date, 'datetime')},
    FALSE,
    NULL,
    NULL
);
"""
        patient_sql_statements.append(patient_sql)
        
        # Build patient identifier SQL
        # Note: config_id will be looked up from config external_id in a subquery
        identifier_external_id = uuid.uuid4()
        identifier_meta = {
            'source_op_no': int(float(op_no)),
            'identifier_type': 'ssmm-id',
            'migration_date': datetime.now().isoformat()
        }
        
        identifier_sql = f"""
INSERT INTO emr_patientidentifier (
    external_id, facility_id, patient_id, config_id, value,
    history, meta, created_date, modified_date, deleted,
    created_by_id, updated_by_id
) VALUES (
    {sql_format_value(identifier_external_id, 'uuid')},
    NULL,
    {patient_id},
    (SELECT id FROM emr_patientidentifierconfig WHERE external_id = {sql_format_value(ssmm_config_external_id, 'uuid')}),
    {sql_format_value(str(int(float(op_no))), 'string')},
    {sql_format_value({}, 'json')},
    {sql_format_value(identifier_meta, 'json')},
    {sql_format_value(created_date, 'datetime')},
    {sql_format_value(modified_date, 'datetime')},
    FALSE,
    NULL,
    NULL
);
"""
        patient_identifier_sql_statements.append(identifier_sql)
    
    if skipped_count > 0:
        print(f"    Skipped {skipped_count} records (missing OP_NO or OP_NAME)")
    
    return patient_sql_statements, patient_identifier_sql_statements

def write_sql_output(
    config_sql: str,
    patient_sql: List[str],
    identifier_sql: List[str],
    output_dir: Path
):
    """Write SQL statements to output files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Write patient identifier config
    config_file = output_dir / 'patient_identifier_config.sql'
    with open(config_file, 'w') as f:
        f.write("-- Patient Identifier Config Migration SQL\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write("-- \n")
        f.write("-- This file contains the SSMM ID patient identifier config\n")
        f.write("-- Run this file BEFORE patient and patient identifier migrations\n")
        f.write("-- \n\n")
        f.write(config_sql)
    print(f"✓ Patient identifier config SQL written to {config_file}")
    
    # Write patients
    patient_file = output_dir / 'patients.sql'
    with open(patient_file, 'w') as f:
        f.write("-- Patient Registration Migration SQL\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write(f"-- Total records: {len(patient_sql)}\n")
        f.write("-- \n")
        f.write("-- This file contains SQL INSERT statements for emr_patient table\n")
        f.write("-- Run this file AFTER patient_identifier_config.sql\n")
        f.write("-- \n\n")
        for sql in patient_sql:
            f.write(sql)
            f.write("\n")
    print(f"✓ Patient SQL written to {patient_file}")
    print(f"  Statements: {len(patient_sql)}")
    
    # Write patient identifiers
    identifier_file = output_dir / 'patient_identifiers.sql'
    with open(identifier_file, 'w') as f:
        f.write("-- Patient Identifier Migration SQL\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write(f"-- Total records: {len(identifier_sql)}\n")
        f.write("-- \n")
        f.write("-- This file contains SQL INSERT statements for emr_patientidentifier table\n")
        f.write("-- Run this file AFTER patients.sql\n")
        f.write("-- \n\n")
        for sql in identifier_sql:
            f.write(sql)
            f.write("\n")
    print(f"✓ Patient identifier SQL written to {identifier_file}")
    print(f"  Statements: {len(identifier_sql)}")

def validate_migration(output_dir: Path):
    """Validate migrated data against target database."""
    print("\n[6] Validating migrated data...")
    
    # Check if tables exist
    schema_file = Path(__file__).parent / 'target_schema.sql'
    result = ensure_schema(schema_file, ['emr_patient', 'emr_patientidentifierconfig', 'emr_patientidentifier'])
    
    if not result['success']:
        print(f"✗ Schema validation failed: {result['error']}")
        return False
    
    if result['tables_created']:
        print(f"  ✓ Created tables: {', '.join(result['tables_checked'])}")
    else:
        print(f"  ✓ Tables already exist: {', '.join(result['tables_checked'])}")
    
    # Load SQL files in order
    sql_files = [
        ('patient_identifier_config.sql', 'Patient identifier config'),
        ('patients.sql', 'Patients'),
        ('patient_identifiers.sql', 'Patient identifiers')
    ]
    
    for filename, description in sql_files:
        sql_file = output_dir / filename
        if not sql_file.exists():
            print(f"✗ SQL file not found: {sql_file}")
            return False
        
        print(f"  Loading {description}...")
        result = execute_sql_file(sql_file)
        
        if not result['success']:
            print(f"✗ Failed to load {description}: {result['error']}")
            return False
        
        print(f"  ✓ {description} loaded successfully")
    
    # Validate constraints
    print("  Validating constraints...")
    constraint_info = {
        'emr_patient': {
            'primary_key': 'id',
            'foreign_keys': [
                {
                    'column': 'geo_organization_id',
                    'references': {'table': 'emr_organization', 'column': 'id'}
                },
                {
                    'column': 'created_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                },
                {
                    'column': 'updated_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                }
            ],
            'unique_constraints': ['external_id'],
            'not_null_columns': ['name', 'gender']
        },
        'emr_patientidentifierconfig': {
            'primary_key': 'id',
            'foreign_keys': [
                {
                    'column': 'facility_id',
                    'references': {'table': 'facility_facility', 'column': 'id'}
                },
                {
                    'column': 'created_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                },
                {
                    'column': 'updated_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                }
            ],
            'unique_constraints': ['external_id'],
            'not_null_columns': ['status']
        },
        'emr_patientidentifier': {
            'primary_key': 'id',
            'foreign_keys': [
                {
                    'column': 'facility_id',
                    'references': {'table': 'facility_facility', 'column': 'id'}
                },
                {
                    'column': 'patient_id',
                    'references': {'table': 'emr_patient', 'column': 'id'}
                },
                {
                    'column': 'config_id',
                    'references': {'table': 'emr_patientidentifierconfig', 'column': 'id'}
                },
                {
                    'column': 'created_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                },
                {
                    'column': 'updated_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                }
            ],
            'unique_constraints': ['external_id'],
            'not_null_columns': ['patient_id', 'config_id', 'value']
        }
    }
    
    validation_result = validate_all_constraints(
        ['emr_patient', 'emr_patientidentifierconfig', 'emr_patientidentifier'],
        constraint_info
    )
    
    if validation_result['valid']:
        print("  ✓ All constraints validated successfully")
    else:
        print("  ✗ Constraint validation failed:")
        for error in validation_result['errors']:
            print(f"    - {error}")
        return False
    
    # Verify record counts
    print("  Verifying record counts...")
    
    # Count patients
    query = "SELECT COUNT(*) as count FROM emr_patient WHERE deleted = FALSE"
    result = execute_target_query(query)
    if result['error']:
        print(f"    Warning: Could not count patients: {result['error']}")
    else:
        patient_count = result['rows'][0].get('count', 0) if result['rows'] else 0
        print(f"    ✓ Patients in database: {patient_count}")
    
    # Count patient identifiers
    query = "SELECT COUNT(*) as count FROM emr_patientidentifier WHERE deleted = FALSE"
    result = execute_target_query(query)
    if result['error']:
        print(f"    Warning: Could not count patient identifiers: {result['error']}")
    else:
        identifier_count = result['rows'][0].get('count', 0) if result['rows'] else 0
        print(f"    ✓ Patient identifiers in database: {identifier_count}")
    
    # Verify all patients have identifiers
    query = """
        SELECT COUNT(*) as orphaned_count
        FROM emr_patient p
        WHERE p.deleted = FALSE
        AND NOT EXISTS (
            SELECT 1 FROM emr_patientidentifier pi
            WHERE pi.patient_id = p.id AND pi.deleted = FALSE
        )
    """
    result = execute_target_query(query)
    if result['error']:
        print(f"    Warning: Could not verify patient identifiers: {result['error']}")
    else:
        orphaned_count = result['rows'][0].get('orphaned_count', 0) if result['rows'] else 0
        if orphaned_count == 0:
            print("    ✓ All patients have identifiers")
        else:
            print(f"    ✗ Found {orphaned_count} patients without identifiers")
            return False
    
    return True

def main():
    """Main migration process."""
    migration_dir = Path(__file__).parent
    
    print("=" * 60)
    print("Patient Registration Migration Process")
    print("=" * 60)
    
    # Load specifications
    print("\n[1] Loading specifications...")
    try:
        output_spec = load_yaml(migration_dir / 'output.yml')
        source_meta = load_yaml(migration_dir / 'source_meta.yml')
        print("✓ Specifications loaded")
    except Exception as e:
        print(f"✗ Error loading specifications: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Get migration user ID from environment
    migration_user_id = int(os.getenv('MIGRATION_USER_ID', '1'))
    print(f"✓ Migration user ID: {migration_user_id}")
    
    # Fetch patients from source
    print("\n[2] Fetching patients from source database...")
    try:
        patients = fetch_patients_from_source()
        print(f"✓ Fetched {len(patients)} patient records")
    except Exception as e:
        print(f"✗ Error fetching patients: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Generate patient identifier config SQL
    print("\n[3] Generating patient identifier config SQL...")
    try:
        config_sql = generate_patient_identifier_config_sql(migration_user_id)
        print("✓ Generated patient identifier config SQL")
    except Exception as e:
        print(f"✗ Error generating config SQL: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Generate SQL statements
    print("\n[4] Generating SQL statements...")
    try:
        patient_sql, identifier_sql = generate_patient_sql(patients, migration_user_id)
        print(f"✓ Generated {len(patient_sql)} patient INSERT statements")
        print(f"✓ Generated {len(identifier_sql)} patient identifier INSERT statements")
    except Exception as e:
        print(f"✗ Error generating SQL: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Write output files
    print("\n[5] Writing SQL output files...")
    try:
        output_dir = migration_dir / 'output'
        write_sql_output(config_sql, patient_sql, identifier_sql, output_dir)
    except Exception as e:
        print(f"✗ Error writing output: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Validate against target database
    try:
        if not validate_migration(output_dir):
            print("\n✗ Migration validation failed")
            return 1
    except Exception as e:
        print(f"\n✗ Error during validation: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 60)
    print("✓ Migration completed successfully!")
    print("=" * 60)
    print(f"\nSummary:")
    print(f"  Patient Records Processed: {len(patients)}")
    print(f"  Patients Created: {len(patient_sql)}")
    print(f"  Patient Identifiers Created: {len(identifier_sql)}")
    print(f"  SQL files:")
    print(f"    - {output_dir / 'patient_identifier_config.sql'}")
    print(f"    - {output_dir / 'patients.sql'}")
    print(f"    - {output_dir / 'patient_identifiers.sql'}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())


