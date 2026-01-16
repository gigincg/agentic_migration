"""
Shared database query utility for migration scripts.

This module provides a common interface for executing queries against
the source database, using the same connection logic as the MCP server.
"""

import os
import sys
from typing import Any, Dict, List
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database connection (lazy initialization)
_db_connection = None


def get_db_connection():
    """Initialize and return a database connection based on .env configuration."""
    global _db_connection
    
    if _db_connection is not None:
        try:
            # Try to verify connection is alive
            if hasattr(_db_connection, 'ping'):
                _db_connection.ping()
            return _db_connection
        except:
            _db_connection = None
    
    db_type = os.getenv("DB_TYPE", "").lower()
    
    if not db_type:
        raise ValueError("DB_TYPE not set in .env file")
    
    if db_type == "oracle":
        import oracledb
        host = os.getenv("ORACLE_HOST")
        port = os.getenv("ORACLE_PORT", "1521")
        service_name = os.getenv("ORACLE_SERVICE_NAME")
        user = os.getenv("ORACLE_USER")
        password = os.getenv("ORACLE_PASSWORD")
        
        if not all([host, service_name, user, password]):
            raise ValueError("Missing Oracle configuration in .env")
        
        dsn = oracledb.makedsn(host, port, service_name=service_name)
        _db_connection = oracledb.connect(user=user, password=password, dsn=dsn)
        
    elif db_type == "postgresql":
        import psycopg2
        host = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5432")
        dbname = os.getenv("POSTGRES_DB")
        user = os.getenv("POSTGRES_USER")
        password = os.getenv("POSTGRES_PASSWORD")
        
        if not all([dbname, user, password]):
            raise ValueError("Missing PostgreSQL configuration in .env")
        
        _db_connection = psycopg2.connect(
            host=host, port=port, dbname=dbname, user=user, password=password
        )
        
    elif db_type == "mysql":
        import pymysql
        host = os.getenv("MYSQL_HOST", "localhost")
        port = int(os.getenv("MYSQL_PORT", "3306"))
        db = os.getenv("MYSQL_DB")
        user = os.getenv("MYSQL_USER")
        password = os.getenv("MYSQL_PASSWORD")
        
        if not all([db, user, password]):
            raise ValueError("Missing MySQL configuration in .env")
        
        _db_connection = pymysql.connect(
            host=host, port=port, user=user, password=password, database=db
        )
        
    elif db_type == "sqlite":
        import sqlite3
        db_path = os.getenv("SQLITE_PATH")
        
        if not db_path:
            raise ValueError("SQLITE_PATH not set in .env")
        
        _db_connection = sqlite3.connect(db_path)
        _db_connection.row_factory = sqlite3.Row
        
    else:
        raise ValueError(f"Unsupported DB_TYPE: {db_type}")
    
    return _db_connection


def execute_query(query: str) -> Dict[str, Any]:
    """
    Execute a SQL query and return results.
    
    Returns:
        dict with 'columns', 'rows', 'row_count', and 'error' (if any)
    """
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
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

