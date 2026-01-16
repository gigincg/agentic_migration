#!/usr/bin/env python3
"""
Generate Questionnaire Configuration SQL

This script:
1. Queries source database to get column metadata for each clinical data table
2. Identifies identifier columns (OP_NO, OP_REGNO, date columns, etc.)
3. Creates questions from the remaining columns
4. Determines subject_type based on encounter linking strategy
5. Generates SQL INSERT statements for all questionnaires
"""

import os
import sys
import json
import yaml
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional, Set

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from core.db_query import execute_query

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
    """Format a value for SQL insertion."""
    if value is None:
        return 'NULL'
    
    if field_type == 'uuid':
        if isinstance(value, uuid.UUID):
            return f"'{str(value)}'"
        return f"'{str(uuid.uuid4())}'"
    elif field_type == 'json':
        if isinstance(value, (dict, list)):
            return sql_escape_string(json.dumps(value))
        return sql_escape_string(str(value))
    else:
        return sql_escape_string(str(value))

def get_identifier_columns(columns: List[str], date_columns: List[str] = None) -> Set[str]:
    """Identify columns that are identifiers (not clinical data)."""
    identifier_patterns = [
        'OP_NO', 'OPNO', 'OPREGNO', 'OP_REGNO',
        'INREGNO', 'IN_REGNO', 'ADMIT_NO', 'ADMITNO',
        'VISITID', 'VISIT_ID', 'ROWID',
        'APPOINTMENT_SEQ', 'APPOINTMENT_ID',
        'DISCHARGE1NO', 'DISCHARGE3NO',
        'IP_NO', 'IPNO'
    ]
    
    identifier_cols = set()
    for col in columns:
        col_upper = col.upper()
        # Check for identifier patterns
        if any(pattern in col_upper for pattern in identifier_patterns):
            identifier_cols.add(col)
        # Check for date columns used for linking
        if date_columns:
            if col_upper in [dc.upper() for dc in date_columns]:
                identifier_cols.add(col)
    
    return identifier_cols

def get_table_columns(schema: str, table_name: str) -> List[Dict[str, Any]]:
    """Get column metadata from source database."""
    query = f"""
        SELECT 
            column_name,
            data_type,
            data_length,
            nullable
        FROM all_tab_columns
        WHERE owner = '{schema}'
          AND table_name = '{table_name}'
        ORDER BY column_id
    """
    
    result = execute_query(query)
    
    if not result or 'rows' not in result:
        return []
    
    columns = []
    
    # Rows are returned as dictionaries by execute_query
    for row in result['rows']:
        col_dict = {
            'column_name': row.get('COLUMN_NAME') or row.get('column_name'),
            'data_type': row.get('DATA_TYPE') or row.get('data_type'),
            'data_length': row.get('DATA_LENGTH') or row.get('data_length'),
            'nullable': row.get('NULLABLE') or row.get('nullable')
        }
        columns.append(col_dict)
    
    return columns

def determine_question_type(data_type: str, data_length: Optional[int] = None) -> str:
    """Determine question type from Oracle data type."""
    data_type_upper = (data_type or '').upper()
    
    if 'NUMBER' in data_type_upper or 'INTEGER' in data_type_upper:
        return 'number'
    elif 'DATE' in data_type_upper or 'TIMESTAMP' in data_type_upper:
        return 'date'
    elif 'CHAR' in data_type_upper or 'VARCHAR' in data_type_upper:
        if data_length and data_length == 1:
            return 'boolean'  # Likely Y/N flag
        return 'text'
    elif 'CLOB' in data_type_upper or 'BLOB' in data_type_upper:
        return 'text'
    else:
        return 'text'  # Default to text

def generate_questionnaire(
    schema: str,
    table_name: str,
    table_config: Dict[str, Any],
    columns: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Generate questionnaire data for a table."""
    # Generate external_id (without schema prefix - merged data)
    external_id = uuid.uuid5(uuid.NAMESPACE_OID, f'questionnaire-{table_name}')
    
    # Generate slug (without schema prefix - merged data)
    slug = f"{table_name.lower()}".replace('_', '-')
    
    # Generate title
    title = f"{table_name.replace('_', ' ').title()}"
    
    # Generate description
    description = table_config.get('description', f"Clinical data from {table_name} (merged from SSMMEMR and SSMMHOS)")
    
    # Determine subject_type based on encounter linking strategy
    encounter_linking = table_config.get('encounter_linking', {})
    strategy = encounter_linking.get('strategy', 'date_based')
    
    if strategy in ('direct_op_regno', 'date_based'):
        subject_type = 'encounter'
    else:
        subject_type = 'patient'
    
    # Get date columns for identifier exclusion
    date_column = encounter_linking.get('date_column')
    date_columns = [date_column] if date_column else []
    
    # Get column names
    column_names = [col['column_name'] for col in columns]
    
    # Identify identifier columns
    identifier_cols = get_identifier_columns(column_names, date_columns)
    
    # Create questions from non-identifier columns
    questions = []
    for col in columns:
        col_name = col['column_name']
        
        if col_name in identifier_cols:
            continue  # Skip identifier columns
        
        # Generate question ID (must match generation in process.py)
        # No schema prefix - merged data from both schemas
        question_id = uuid.uuid5(uuid.NAMESPACE_DNS, f"{table_name}.{col_name.lower()}")
        
        # Determine question type
        question_type = determine_question_type(
            col.get('data_type'),
            col.get('data_length')
        )
        
        # Create question
        question = {
            'id': str(question_id),
            'link_id': col_name.lower(),
            'text': col_name.replace('_', ' ').title(),
            'type': question_type,
            'required': False
        }
        
        questions.append(question)
    
    return {
        'external_id': external_id,
        'slug': slug,
        'title': title,
        'description': description,
        'subject_type': subject_type,
        'questions': questions,
        'schema': schema,
        'table_name': table_name
    }

def generate_questionnaire_sql(questionnaire: Dict[str, Any]) -> str:
    """Generate SQL INSERT statement for a questionnaire."""
    external_id = questionnaire['external_id']
    slug = questionnaire['slug']
    title = questionnaire['title']
    description = questionnaire['description']
    subject_type = questionnaire['subject_type']
    questions = questionnaire['questions']
    
    sql = f"""
INSERT INTO emr_questionnaire (
    external_id,
    version,
    slug,
    title,
    description,
    subject_type,
    status,
    questions,
    styling_metadata,
    organization_cache,
    internal_organization_cache,
    tags,
    history,
    meta,
    created_date,
    modified_date,
    deleted
) VALUES (
    {sql_format_value(external_id, 'uuid')},
    '1.0',
    {sql_format_value(slug, 'string')},
    {sql_format_value(title, 'string')},
    {sql_format_value(description, 'string')},
    {sql_format_value(subject_type, 'string')},
    'active',
    {sql_format_value(questions, 'json')}::jsonb,
    '{{}}'::jsonb,
    '{{}}'::integer[],
    '{{}}'::integer[],
    '{{}}'::integer[],
    '{{}}'::jsonb,
    '{{}}'::jsonb,
    NOW(),
    NOW(),
    FALSE
);
"""
    return sql

def main():
    """Main generation process."""
    config_dir = Path(__file__).parent
    output_dir = config_dir / "output"
    migration_dir = project_root / "migrations" / "questionnaire_responses"
    
    print("=" * 60)
    print("Questionnaire Configuration Generation")
    print("=" * 60)
    
    # Load source metadata
    print("\n[1] Loading source metadata...")
    try:
        source_meta = load_yaml(migration_dir / 'source_meta.yml')
        print("✓ Source metadata loaded")
    except Exception as e:
        print(f"✗ Error loading source metadata: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Get clinical data tables
    clinical_tables = source_meta.get('source', {}).get('clinical_data_tables', [])
    print(f"  Found {len(clinical_tables)} clinical data tables")
    
    # Group tables by name (for merged schemas)
    print("\n[2] Grouping tables and preparing for generation...")
    tables_by_name = {}
    for table_config in clinical_tables:
        name = table_config['name']
        if name not in tables_by_name:
            tables_by_name[name] = table_config  # Use first occurrence (SSMMEMR priority)
    
    print(f"  Found {len(tables_by_name)} unique tables (deduplicated from {len(clinical_tables)} entries)")
    
    # Generate questionnaires (one per unique table name)
    print("\n[3] Generating questionnaires...")
    questionnaires = []
    sql_statements = []
    
    for table_name, table_config in tables_by_name.items():
        schema = table_config['schema']
        
        print(f"  Processing {table_name} (using {schema} as base)...")
        
        try:
            # Get table columns from the base schema
            columns = get_table_columns(schema, table_name)
            
            if not columns:
                print(f"    ⚠ No columns found, skipping...")
                continue
            
            # Generate questionnaire (without schema prefix)
            questionnaire = generate_questionnaire(schema, table_name, table_config, columns)
            
            if not questionnaire['questions']:
                print(f"    ⚠ No questions generated (all columns are identifiers), skipping...")
                continue
            
            questionnaires.append(questionnaire)
            
            # Generate SQL
            sql = generate_questionnaire_sql(questionnaire)
            sql_statements.append(sql)
            
            print(f"    ✓ Generated questionnaire with {len(questionnaire['questions'])} questions")
        
        except Exception as e:
            print(f"    ✗ Error processing {table_name}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    # Write SQL output
    print(f"\n[4] Writing SQL output...")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_file = output_dir / 'questionnaires.sql'
    
    with open(output_file, 'w') as f:
        f.write("-- Questionnaire Configuration SQL\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write("-- \n")
        f.write("-- This file contains INSERT statements for all Questionnaire records\n")
        f.write("-- Each questionnaire represents a clinical data table from the source system\n")
        f.write("-- \n")
        f.write(f"-- Total Questionnaires: {len(questionnaires)}\n")
        f.write("-- \n\n")
        
        for sql in sql_statements:
            f.write(sql)
            f.write("\n")
    
    print(f"✓ SQL written to {output_file}")
    print(f"  Total questionnaires: {len(questionnaires)}")
    
    print("\n" + "=" * 60)
    print("Questionnaire generation completed!")
    print("=" * 60)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())

