"""
Schema validation utility for migrated data.

This module validates that migrated data conforms to the target database schema
by querying the actual database structure.
"""

from typing import Any, Dict, List, Optional
from .target_db import execute_target_query, get_target_db_type


def validate_table_exists(table_name: str) -> Dict[str, Any]:
    """
    Validate that a table exists in the target database.
    
    Args:
        table_name: Name of the table to check
        
    Returns:
        dict with 'exists' (bool) and 'error' (if any)
    """
    db_type = get_target_db_type()
    
    if db_type == "postgresql":
        query = """
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = %s
            )
        """
        result = execute_target_query(query, (table_name,))
    elif db_type == "mysql":
        query = """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables 
                WHERE table_schema = DATABASE() 
                AND table_name = %s
            ) AS table_exists
        """
        result = execute_target_query(query, (table_name,))
    elif db_type == "sqlite":
        query = """
            SELECT EXISTS (
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name=?
            ) AS table_exists
        """
        result = execute_target_query(query, (table_name,))
    else:
        return {"exists": False, "error": f"Unsupported database type: {db_type}"}
    
    if result["error"]:
        return {"exists": False, "error": result["error"]}
    
    if result["rows"]:
        exists = result["rows"][0].get("exists") or result["rows"][0].get("table_exists", False)
        return {"exists": bool(exists), "error": None}
    
    return {"exists": False, "error": "Could not determine table existence"}


def validate_column_exists(table_name: str, column_name: str) -> Dict[str, Any]:
    """
    Validate that a column exists in the target table.
    
    Args:
        table_name: Name of the table
        column_name: Name of the column
        
    Returns:
        dict with 'exists' (bool) and 'error' (if any)
    """
    db_type = get_target_db_type()
    
    if db_type == "postgresql":
        query = """
            SELECT EXISTS (
                SELECT FROM information_schema.columns 
                WHERE table_schema = 'public' 
                AND table_name = %s 
                AND column_name = %s
            )
        """
        result = execute_target_query(query, (table_name, column_name))
    elif db_type == "mysql":
        query = """
            SELECT EXISTS (
                SELECT 1 FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = %s 
                AND column_name = %s
            ) AS column_exists
        """
        result = execute_target_query(query, (table_name, column_name))
    elif db_type == "sqlite":
        query = """
            SELECT EXISTS (
                SELECT name FROM pragma_table_info(?) 
                WHERE name = ?
            ) AS column_exists
        """
        result = execute_target_query(query, (table_name, column_name))
    else:
        return {"exists": False, "error": f"Unsupported database type: {db_type}"}
    
    if result["error"]:
        return {"exists": False, "error": result["error"]}
    
    if result["rows"]:
        exists = result["rows"][0].get("exists") or result["rows"][0].get("column_exists", False)
        return {"exists": bool(exists), "error": None}
    
    return {"exists": False, "error": "Could not determine column existence"}


def validate_column_type(table_name: str, column_name: str, expected_type: str) -> Dict[str, Any]:
    """
    Validate that a column has the expected data type.
    
    Note: Type matching is approximate as different databases use different type names.
    
    Args:
        table_name: Name of the table
        column_name: Name of the column
        expected_type: Expected data type (e.g., 'integer', 'varchar', 'text')
        
    Returns:
        dict with 'matches' (bool), 'actual_type' (str), and 'error' (if any)
    """
    db_type = get_target_db_type()
    
    if db_type == "postgresql":
        query = """
            SELECT data_type, character_maximum_length 
            FROM information_schema.columns 
            WHERE table_schema = 'public' 
            AND table_name = %s 
            AND column_name = %s
        """
        result = execute_target_query(query, (table_name, column_name))
    elif db_type == "mysql":
        query = """
            SELECT data_type, character_maximum_length 
            FROM information_schema.columns 
            WHERE table_schema = DATABASE() 
            AND table_name = %s 
            AND column_name = %s
        """
        result = execute_target_query(query, (table_name, column_name))
    elif db_type == "sqlite":
        query = """
            SELECT type, NULL as character_maximum_length 
            FROM pragma_table_info(?) 
            WHERE name = ?
        """
        result = execute_target_query(query, (table_name, column_name))
    else:
        return {"matches": False, "actual_type": None, "error": f"Unsupported database type: {db_type}"}
    
    if result["error"]:
        return {"matches": False, "actual_type": None, "error": result["error"]}
    
    if not result["rows"]:
        return {"matches": False, "actual_type": None, "error": "Column not found"}
    
    row = result["rows"][0]
    actual_type = row.get("data_type") or row.get("type", "").lower()
    
    # Normalize type names for comparison
    type_mapping = {
        "integer": ["int", "integer", "int4", "int8", "bigint", "smallint"],
        "varchar": ["varchar", "character varying", "text"],
        "text": ["text", "clob", "longtext", "mediumtext"],
        "boolean": ["boolean", "bool", "tinyint"],
        "timestamp": ["timestamp", "datetime", "timestamp without time zone"],
        "date": ["date"],
        "numeric": ["numeric", "decimal", "float", "double", "real"],
        "uuid": ["uuid", "char", "varchar"],
    }
    
    expected_normalized = expected_type.lower()
    matches = False
    
    for key, aliases in type_mapping.items():
        if expected_normalized in aliases or expected_normalized == key:
            if actual_type in aliases or actual_type.startswith(key):
                matches = True
                break
    
    return {
        "matches": matches,
        "actual_type": actual_type,
        "error": None
    }


def validate_nullable_constraint(table_name: str, column_name: str, expected_nullable: bool) -> Dict[str, Any]:
    """
    Validate that a column's nullable constraint matches expectations.
    
    Args:
        table_name: Name of the table
        column_name: Name of the column
        expected_nullable: Expected nullable status (True = nullable, False = NOT NULL)
        
    Returns:
        dict with 'matches' (bool) and 'error' (if any)
    """
    db_type = get_target_db_type()
    
    if db_type == "postgresql":
        query = """
            SELECT is_nullable 
            FROM information_schema.columns 
            WHERE table_schema = 'public' 
            AND table_name = %s 
            AND column_name = %s
        """
        result = execute_target_query(query, (table_name, column_name))
    elif db_type == "mysql":
        query = """
            SELECT is_nullable 
            FROM information_schema.columns 
            WHERE table_schema = DATABASE() 
            AND table_name = %s 
            AND column_name = %s
        """
        result = execute_target_query(query, (table_name, column_name))
    elif db_type == "sqlite":
        query = """
            SELECT "notnull" = 0 AS is_nullable 
            FROM pragma_table_info(?) 
            WHERE name = ?
        """
        result = execute_target_query(query, (table_name, column_name))
    else:
        return {"matches": False, "error": f"Unsupported database type: {db_type}"}
    
    if result["error"]:
        return {"matches": False, "error": result["error"]}
    
    if not result["rows"]:
        return {"matches": False, "error": "Column not found"}
    
    actual_nullable = result["rows"][0].get("is_nullable", "").upper() == "YES"
    if db_type == "sqlite":
        actual_nullable = result["rows"][0].get("is_nullable", False)
    
    matches = actual_nullable == expected_nullable
    
    return {
        "matches": matches,
        "actual_nullable": actual_nullable,
        "error": None
    }


def get_table_schema(table_name: str) -> Dict[str, Any]:
    """
    Get the schema information for a table from the target database.
    
    Args:
        table_name: Name of the table
        
    Returns:
        dict with 'columns' (list of column info) and 'error' (if any)
    """
    db_type = get_target_db_type()
    
    try:
        if db_type == "postgresql":
            query = """
                SELECT 
                    column_name,
                    data_type,
                    character_maximum_length,
                    is_nullable,
                    column_default
                FROM information_schema.columns 
                WHERE table_schema = 'public' 
                AND table_name = %s
                ORDER BY ordinal_position
            """
            result = execute_target_query(query, (table_name,))
        elif db_type == "mysql":
            query = """
                SELECT 
                    column_name,
                    data_type,
                    character_maximum_length,
                    is_nullable,
                    column_default
                FROM information_schema.columns 
                WHERE table_schema = DATABASE() 
                AND table_name = %s
                ORDER BY ordinal_position
            """
            result = execute_target_query(query, (table_name,))
        elif db_type == "sqlite":
            query = """
                SELECT 
                    name as column_name,
                    type as data_type,
                    NULL as character_maximum_length,
                    "notnull" = 0 AS is_nullable,
                    dflt_value as column_default
                FROM pragma_table_info(?)
                ORDER BY cid
            """
            result = execute_target_query(query, (table_name,))
        else:
            return {"columns": [], "error": f"Unsupported database type: {db_type}"}
        
        if result["error"]:
            return {"columns": [], "error": result["error"]}
        
        return {
            "columns": result["rows"],
            "error": None
        }
    except Exception as e:
        return {"columns": [], "error": str(e)}


def list_tables() -> Dict[str, Any]:
    """
    List all tables in the target database.
    
    Returns:
        dict with 'tables' (list of table names) and 'error' (if any)
    """
    db_type = get_target_db_type()
    
    try:
        if db_type == "postgresql":
            query = """
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """
        elif db_type == "mysql":
            query = """
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = DATABASE() 
                AND table_type = 'BASE TABLE'
                ORDER BY table_name
            """
        elif db_type == "sqlite":
            query = """
                SELECT name as table_name 
                FROM sqlite_master 
                WHERE type='table' 
                ORDER BY name
            """
        else:
            return {"tables": [], "error": f"Unsupported database type: {db_type}"}
        
        result = execute_target_query(query)
        
        if result["error"]:
            return {"tables": [], "error": result["error"]}
        
        tables = [row.get("table_name") or row.get("name") for row in result["rows"]]
        
        return {
            "tables": tables,
            "error": None
        }
    except Exception as e:
        return {"tables": [], "error": str(e)}

