"""
Target database connection utility for migration testing.

This module provides a common interface for connecting to the target test database
to validate migrated data and test constraints.
"""

import os
from pathlib import Path
from typing import Any, Optional, List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Target database connection (lazy initialization)
_target_db_connection = None


def get_target_db_connection():
    """
    Initialize and return a connection to the target test database.
    
    Reads TARGET_DB_TYPE from .env and corresponding configuration variables.
    
    Returns:
        Database connection object
        
    Raises:
        ValueError: If TARGET_DB_TYPE is not set or configuration is missing
    """
    global _target_db_connection
    
    if _target_db_connection is not None:
        try:
            # Try to verify connection is alive
            if hasattr(_target_db_connection, 'ping'):
                _target_db_connection.ping()
            return _target_db_connection
        except:
            _target_db_connection = None
    
    target_db_type = os.getenv("TARGET_DB_TYPE", "").lower()
    
    if not target_db_type:
        raise ValueError("TARGET_DB_TYPE not set in .env file")
    
    if target_db_type == "postgresql":
        import psycopg2
        host = os.getenv("TARGET_POSTGRES_HOST", "localhost")
        port = os.getenv("TARGET_POSTGRES_PORT", "5432")
        dbname = os.getenv("TARGET_POSTGRES_DB")
        user = os.getenv("TARGET_POSTGRES_USER")
        password = os.getenv("TARGET_POSTGRES_PASSWORD")
        
        if not all([dbname, user, password]):
            raise ValueError("Missing target PostgreSQL configuration in .env. Required: TARGET_POSTGRES_DB, TARGET_POSTGRES_USER, TARGET_POSTGRES_PASSWORD")
        
        _target_db_connection = psycopg2.connect(
            host=host, port=port, dbname=dbname, user=user, password=password
        )
        
    elif target_db_type == "mysql":
        import pymysql
        host = os.getenv("TARGET_MYSQL_HOST", "localhost")
        port = int(os.getenv("TARGET_MYSQL_PORT", "3306"))
        db = os.getenv("TARGET_MYSQL_DB")
        user = os.getenv("TARGET_MYSQL_USER")
        password = os.getenv("TARGET_MYSQL_PASSWORD")
        
        if not all([db, user, password]):
            raise ValueError("Missing target MySQL configuration in .env. Required: TARGET_MYSQL_DB, TARGET_MYSQL_USER, TARGET_MYSQL_PASSWORD")
        
        _target_db_connection = pymysql.connect(
            host=host, port=port, user=user, password=password, database=db
        )
        
    elif target_db_type == "sqlite":
        import sqlite3
        db_path = os.getenv("TARGET_SQLITE_PATH")
        
        if not db_path:
            raise ValueError("TARGET_SQLITE_PATH not set in .env")
        
        _target_db_connection = sqlite3.connect(db_path)
        _target_db_connection.row_factory = sqlite3.Row
        
    else:
        raise ValueError(f"Unsupported TARGET_DB_TYPE: {target_db_type}. Supported types: postgresql, mysql, sqlite")
    
    return _target_db_connection


def execute_target_query(query: str, params: Optional[tuple] = None) -> dict[str, Any]:
    """
    Execute a SQL query on the target test database and return results.
    
    Args:
        query: SQL query to execute
        params: Optional parameters for parameterized queries
        
    Returns:
        dict with 'columns', 'rows', 'row_count', and 'error' (if any)
    """
    try:
        conn = get_target_db_connection()
        cursor = conn.cursor()
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        # Fetch column names
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Fetch all rows
        rows = cursor.fetchall()
        
        # Convert rows to list of dicts
        if rows and hasattr(rows[0], '_asdict'):
            row_data = [dict(row._asdict()) for row in rows]
        elif rows and isinstance(rows[0], (dict,)):
            row_data = list(rows)
        else:
            row_data = [dict(zip(columns, row)) for row in rows]
        
        cursor.close()
        
        return {
            "columns": columns,
            "rows": row_data,
            "row_count": len(rows),
            "error": None
        }
        
    except Exception as e:
        return {
            "columns": [],
            "rows": [],
            "row_count": 0,
            "error": str(e)
        }


def execute_target_update(query: str, params: Optional[tuple] = None) -> dict[str, Any]:
    """
    Execute an UPDATE/INSERT/DELETE query on the target test database.
    
    Args:
        query: SQL query to execute
        params: Optional parameters for parameterized queries
        
    Returns:
        dict with 'row_count' (affected rows) and 'error' (if any)
    """
    conn = None
    try:
        conn = get_target_db_connection()
        cursor = conn.cursor()
        
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        
        row_count = cursor.rowcount
        conn.commit()
        cursor.close()
        
        return {
            "row_count": row_count,
            "error": None
        }
        
    except Exception as e:
        if conn:
            conn.rollback()
        return {
            "row_count": 0,
            "error": str(e)
        }


def execute_target_script(script: str) -> dict[str, Any]:
    """
    Execute a multi-statement SQL script on the target test database.
    
    Args:
        script: SQL script (may contain multiple statements)
        
    Returns:
        dict with 'success' (bool) and 'error' (if any)
    """
    conn = None
    try:
        conn = get_target_db_connection()
        cursor = conn.cursor()
        
        # Split by semicolon and execute each statement
        statements = [s.strip() for s in script.split(';') if s.strip()]
        
        for statement in statements:
            if statement:
                cursor.execute(statement)
        
        conn.commit()
        cursor.close()
        
        return {
            "success": True,
            "error": None
        }
        
    except Exception as e:
        if conn:
            conn.rollback()
        return {
            "success": False,
            "error": str(e)
        }


def get_target_db_type() -> str:
    """Get the target database type from .env."""
    return os.getenv("TARGET_DB_TYPE", "").lower()


def reset_target_connection():
    """Reset the target database connection (useful for testing)."""
    global _target_db_connection
    if _target_db_connection:
        try:
            _target_db_connection.close()
        except:
            pass
    _target_db_connection = None


def table_exists(table_name: str) -> bool:
    """
    Check if a table exists in the target database.
    
    Args:
        table_name: Name of the table to check
        
    Returns:
        True if table exists, False otherwise
    """
    db_type = get_target_db_type()
    
    try:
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
            return False
        
        if result["error"]:
            return False
        
        if result["rows"]:
            exists = result["rows"][0].get("exists") or result["rows"][0].get("table_exists", False)
            return bool(exists)
        
        return False
    except Exception:
        return False


def get_tables_from_schema(schema_sql: str) -> List[str]:
    """
    Extract table names from CREATE TABLE statements in SQL schema.
    
    Args:
        schema_sql: SQL DDL script containing CREATE TABLE statements
        
    Returns:
        List of table names found in the schema
    """
    import re
    tables = []
    
    # Pattern to match CREATE TABLE statements
    # Handles: CREATE TABLE table_name, CREATE TABLE IF NOT EXISTS table_name, etc.
    pattern = r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(?:`)?(\w+)(?:`)?'
    
    matches = re.finditer(pattern, schema_sql, re.IGNORECASE | re.MULTILINE)
    for match in matches:
        table_name = match.group(1)
        if table_name not in tables:
            tables.append(table_name)
    
    return tables


def execute_sql_file(file_path: str | Path) -> dict[str, Any]:
    """
    Read and execute a SQL file on the target database.
    
    Args:
        file_path: Path to the SQL file
        
    Returns:
        dict with 'success' (bool) and 'error' (if any)
    """
    file_path = Path(file_path)
    
    if not file_path.exists():
        return {
            "success": False,
            "error": f"SQL file not found: {file_path}"
        }
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        return execute_target_script(sql_content)
    except Exception as e:
        return {
            "success": False,
            "error": f"Error reading/executing SQL file: {str(e)}"
        }


def ensure_schema(schema_file_path: str | Path, table_names: Optional[List[str]] = None) -> dict[str, Any]:
    """
    Ensure target database schema exists by creating tables if they don't exist.
    
    This function:
    1. Checks if specified tables (or all tables from schema) exist
    2. If any tables are missing, executes the schema SQL file to create them
    
    Args:
        schema_file_path: Path to target_schema.sql file
        table_names: Optional list of table names to check. If None, extracts from schema SQL.
        
    Returns:
        dict with:
        - 'success' (bool): Whether schema was created/verified successfully
        - 'tables_created' (bool): Whether tables were created (True) or already existed (False)
        - 'tables_checked' (List[str]): List of tables that were checked
        - 'error' (str): Error message if any
    """
    schema_file_path = Path(schema_file_path)
    
    if not schema_file_path.exists():
        return {
            "success": False,
            "tables_created": False,
            "tables_checked": [],
            "error": f"Schema file not found: {schema_file_path}"
        }
    
    try:
        # Read schema SQL
        with open(schema_file_path, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
        
        # Get table names to check
        if table_names is None:
            table_names = get_tables_from_schema(schema_sql)
        
        if not table_names:
            return {
                "success": False,
                "tables_created": False,
                "tables_checked": [],
                "error": "No tables found in schema or table_names list is empty"
            }
        
        # Check which tables exist
        missing_tables = []
        for table_name in table_names:
            if not table_exists(table_name):
                missing_tables.append(table_name)
        
        # If all tables exist, we're done
        if not missing_tables:
            return {
                "success": True,
                "tables_created": False,
                "tables_checked": table_names,
                "error": None
            }
        
        # Some tables are missing, create schema
        result = execute_target_script(schema_sql)
        
        if not result["success"]:
            return {
                "success": False,
                "tables_created": False,
                "tables_checked": table_names,
                "error": f"Failed to create schema: {result['error']}"
            }
        
        # Verify tables were created
        still_missing = []
        for table_name in missing_tables:
            if not table_exists(table_name):
                still_missing.append(table_name)
        
        if still_missing:
            return {
                "success": False,
                "tables_created": True,
                "tables_checked": table_names,
                "error": f"Schema executed but tables still missing: {still_missing}"
            }
        
        return {
            "success": True,
            "tables_created": True,
            "tables_checked": table_names,
            "error": None
        }
        
    except Exception as e:
        return {
            "success": False,
            "tables_created": False,
            "tables_checked": table_names or [],
            "error": f"Error ensuring schema: {str(e)}"
        }

