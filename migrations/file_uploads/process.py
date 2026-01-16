#!/usr/bin/env python3
"""
File Uploads Migration Process

This script:
1. Loads YAML specifications
2. Queries source database for medical records
3. Joins with OP_REG_MST to get OP_REGNO
4. Maps OP_REGNO to encounter external_id
5. Generates SQL INSERT statements for file uploads
6. Validates against target database
"""

import os
import sys
import json
import yaml
import uuid
import time
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional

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
        return f"'{str(uuid.uuid4())}'"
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
    elif field_type == 'json':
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

def extract_yyyymm(date_value: Any) -> Optional[str]:
    """Extract YYYYMM format from date value."""
    if date_value is None:
        return None
    
    if isinstance(date_value, datetime):
        return date_value.strftime('%Y%m')
    elif isinstance(date_value, date):
        return date_value.strftime('%Y%m')
    elif isinstance(date_value, str):
        try:
            dt = datetime.strptime(date_value[:10], '%Y-%m-%d')
            return dt.strftime('%Y%m')
        except:
            return None
    return None

def generate_internal_name() -> str:
    """Generate internal name using UUID and timestamp."""
    return str(uuid.uuid4()) + str(int(time.time()))

def fetch_medical_records_with_encounters() -> List[Dict[str, Any]]:
    """Fetch medical records joined with OP_REG_MST to get OP_REGNO."""
    query = """
        SELECT 
            mr.MEDRECSEQ,
            mr.OP_NO,
            mr.IP_NO,
            mr.FILENAME,
            mr.OP_REG_DATE,
            mr.SCAN_DATE,
            mr.CHART_DATE,
            mr.MEDREC_CATSEQ,
            mr.PAGE_NO,
            mr.TOT_PAGES,
            mr.SCAN_USER,
            mr.IS_APPROVE,
            mr.APPROVE_DATE,
            mr.APPROVE_USER,
            mr.REMARKS,
            mr.APPROVE_REMARKS,
            mr.CHART_DOCTOR1,
            mr.CHART_DOCTOR2,
            mr.CHART_DOCTOR3,
            op.OP_REGNO
        FROM SSMMEMR.MEDICAL_RECORDS mr
        LEFT JOIN SSMMHOS.OP_REG_MST op ON mr.OP_NO = op.OP_NO 
            AND (
                (mr.OP_REG_DATE IS NOT NULL AND mr.OP_REG_DATE = op.RE_REGDATE)
                OR (mr.OP_REG_DATE IS NULL AND mr.SCAN_DATE IS NOT NULL AND mr.SCAN_DATE = op.RE_REGDATE)
            )
        WHERE mr.OP_NO IS NOT NULL
        ORDER BY mr.MEDRECSEQ
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    return result['rows']

def build_encounter_external_id_map() -> Dict[int, uuid.UUID]:
    """Build mapping from OP_REGNO to encounter external_id."""
    print("  Building encounter OP_REGNO to external_id mapping...")
    
    # Query target database for encounters with source_op_regno in meta
    query = """
        SELECT 
            external_id,
            (meta->>'source_op_regno')::text as source_op_regno
        FROM emr_encounter
        WHERE meta->>'source_op_regno' IS NOT NULL
    """
    
    result = execute_target_query(query)
    if result['error']:
        print(f"    Warning: Could not fetch encounters: {result['error']}")
        return {}
    
    mapping = {}
    for row in result['rows']:
        source_op_regno = row.get('source_op_regno')
        external_id_str = row.get('external_id')
        
        if source_op_regno and external_id_str:
            try:
                op_regno = int(float(source_op_regno))
                external_id = uuid.UUID(external_id_str)
                mapping[op_regno] = external_id
            except (ValueError, TypeError):
                pass
    
    print(f"    Mapped {len(mapping)} OP_REGNO values to encounter external_ids")
    return mapping

def map_file_category(medrec_catseq: Any) -> str:
    """Map MEDREC_CATSEQ to file category."""
    if medrec_catseq is None:
        return 'unspecified'
    
    # Default mapping - can be enhanced based on actual category values
    try:
        catseq = int(medrec_catseq)
        if catseq == -2:
            return 'medical_record'
        # Add more mappings as needed
        return 'unspecified'
    except (ValueError, TypeError):
        return 'unspecified'

def generate_file_upload_sql(
    medical_records: List[Dict[str, Any]],
    encounter_map: Dict[int, uuid.UUID],
    base_url: str
) -> List[str]:
    """Generate SQL INSERT statements for file uploads."""
    sql_statements = []
    skipped_count = 0
    no_encounter_count = 0
    
    for record in medical_records:
        medrecseq = record.get('MEDRECSEQ') or record.get('medrecseq')
        op_no = record.get('OP_NO') or record.get('op_no')
        op_regno = record.get('OP_REGNO') or record.get('op_regno')
        
        if medrecseq is None:
            skipped_count += 1
            continue
        
        # Get encounter external_id
        encounter_external_id = None
        if op_regno:
            try:
                op_regno_int = int(float(op_regno))
                encounter_external_id = encounter_map.get(op_regno_int)
            except (ValueError, TypeError):
                pass
        
        if encounter_external_id is None:
            no_encounter_count += 1
            continue  # Skip records without valid encounter
        
        # Generate external_id
        external_id = uuid.uuid4()
        
        # Generate internal_name
        internal_name = generate_internal_name()
        
        # Name from MEDRECSEQ
        name = str(int(medrecseq))
        
        # File category
        medrec_catseq = record.get('MEDREC_CATSEQ') or record.get('medrec_catseq')
        file_category = map_file_category(medrec_catseq)
        
        # Dates for YYYYMM and created_date
        scan_date = record.get('SCAN_DATE') or record.get('scan_date')
        op_reg_date = record.get('OP_REG_DATE') or record.get('op_reg_date')
        chart_date = record.get('CHART_DATE') or record.get('chart_date')
        
        # Use SCAN_DATE, fallback to OP_REG_DATE, then CHART_DATE
        file_date = scan_date or op_reg_date or chart_date
        created_date = file_date or datetime.now()
        
        # Extract YYYYMM for URL
        yyyymm = extract_yyyymm(file_date) or datetime.now().strftime('%Y%m')
        
        # Construct URL
        url = f"{base_url}/{yyyymm}/{name}"
        
        # Meta data
        meta = {
            'source_medrecseq': int(medrecseq),
            'source_op_no': int(op_no) if op_no else None,
            'source_op_regno': int(op_regno) if op_regno else None,
            'source_table': 'SSMMEMR.MEDICAL_RECORDS',
            'migration_date': datetime.now().isoformat(),
            'url': url,
            'yyyymm': yyyymm
        }
        
        # Build SQL
        sql = f"""
INSERT INTO emr_fileupload (
    external_id, name, internal_name, associating_id, file_type, file_category,
    upload_completed, is_archived, archive_reason, archived_datetime, archived_by_id,
    history, meta, created_date, modified_date, deleted, created_by_id, updated_by_id
) VALUES (
    {sql_format_value(external_id, 'uuid')},
    {sql_format_value(name, 'string')},
    {sql_format_value(internal_name, 'string')},
    {sql_format_value(str(encounter_external_id), 'string')},
    {sql_format_value('encounter', 'string')},
    {sql_format_value(file_category, 'string')},
    TRUE,
    FALSE,
    NULL,
    NULL,
    NULL,
    {sql_format_value({}, 'json')},
    {sql_format_value(meta, 'json')},
    {sql_format_value(created_date, 'datetime')},
    {sql_format_value(created_date, 'datetime')},
    FALSE,
    NULL,
    NULL
);
"""
        sql_statements.append(sql)
    
    if skipped_count > 0:
        print(f"    Skipped {skipped_count} records (missing MEDRECSEQ)")
    if no_encounter_count > 0:
        print(f"    Skipped {no_encounter_count} records (no valid encounter match)")
    
    return sql_statements

def write_sql_output(sql_statements: List[str], output_dir: Path, filename: str):
    """Write SQL statements to file."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / filename
    
    with open(output_file, 'w') as f:
        f.write("-- File Uploads Migration SQL\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write(f"-- Total records: {len(sql_statements)}\n")
        f.write("-- \n")
        f.write("-- This file contains SQL INSERT statements for direct import to target database\n")
        f.write("-- \n\n")
        
        for sql in sql_statements:
            f.write(sql)
            f.write("\n")
    
    print(f"✓ SQL written to {output_file}")
    print(f"  Statements: {len(sql_statements)}")

def validate_migration(output_dir: Path):
    """Validate migrated data against target database."""
    print("\n[6] Validating migrated data...")
    
    # Check if table exists
    schema_file = Path(__file__).parent / 'target_schema.sql'
    result = ensure_schema(schema_file, ['emr_fileupload'])
    
    if not result['success']:
        print(f"✗ Schema validation failed: {result['error']}")
        return False
    
    if result['tables_created']:
        print("  ✓ Created emr_fileupload table")
    else:
        print("  ✓ emr_fileupload table already exists")
    
    # Load SQL file
    sql_file = output_dir / 'file_uploads.sql'
    if not sql_file.exists():
        print(f"✗ SQL file not found: {sql_file}")
        return False
    
    # Execute SQL file
    print("  Loading data into target database...")
    result = execute_sql_file(sql_file)
    
    if not result['success']:
        print(f"✗ Failed to load data: {result['error']}")
        return False
    
    print("  ✓ Data loaded successfully")
    
    # Validate constraints
    print("  Validating constraints...")
    constraint_info = {
        'emr_fileupload': {
            'primary_key': 'id',
            'foreign_keys': [
                {
                    'column': 'created_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                },
                {
                    'column': 'updated_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                },
                {
                    'column': 'archived_by_id',
                    'references': {'table': 'users_user', 'column': 'id'}
                }
            ],
            'unique_constraints': ['external_id'],
            'not_null_columns': ['name', 'internal_name', 'associating_id', 'file_type', 'file_category']
        }
    }
    
    validation_result = validate_all_constraints(['emr_fileupload'], constraint_info)
    
    if validation_result['valid']:
        print("  ✓ All constraints validated successfully")
    else:
        print("  ✗ Constraint validation failed:")
        for error in validation_result['errors']:
            print(f"    - {error}")
        return False
    
    # Validate encounter references
    print("  Validating encounter references...")
    query = """
        SELECT COUNT(*) as orphaned_count
        FROM emr_fileupload fu
        WHERE NOT EXISTS (
            SELECT 1 FROM emr_encounter e
            WHERE e.external_id::text = fu.associating_id
        )
    """
    
    result = execute_target_query(query)
    if result['error']:
        print(f"    Warning: Could not validate encounter references: {result['error']}")
    else:
        orphaned_count = result['rows'][0].get('orphaned_count', 0) if result['rows'] else 0
        if orphaned_count == 0:
            print("  ✓ All encounter references are valid")
        else:
            print(f"  ✗ Found {orphaned_count} orphaned encounter references")
            return False
    
    return True

def main():
    """Main migration process."""
    migration_dir = Path(__file__).parent
    
    print("=" * 60)
    print("File Uploads Migration Process")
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
    
    # Get base URL from environment
    base_url = os.getenv('FILE_UPLOAD_BASE_URL', '')
    if not base_url:
        print("✗ FILE_UPLOAD_BASE_URL environment variable not set")
        return 1
    print(f"✓ Base URL: {base_url}")
    
    # Fetch medical records with encounter mapping
    print("\n[2] Fetching medical records from source database...")
    try:
        medical_records = fetch_medical_records_with_encounters()
        print(f"✓ Fetched {len(medical_records)} medical records")
    except Exception as e:
        print(f"✗ Error fetching medical records: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Build encounter mapping
    print("\n[3] Building encounter mapping...")
    try:
        encounter_map = build_encounter_external_id_map()
        print(f"✓ Built encounter mapping ({len(encounter_map)} encounters)")
    except Exception as e:
        print(f"✗ Error building encounter mapping: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Generate SQL
    print("\n[4] Generating SQL statements...")
    try:
        sql_statements = generate_file_upload_sql(medical_records, encounter_map, base_url)
        print(f"✓ Generated {len(sql_statements)} file upload INSERT statements")
    except Exception as e:
        print(f"✗ Error generating SQL: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Write output
    print("\n[5] Writing SQL output files...")
    try:
        output_dir = migration_dir / 'output'
        write_sql_output(sql_statements, output_dir, 'file_uploads.sql')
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
    print(f"  Medical Records Processed: {len(medical_records)}")
    print(f"  File Uploads Created: {len(sql_statements)}")
    print(f"  SQL file: {output_dir / 'file_uploads.sql'}")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())



