#!/usr/bin/env python3
"""
Test script to verify MCP server tools work correctly.
This simulates what an MCP client would do.
"""

import asyncio
import json
import sys
from mcp_server import execute_query, get_db_connection

async def test_tools():
    """Test the MCP server tools directly."""
    print("=" * 60)
    print("Testing MCP Server Tools")
    print("=" * 60)
    
    # Test 1: Connection test
    print("\n[Test 1] Testing database connection...")
    try:
        conn = get_db_connection()
        print("✓ Connection established successfully")
        # Don't close - let it be reused
    except Exception as e:
        print(f"✗ Connection failed: {e}")
        return False
    
    # Test 2: Simple query
    print("\n[Test 2] Testing simple query...")
    result = execute_query("SELECT 'Hello from Oracle!' as message, SYSDATE as timestamp FROM DUAL")
    if result['error']:
        print(f"✗ Query failed: {result['error']}")
        return False
    else:
        print(f"✓ Query executed successfully")
        print(f"  Columns: {result['columns']}")
        print(f"  Result: {result['rows']}")
    
    # Test 3: Table listing query
    print("\n[Test 3] Testing table listing query...")
    result = execute_query("""
        SELECT table_name, num_rows 
        FROM user_tables 
        WHERE rownum <= 5
        ORDER BY table_name
    """)
    if result['error']:
        print(f"✗ Query failed: {result['error']}")
        return False
    else:
        print(f"✓ Query executed successfully")
        print(f"  Found {result['row_count']} tables")
        if result['rows']:
            print("  Sample tables:")
            for row in result['rows'][:3]:
                print(f"    - {row.get('TABLE_NAME', 'N/A')}")
    
    # Test 4: JSON serialization test
    print("\n[Test 4] Testing JSON serialization...")
    try:
        json_output = json.dumps(result, indent=2, default=str)
        print("✓ JSON serialization successful")
        print(f"  Output length: {len(json_output)} characters")
    except Exception as e:
        print(f"✗ JSON serialization failed: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("✓ All tests passed!")
    print("=" * 60)
    return True

if __name__ == "__main__":
    success = asyncio.run(test_tools())
    sys.exit(0 if success else 1)

