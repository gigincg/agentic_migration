#!/usr/bin/env python3
"""
Questionnaire Responses Migration Process

This script:
1. Loads YAML specifications
2. Queries source database for clinical data from all identified tables
3. Performs encounter linking (direct OP_REGNO or date-based with patient verification)
4. Generates QuestionnaireResponse SQL INSERT statements
5. Validates against target test database

Key Design Decisions:
- All relations use numerical IDs (not UUIDs)
- UUIDs are only used for external_id fields
- patient_id = OP_NO (direct mapping from source)
- encounter_id = OP_REGNO (direct mapping from source)
- Sequential processing (no multi-threading)
- Separate output file per source table
"""

import os
import sys
import json
import yaml
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Force unbuffered output
sys.stdout.reconfigure(line_buffering=True)
sys.stderr.reconfigure(line_buffering=True)

# Add project root to path for database utilities
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import shared utilities
from core.db_query import execute_query
from core.target_db import get_target_db_connection, execute_target_query, ensure_schema, execute_sql_file

# Get migration user ID from environment
MIGRATION_USER_ID = int(os.getenv('MIGRATION_USER_ID', '1'))

# Global deduplication tracker: {table_name: set(business_keys)}
deduplication_tracker = {}


def log(message: str, level: str = "INFO"):
    """Log a message with timestamp and flush immediately."""
    timestamp = datetime.now().strftime("%H:%M:%S")
    print(f"[{timestamp}] [{level}] {message}", flush=True)

def load_yaml(filepath: Path) -> Dict[str, Any]:
    """Load and parse a YAML file."""
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)

def sql_escape_string(value: str) -> str:
    """Escape string for SQL insertion."""
    if value is None:
        return 'NULL'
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
            return sql_escape_string(json.dumps(value))
        if isinstance(value, str):
            try:
                json.loads(value)
                return sql_escape_string(value)
            except:
                return sql_escape_string(json.dumps(value))
        return sql_escape_string(json.dumps(value))
    else:
        return sql_escape_string(str(value))

def get_patient_id_from_op_no(op_no: float) -> int:
    """
    Convert OP_NO to patient_id.
    OP_NO may have decimals (e.g., 12345.67), so we multiply by 100 to get integer.
    """
    return int(float(op_no) * 100)

def get_patient_external_id(patient_id: int) -> uuid.UUID:
    """Generate patient external_id from patient_id (OP_NO * 100)."""
    return uuid.uuid5(uuid.NAMESPACE_OID, f'patient-{patient_id}')

def check_encounter_exists(op_regno: int) -> bool:
    """
    Check if encounter exists in target database.
    OP_REGNO is always the encounter ID.
    """
    query = """
        SELECT id FROM emr_encounter WHERE id = %s
    """
    result = execute_target_query(query, (op_regno,))
    if result and 'rows' in result and len(result['rows']) > 0:
        return True
    return False

def find_encounter_id_by_patient_and_date(op_no: float, clinical_date: Any) -> Optional[int]:
    """
    Find encounter ID by matching BOTH patient (OP_NO) AND date.
    CRITICAL: Both conditions must match.
    Returns numerical encounter ID.
    """
    if not clinical_date:
        return None
    
    # Convert clinical_date to date string
    if isinstance(clinical_date, datetime):
        date_str = clinical_date.date().isoformat()
    elif isinstance(clinical_date, date):
        date_str = clinical_date.isoformat()
    elif isinstance(clinical_date, str):
        try:
            # Try to parse date
            dt = datetime.strptime(clinical_date[:10], '%Y-%m-%d')
            date_str = dt.date().isoformat()
        except:
            return None
    else:
        return None
    
    # patient_id = OP_NO * 100 (to handle decimal OP_NO)
    patient_id = get_patient_id_from_op_no(op_no)
    
    # Try OP encounters first
    query = """
        SELECT e.id 
        FROM emr_encounter e
        WHERE e.patient_id = %s
          AND DATE(COALESCE(
            (e.period->>'start')::date,
            e.created_date::date
          )) = DATE(%s)
          AND e.encounter_class IN ('outpatient', 'emergency')
        ORDER BY e.created_date ASC
        LIMIT 1
    """
    result = execute_target_query(query, (patient_id, date_str))
    if result and 'rows' in result and len(result['rows']) > 0:
        row = result['rows'][0]
        return row.get('id') or row.get('ID')
    
    # Try IP encounters
    query = """
        SELECT e.id 
        FROM emr_encounter e
        WHERE e.patient_id = %s
          AND DATE(COALESCE(
            (e.period->>'start')::date,
            e.created_date::date
          )) = DATE(%s)
          AND e.encounter_class = 'inpatient'
        ORDER BY e.created_date ASC
        LIMIT 1
    """
    result = execute_target_query(query, (patient_id, date_str))
    if result and 'rows' in result and len(result['rows']) > 0:
        row = result['rows'][0]
        return row.get('id') or row.get('ID')
    
    return None

def get_questionnaire_slug(table_name: str) -> str:
    """Generate questionnaire slug from table name (without schema prefix)."""
    # Convert to lowercase and replace underscores with hyphens
    slug = table_name.lower().replace('_', '-')
    return slug

def get_business_key(table_name: str, row: Dict[str, Any]) -> Optional[str]:
    """
    Extract business key for deduplication (COMPANYCODE ignored).
    Returns None if key fields are missing.
    """
    key_mapping = {
        'EMR_VITAL_SIGNS': lambda r: f"{r.get('APP_SEQ')}|{r.get('VITAL_SIGNS_SEQ')}",
        'EMR_CKEDITOR': lambda r: f"{r.get('APPSEQ')}",
        'EMR_MEDICIN1': lambda r: f"{r.get('EMRMEDSEQ1')}",
        'EMR_MEDICIN2': lambda r: f"{r.get('EMRMEDSEQ2')}",
        'EMR_DET': lambda r: f"{r.get('EMR_DETSEQ')}",
        'EMR_SERVICE': lambda r: f"{r.get('ESERSEQ1')}",
        'EMR_SERVICE1': lambda r: f"{r.get('ESERSEQ')}",
        'PATIENT_ALLERGY': lambda r: f"{r.get('PAT_ALSEQ')}",
        'EMR_REFERENCE': lambda r: f"{r.get('APPOINTMENTSEQ')}",
        'PATIENT_REMARKS': lambda r: f"{r.get('ROWID')}",  # Unique to SSMMHOS
        'MEDICAL_RECORDS': lambda r: f"{r.get('ROWID')}",  # Unique to SSMMHOS
    }
    
    if table_name in key_mapping:
        try:
            key = key_mapping[table_name](row)
            # Check if any part is None
            if 'None' in key:
                return None
            return key
        except (KeyError, TypeError):
            return None
    return None

def get_questionnaire_id_from_slug(slug: str) -> Optional[int]:
    """Get questionnaire ID (numerical) from slug."""
    query = """
        SELECT id FROM emr_questionnaire WHERE slug = %s
    """
    result = execute_target_query(query, (slug,))
    if result and 'rows' in result and len(result['rows']) > 0:
        row = result['rows'][0]
        return row.get('id') or row.get('ID')
    return None

def fetch_clinical_data(schema: str, table_name: str) -> List[Dict[str, Any]]:
    """Fetch clinical data from source table."""
    full_table_name = f"{schema}.{table_name}"
    query = f"SELECT * FROM {full_table_name}"
    
    result = execute_query(query)
    
    if not result or 'rows' not in result:
        return []
    
    return result['rows']

def get_identifier_columns(columns: List[str]) -> set:
    """Identify columns that are identifiers (not clinical data)."""
    identifier_patterns = [
        'OP_NO', 'OPNO', 'OPREGNO', 'OP_REGNO',
        'INREGNO', 'IN_REGNO', 'ADMIT_NO', 'ADMITNO',
        'VISITID', 'VISIT_ID', 'ROWID',
        'APPOINTMENT_SEQ', 'APPOINTMENT_ID',
        'DISCHARGE1NO', 'DISCHARGE3NO'
    ]
    
    identifier_cols = set()
    for col in columns:
        col_upper = col.upper()
        if any(pattern in col_upper for pattern in identifier_patterns):
            identifier_cols.add(col)
    
    return identifier_cols


def find_timestamp_in_row(row: Dict[str, Any], field_names: List[str]) -> Optional[Any]:
    """
    Find a timestamp field in the row by checking a list of possible field names.
    Returns the first non-null value found.
    """
    for field_name in field_names:
        # Check exact match (case-insensitive)
        for key in row.keys():
            if key.upper() == field_name.upper():
                value = row[key]
                if value is not None:
                    return value
    return None


def get_created_timestamp(row: Dict[str, Any]) -> Optional[Any]:
    """
    Extract creation timestamp from source row.
    Checks fields in order of preference.
    """
    creation_fields = [
        'CREATE_DATE', 'CREATED_DATE', 'CREATEDATE', 'CREATION_DATE',
        'INSERT_DATE', 'INSERTED_DATE', 'INSERTDATE',
        'DATE_CREATED', 'DATE_INSERTED',
        'REG_DATE', 'REGISTRATION_DATE', 'REGDATE'
    ]
    return find_timestamp_in_row(row, creation_fields)


def get_modified_timestamp(row: Dict[str, Any]) -> Optional[Any]:
    """
    Extract modification timestamp from source row.
    Checks fields in order of preference.
    Falls back to creation timestamp if not found.
    """
    modification_fields = [
        'UPDATE_DATE', 'UPDATED_DATE', 'UPDATEDATE', 'MODIFICATION_DATE',
        'MODIFY_DATE', 'MODIFIED_DATE', 'MODIFYDATE',
        'DATE_UPDATED', 'DATE_MODIFIED',
        'LAST_UPDATED', 'LAST_MODIFIED', 'LASTUPDATED', 'LASTMODIFIED'
    ]
    modified = find_timestamp_in_row(row, modification_fields)
    if modified is not None:
        return modified
    
    # Fallback to creation timestamp
    return get_created_timestamp(row)

def process_table(
    table_config: Dict[str, Any],
    table_idx: int,
    total_tables: int,
    output_dir: Path
) -> Dict[str, Any]:
    """
    Process a single table sequentially.
    Returns dict with results.
    """
    schema = table_config['schema']
    table_name = table_config['name']
    row_count = table_config.get('row_count', 0)
    full_table_name = f"{schema}.{table_name}"
    
    result = {
        'schema': schema,
        'table_name': table_name,
        'full_table_name': full_table_name,
        'success': False,
        'rows_processed': 0,
        'responses_generated': 0,
        'sql_statements': [],
        'output_file': None,
        'error': None
    }
    
    # Log prominently BEFORE starting
    print(flush=True)
    print("=" * 70, flush=True)
    print(f">>> STARTING TABLE [{table_idx}/{total_tables}]: {full_table_name}", flush=True)
    print("=" * 70, flush=True)
    log(f"Table: {full_table_name}")
    log(f"Expected rows: {row_count:,}")
    
    table_start = datetime.now()
    
    try:
        # Fetch clinical data
        log(f"FETCH: Querying source database for {full_table_name}...")
        fetch_start = datetime.now()
        rows = fetch_clinical_data(schema, table_name)
        fetch_duration = (datetime.now() - fetch_start).total_seconds()
        log(f"FETCH: ✓ Got {len(rows):,} rows in {fetch_duration:.1f}s")
        
        if not rows:
            log(f"SKIP: No data found in {full_table_name}", "WARN")
            return result
        
        # Generate SQL
        log(f"GENERATE: Creating questionnaire responses for {full_table_name}...")
        generate_start = datetime.now()
        sql_statements = generate_questionnaire_response_sql(
            schema, table_name, rows, table_config
        )
        generate_duration = (datetime.now() - generate_start).total_seconds()
        
        if sql_statements:
            # Write to separate output file (without schema prefix for merged data)
            output_filename = f"{table_name.lower()}.sql"
            output_file = output_dir / output_filename
            
            # Append to existing file if it exists (for merged SSMMEMR+SSMMHOS data)
            write_sql_output(sql_statements, output_file, full_table_name, append=True)
            
            result['success'] = True
            result['rows_processed'] = len(rows)
            result['responses_generated'] = len(sql_statements)
            result['sql_statements'] = sql_statements
            result['output_file'] = output_filename
            
            table_duration = (datetime.now() - table_start).total_seconds()
            log(f"GENERATE: ✓ Created {len(sql_statements):,} responses in {generate_duration:.1f}s")
            log(f"OUTPUT: ✓ Written to {output_filename}")
            log(f"COMPLETE: ✓ {full_table_name} done in {table_duration:.1f}s")
        else:
            log(f"SKIP: No responses generated for {full_table_name}", "WARN")
    
    except Exception as e:
        result['error'] = str(e)
        log(f"ERROR: Failed processing {full_table_name}: {e}", "ERROR")
        import traceback
        traceback.print_exc()
    
    print(f"<<< FINISHED TABLE [{table_idx}/{total_tables}]: {full_table_name}", flush=True)
    print("-" * 70, flush=True)
    
    return result

def generate_questionnaire_response_sql(
    schema: str,
    table_name: str,
    rows: List[Dict[str, Any]],
    table_config: Dict[str, Any]
) -> List[str]:
    """Generate SQL INSERT statements for questionnaire responses."""
    sql_statements = []
    full_table_name = f"{schema}.{table_name}"
    
    if not rows:
        return sql_statements
    
    # Get questionnaire slug and ID (numerical) - WITHOUT schema prefix
    slug = get_questionnaire_slug(table_name)
    questionnaire_id = get_questionnaire_id_from_slug(slug)
    
    if questionnaire_id is None:
        log(f"  ⚠ Questionnaire not found for slug '{slug}', skipping...", "WARN")
        return sql_statements
    
    log(f"  Questionnaire: slug='{slug}', id={questionnaire_id}")
    log(f"  Schema: {schema} (for deduplication tracking)")
    
    # Get encounter linking strategy
    encounter_linking = table_config.get('encounter_linking', {})
    strategy = encounter_linking.get('strategy', 'date_based')
    date_column = encounter_linking.get('date_column')
    
    log(f"  Encounter linking: strategy={strategy}, date_column={date_column}")
    
    # Get identifier columns
    identifier_cols = get_identifier_columns(list(rows[0].keys()) if rows else [])
    
    total_rows = len(rows)
    responses_generated = 0
    encounters_linked = 0
    patient_level_only = 0
    skipped_no_patient = 0
    skipped_duplicates = 0
    last_progress_log = datetime.now()
    
    log(f"  Processing {total_rows:,} rows...")
    
    for row_idx, row in enumerate(rows):
        # Check for duplicate business key (deduplication)
        business_key = get_business_key(table_name, row)
        if business_key:
            if business_key in deduplication_tracker.get(table_name, set()):
                skipped_duplicates += 1
                continue
            # Mark as processed
            deduplication_tracker.setdefault(table_name, set()).add(business_key)
        
        # Continue with normal processing
        # Log progress every 5000 rows or every 30 seconds
        current_time = datetime.now()
        time_since_last_log = (current_time - last_progress_log).total_seconds()
        if (row_idx + 1) % 5000 == 0 or time_since_last_log >= 30:
            progress_pct = ((row_idx + 1) / total_rows) * 100
            log(f"  Progress: {row_idx + 1:,}/{total_rows:,} ({progress_pct:.1f}%) - {responses_generated:,} responses")
            last_progress_log = current_time
        
        # Extract OP_NO (may have decimals)
        op_no = None
        for col in ['OP_NO', 'op_no', 'OPNO', 'opno']:
            if col in row and row[col] is not None:
                try:
                    op_no = float(row[col])
                    break
                except (ValueError, TypeError):
                    pass
        
        if op_no is None:
            skipped_no_patient += 1
            continue  # Skip if no patient identifier
        
        # patient_id = OP_NO * 100 (to handle decimal OP_NO)
        patient_id = get_patient_id_from_op_no(op_no)
        
        # subject_id is ALWAYS the patient's external_id (not encounter)
        patient_external_id = get_patient_external_id(patient_id)
        subject_id = patient_external_id
        
        # Determine encounter_id (numerical)
        encounter_id = None
        
        # Priority 1: Direct OP_REGNO link
        if strategy == 'direct_op_regno':
            op_regno = row.get('OP_REGNO') or row.get('op_regno') or row.get('OPREGNO') or row.get('opregno')
            if op_regno:
                try:
                    op_regno_int = int(float(op_regno))
                    # Check if encounter exists
                    if check_encounter_exists(op_regno_int):
                        encounter_id = op_regno_int
                        encounters_linked += 1
                except (ValueError, TypeError):
                    pass
            
            # Fallback to date-based if OP_REGNO not found
            if encounter_id is None and date_column and date_column in row:
                clinical_date = row[date_column]
                encounter_id = find_encounter_id_by_patient_and_date(op_no, clinical_date)
                if encounter_id:
                    encounters_linked += 1
        
        # Priority 2: Date-based matching
        elif strategy == 'date_based':
            if date_column and date_column in row:
                clinical_date = row[date_column]
                encounter_id = find_encounter_id_by_patient_and_date(op_no, clinical_date)
                if encounter_id:
                    encounters_linked += 1
        
        # Priority 3: Needs analysis - skip for now
        elif strategy == 'needs_analysis':
            continue
        
        # Track if patient-level only (no encounter linked)
        if encounter_id is None:
            patient_level_only += 1
        
        # Build responses from row data
        responses = []
        source_fields = {}
        
        for col, value in row.items():
            # Track source fields for migration_meta
            source_fields[col] = col
            
            if col in identifier_cols:
                continue
            
            if value is not None and str(value).strip():
                # Generate question_id using same method as questionnaire (no schema prefix)
                question_id = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{table_name}.{col.lower()}"))
                responses.append({
                    'question_id': question_id,
                    'link_id': col.lower(),
                    'value': str(value)
                })
        
        if not responses:
            continue  # Skip empty responses
        
        # Get the primary key (ROWID) from source
        rowid = row.get('ROWID') or row.get('rowid') or str(uuid.uuid4())
        
        # Generate external_id for this response
        external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'questionnaire-response-{schema}-{table_name}-{rowid}')
        
        # Get timestamps from source data
        created_timestamp = get_created_timestamp(row)
        modified_timestamp = get_modified_timestamp(row)
        
        # Format timestamps for SQL
        created_date_sql = sql_format_value(created_timestamp, 'datetime') if created_timestamp else 'NOW()'
        modified_date_sql = sql_format_value(modified_timestamp, 'datetime') if modified_timestamp else 'NOW()'
        
        # Build migration_meta with source primary key
        migration_meta = {
            'source_table': full_table_name,
            'source_primary_key': str(rowid),
            'source_fields': source_fields
        }
        
        # Add timestamp mapping to meta if custom timestamps were used
        if created_timestamp or modified_timestamp:
            migration_meta['timestamp_mapping'] = {}
            if created_timestamp:
                # Find which field was used for created_date
                for field_name in ['CREATE_DATE', 'CREATED_DATE', 'CREATEDATE', 'CREATION_DATE', 
                                  'INSERT_DATE', 'INSERTED_DATE', 'REG_DATE', 'REGISTRATION_DATE']:
                    if field_name in [k.upper() for k in row.keys()]:
                        migration_meta['timestamp_mapping']['created_date'] = field_name
                        break
            if modified_timestamp:
                # Find which field was used for modified_date
                for field_name in ['UPDATE_DATE', 'UPDATED_DATE', 'UPDATEDATE', 'MODIFICATION_DATE',
                                  'MODIFY_DATE', 'MODIFIED_DATE']:
                    if field_name in [k.upper() for k in row.keys()]:
                        migration_meta['timestamp_mapping']['modified_date'] = field_name
                        break
        
        meta = {
            'migration_meta': migration_meta
        }
        
        # Build SQL with numerical IDs
        encounter_id_sql = 'NULL' if encounter_id is None else str(encounter_id)
        
        sql = f"""INSERT INTO emr_questionnaireresponse (
    external_id, questionnaire_id, subject_id, responses, structured_responses,
    structured_response_type, patient_id, encounter_id, form_submission_id,
    history, meta, created_date, modified_date, deleted, created_by_id, updated_by_id
) VALUES (
    {sql_format_value(external_id, 'uuid')},
    {questionnaire_id},
    {sql_format_value(subject_id, 'uuid')},
    {sql_format_value(responses, 'json')},
    '{{}}'::jsonb,
    NULL,
    {patient_id},
    {encounter_id_sql},
    NULL,
    '{{}}'::jsonb,
    {sql_format_value(meta, 'json')}::jsonb,
    {created_date_sql},
    {modified_date_sql},
    FALSE,
    {MIGRATION_USER_ID},
    {MIGRATION_USER_ID}
);
"""
        sql_statements.append(sql)
        responses_generated += 1
    
    # Final statistics
    log(f"  Stats: {responses_generated:,} responses generated")
    log(f"         {skipped_duplicates:,} skipped as duplicates")
    log(f"         {encounters_linked:,} linked to encounters")
    log(f"         {patient_level_only:,} patient-level only (no encounter)")
    log(f"         {skipped_no_patient:,} skipped (no patient identifier)")
    
    return sql_statements

def write_sql_output(sql_statements: List[str], output_file: Path, source_table: str, append: bool = False):
    """Write SQL statements to file (append if merging schemas)."""
    output_file.parent.mkdir(parents=True, exist_ok=True)
    
    mode = 'a' if append and output_file.exists() else 'w'
    
    with open(output_file, mode) as f:
        if mode == 'w':
            # Write header only for new files
            f.write(f"-- Questionnaire Responses Migration SQL\n")
            f.write(f"-- Combined from SSMMEMR and SSMMHOS schemas (deduplicated)\n")
            f.write(f"-- Generated: {datetime.now().isoformat()}\n")
            f.write("-- \n")
            f.write("-- This file contains SQL INSERT statements for direct import to PostgreSQL\n")
            f.write("-- All relations use numerical IDs (not UUIDs)\n")
            f.write("-- UUIDs are only used for external_id fields\n")
            f.write("-- SSMMEMR data takes priority over SSMMHOS for duplicates\n")
            f.write("-- \n\n")
        else:
            # Add separator for appended data
            f.write(f"\n-- Additional data from {source_table}\n")
            f.write(f"-- Appended: {datetime.now().isoformat()}\n\n")
        
        for sql in sql_statements:
            f.write(sql)
            f.write("\n")

def main():
    """Main migration process."""
    migration_dir = Path(__file__).parent
    output_dir = migration_dir / "output"
    
    print("=" * 70, flush=True)
    print("QUESTIONNAIRE RESPONSES MIGRATION", flush=True)
    print("=" * 70, flush=True)
    log("Migration started")
    log(f"Migration User ID: {MIGRATION_USER_ID}")
    print("", flush=True)
    print("Key Design Decisions:", flush=True)
    print("  - All relations use numerical IDs (patient_id=OP_NO*100, encounter_id=OP_REGNO)", flush=True)
    print("  - UUIDs only for external_id fields", flush=True)
    print("  - subject_id is always patient's external_id", flush=True)
    print("  - Timestamps taken from source data (not NOW())", flush=True)
    print(f"  - created_by_id/updated_by_id = {MIGRATION_USER_ID} (from MIGRATION_USER_ID env var)", flush=True)
    print("  - Sequential processing (no multi-threading)", flush=True)
    print("  - Separate output file per source table", flush=True)
    print("", flush=True)
    
    # Load specifications
    print("-" * 70, flush=True)
    log("STEP 1: Loading specifications...")
    print("-" * 70, flush=True)
    try:
        output_spec = load_yaml(migration_dir / 'output.yml')
        source_meta = load_yaml(migration_dir / 'source_meta.yml')
        log("✓ Specifications loaded")
    except Exception as e:
        log(f"✗ Error loading specifications: {e}", "ERROR")
        import traceback
        traceback.print_exc()
        return 1
    
    # Get target database connection
    print("-" * 70, flush=True)
    log("STEP 2: Connecting to target database...")
    print("-" * 70, flush=True)
    try:
        target_conn = get_target_db_connection()
        log("✓ Connected to target database")
    except Exception as e:
        log(f"✗ Error connecting to target database: {e}", "ERROR")
        import traceback
        traceback.print_exc()
        return 1
    
    # Ensure schema exists
    print("-" * 70, flush=True)
    log("STEP 3: Ensuring target schema exists...")
    print("-" * 70, flush=True)
    try:
        schema_file = migration_dir / 'target_schema.sql'
        if schema_file.exists():
            ensure_schema(schema_file, target_conn)
            log("✓ Target schema verified/created")
        else:
            log("⚠ No target_schema.sql found, assuming schema exists", "WARN")
    except Exception as e:
        log(f"✗ Error ensuring schema: {e}", "ERROR")
        import traceback
        traceback.print_exc()
        return 1
    
    # Clear output directory
    print("-" * 70, flush=True)
    log("STEP 4: Preparing output directory...")
    print("-" * 70, flush=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    # Remove old SQL files
    for old_file in output_dir.glob("*.sql"):
        old_file.unlink()
        log(f"  Removed old file: {old_file.name}")
    log("✓ Output directory ready")
    
    # Process each clinical data table sequentially
    print("-" * 70, flush=True)
    log("STEP 5: Processing clinical data tables (sequential)...")
    print("-" * 70, flush=True)
    clinical_tables = source_meta.get('source', {}).get('clinical_data_tables', [])
    log(f"Found {len(clinical_tables)} tables to process")
    
    # Sort tables: Group by name, process SSMMEMR before SSMMHOS for deduplication
    log("Sorting tables to process SSMMEMR before SSMMHOS...")
    tables_by_name = {}
    for table_config in clinical_tables:
        name = table_config['name']
        tables_by_name.setdefault(name, []).append(table_config)
    
    # Sort each group: SSMMEMR (0) before SSMMHOS (1)
    for name, configs in tables_by_name.items():
        configs.sort(key=lambda c: 0 if c['schema'] == 'SSMMEMR' else 1)
    
    # Flatten back to list, sorted by table name
    sorted_tables = []
    for name in sorted(tables_by_name.keys()):
        sorted_tables.extend(tables_by_name[name])
    
    log(f"Processing order established: {len(sorted_tables)} tables")
    
    total_rows_processed = 0
    total_responses_generated = 0
    total_duplicates_skipped = 0
    successful_tables = []
    failed_tables = []
    output_files = set()  # Use set to avoid duplicate file names
    
    migration_start = datetime.now()
    
    for idx, table_config in enumerate(sorted_tables, 1):
        result = process_table(table_config, idx, len(sorted_tables), output_dir)
        
        if result['success']:
            total_rows_processed += result['rows_processed']
            total_responses_generated += result['responses_generated']
            successful_tables.append(result['full_table_name'])
            if result['output_file']:
                output_files.add(result['output_file'])  # Add to set
        else:
            failed_tables.append(result['full_table_name'])
    
    migration_duration = (datetime.now() - migration_start).total_seconds()
    
    # Calculate total duplicates skipped
    total_duplicates_skipped = sum(len(v) for v in deduplication_tracker.values())
    
    # Summary
    print("", flush=True)
    print("=" * 70, flush=True)
    print("MIGRATION SUMMARY", flush=True)
    print("=" * 70, flush=True)
    log(f"Duration: {migration_duration:.1f}s")
    log(f"Tables processed: {len(successful_tables)} successful, {len(failed_tables)} failed")
    log(f"Total rows: {total_rows_processed:,}")
    log(f"Total responses: {total_responses_generated:,}")
    log(f"Duplicates skipped: {total_duplicates_skipped:,}")
    log(f"Output files: {len(output_files)} (merged from both schemas)")
    
    if output_files:
        print("\nOutput files generated:", flush=True)
        for f in sorted(output_files):
            print(f"  - {f}", flush=True)
    
    if failed_tables:
        print("\nFailed tables:", flush=True)
        for t in failed_tables:
            print(f"  - {t}", flush=True)
    
    print("", flush=True)
    print("=" * 70, flush=True)
    log("Migration completed!")
    print("=" * 70, flush=True)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
