"""
Core utilities for agentic data migration.

This package provides:
- Source database query utilities (db_query.py)
- Target database connection utilities (target_db.py)
- Schema validation utilities (schema_validator.py)
- Constraint validation utilities (constraint_validator.py)
"""

from .db_query import get_db_connection, execute_query
from .target_db import (
    get_target_db_connection,
    execute_target_query,
    execute_target_update,
    execute_target_script,
    get_target_db_type,
    reset_target_connection,
    table_exists,
    execute_sql_file,
    ensure_schema
)
from .schema_validator import (
    validate_table_exists,
    validate_column_exists,
    validate_column_type,
    validate_nullable_constraint,
    get_table_schema,
    list_tables
)
from .constraint_validator import (
    validate_primary_key,
    validate_foreign_key,
    validate_unique_constraint,
    validate_not_null_constraint,
    validate_all_constraints
)

__all__ = [
    # Source DB utilities
    'get_db_connection',
    'execute_query',
    # Target DB utilities
    'get_target_db_connection',
    'execute_target_query',
    'execute_target_update',
    'execute_target_script',
    'get_target_db_type',
    'reset_target_connection',
    'table_exists',
    'execute_sql_file',
    'ensure_schema',
    # Schema validation
    'validate_table_exists',
    'validate_column_exists',
    'validate_column_type',
    'validate_nullable_constraint',
    'get_table_schema',
    'list_tables',
    # Constraint validation
    'validate_primary_key',
    'validate_foreign_key',
    'validate_unique_constraint',
    'validate_not_null_constraint',
    'validate_all_constraints',
]

