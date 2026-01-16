#!/usr/bin/env python3
"""
MCP Server for Source Database Query Execution

This server exposes tools to execute queries on the source database
configured in the .env file. Supports Oracle, PostgreSQL, MySQL, and SQLite.
"""

import os
import json
import sys
import logging
from typing import Any, Optional
from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

# Configure logging to stderr (safe for stdio-based MCP servers)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Database connection modules (lazy import based on DB type)
db_connection = None
db_cursor_class = None


def get_db_connection():
    """Initialize and return a database connection based on .env configuration."""
    global db_connection, db_cursor_class
    
    # Check if connection exists and is still valid
    if db_connection is not None:
        try:
            # For Oracle, check if connection is still alive by checking a property
            # If connection is closed, accessing it will raise an exception
            if hasattr(db_connection, 'ping'):
                db_connection.ping()
            elif hasattr(db_connection, 'is_healthy'):
                if not db_connection.is_healthy():
                    raise Exception("Connection unhealthy")
            # For other DBs or if no health check available, we'll catch errors during use
            return db_connection
        except:
            # Connection is dead, reset it
            logger.info("Existing connection is dead, recreating...")
            db_connection = None
    
    db_type = os.getenv("DB_TYPE", "").lower()
    
    if not db_type:
        raise ValueError("DB_TYPE not set in .env file")
    
    logger.info(f"Initializing {db_type} database connection...")
    
    if db_type == "oracle":
        import oracledb
        host = os.getenv("ORACLE_HOST")
        port = os.getenv("ORACLE_PORT", "1521")
        service_name = os.getenv("ORACLE_SERVICE_NAME")
        user = os.getenv("ORACLE_USER")
        password = os.getenv("ORACLE_PASSWORD")
        
        if not all([host, service_name, user, password]):
            raise ValueError("Missing Oracle configuration in .env")
        
        # Use thin mode (default) - no Instant Client required
        dsn = oracledb.makedsn(host, port, service_name=service_name)
        db_connection = oracledb.connect(user=user, password=password, dsn=dsn)
        db_cursor_class = oracledb.Cursor
        logger.info(f"Connected to Oracle database: {host}:{port}/{service_name}")
        
    elif db_type == "postgresql":
        import psycopg2
        host = os.getenv("POSTGRES_HOST", "localhost")
        port = os.getenv("POSTGRES_PORT", "5432")
        dbname = os.getenv("POSTGRES_DB")
        user = os.getenv("POSTGRES_USER")
        password = os.getenv("POSTGRES_PASSWORD")
        
        if not all([dbname, user, password]):
            raise ValueError("Missing PostgreSQL configuration in .env")
        
        db_connection = psycopg2.connect(
            host=host,
            port=port,
            dbname=dbname,
            user=user,
            password=password
        )
        db_cursor_class = psycopg2.extensions.cursor
        logger.info(f"Connected to PostgreSQL database: {host}:{port}/{dbname}")
        
    elif db_type == "mysql":
        import pymysql
        host = os.getenv("MYSQL_HOST", "localhost")
        port = int(os.getenv("MYSQL_PORT", "3306"))
        db = os.getenv("MYSQL_DB")
        user = os.getenv("MYSQL_USER")
        password = os.getenv("MYSQL_PASSWORD")
        
        if not all([db, user, password]):
            raise ValueError("Missing MySQL configuration in .env")
        
        db_connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=db
        )
        db_cursor_class = pymysql.cursors.Cursor
        logger.info(f"Connected to MySQL database: {host}:{port}/{db}")
        
    elif db_type == "sqlite":
        import sqlite3
        db_path = os.getenv("SQLITE_PATH")
        
        if not db_path:
            raise ValueError("SQLITE_PATH not set in .env")
        
        db_connection = sqlite3.connect(db_path)
        db_connection.row_factory = sqlite3.Row  # Enable column access by name
        db_cursor_class = sqlite3.Cursor
        logger.info(f"Connected to SQLite database: {db_path}")
        
    else:
        raise ValueError(f"Unsupported DB_TYPE: {db_type}. Supported types: oracle, postgresql, mysql, sqlite")
    
    return db_connection


def execute_query(query: str) -> dict[str, Any]:
    """
    Execute a SQL query and return results.
    
    Returns:
        dict with 'columns', 'rows', 'row_count', and 'error' (if any)
    """
    try:
        # Get connection, recreating if needed
        global db_connection
        try:
            conn = get_db_connection()
        except:
            # Force recreation
            db_connection = None
            conn = get_db_connection()
        
        cursor = conn.cursor()
        
        cursor.execute(query)
        
        # Fetch column names
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        
        # Fetch all rows
        rows = cursor.fetchall()
        
        # Convert rows to list of dicts for better serialization
        # Handle different row types (tuple, Row, etc.)
        if rows and hasattr(rows[0], '_asdict'):
            # Named tuple or similar
            row_data = [dict(row._asdict()) for row in rows]
        elif rows and isinstance(rows[0], (dict,)):
            # Already dicts
            row_data = list(rows)
        else:
            # Tuples - convert to dicts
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


# Initialize MCP Server
server = Server("source-database-mcp")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools."""
    logger.debug("list_tools called")
    return [
        Tool(
            name="execute_query",
            description="Execute a SQL query on the source database configured in .env. Returns query results with columns and rows.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The SQL query to execute"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="test_connection",
            description="Test the database connection configured in .env. Returns connection status and database type.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls."""
    logger.info(f"Tool called: {name} with arguments: {list(arguments.keys())}")
    if name == "execute_query":
        query = arguments.get("query", "")
        if not query:
            return [TextContent(
                type="text",
                text=json.dumps({"error": "Query parameter is required"}, indent=2)
            )]
        
        result = execute_query(query)
        return [TextContent(
            type="text",
            text=json.dumps(result, indent=2, default=str)
        )]
    
    elif name == "test_connection":
        try:
            conn = get_db_connection()
            db_type = os.getenv("DB_TYPE", "").lower()
            
            # Try a simple query to verify connection
            cursor = conn.cursor()
            if db_type == "oracle":
                cursor.execute("SELECT 1 FROM DUAL")
            elif db_type == "postgresql":
                cursor.execute("SELECT 1")
            elif db_type == "mysql":
                cursor.execute("SELECT 1")
            elif db_type == "sqlite":
                cursor.execute("SELECT 1")
            
            cursor.fetchone()
            cursor.close()
            
            return [TextContent(
                type="text",
                text=json.dumps({
                    "status": "connected",
                    "db_type": db_type,
                    "error": None
                }, indent=2)
            )]
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "status": "error",
                    "db_type": os.getenv("DB_TYPE", "unknown"),
                    "error": str(e)
                }, indent=2)
            )]
    
    else:
        return [TextContent(
            type="text",
            text=json.dumps({"error": f"Unknown tool: {name}"}, indent=2)
        )]


async def main():
    """Run the MCP server."""
    logger.info("=" * 60)
    logger.info("MCP Server Starting")
    logger.info("=" * 60)
    logger.info(f"Server name: {server.name}")
    logger.info("Available tools: execute_query, test_connection")
    
    db_type = os.getenv("DB_TYPE", "not configured")
    logger.info(f"Database type: {db_type}")
    
    # Test connection on startup
    try:
        conn = get_db_connection()
        logger.info("✓ Database connection verified on startup")
    except Exception as e:
        logger.warning(f"⚠ Database connection test failed: {e}")
        logger.warning("Server will still start, but queries may fail until connection is established")
    
    logger.info("=" * 60)
    logger.info("MCP Server is now running")
    logger.info("Transport: stdio (standard input/output)")
    logger.info("Note: This is NOT a network server - no hostname/port")
    logger.info("MCP clients connect by spawning this process as a subprocess")
    logger.info("=" * 60)
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

