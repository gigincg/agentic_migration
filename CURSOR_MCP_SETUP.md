# Cursor MCP Server Setup

Your MCP server has been configured in Cursor!

## Configuration Location

The server is configured in: `~/.cursor/mcp.json`

## Server Details

- **Name**: `source-database`
- **Type**: stdio (standard input/output)
- **Command**: `/Users/gigin/git/agentic_migration/venv/bin/python3`
- **Script**: `/Users/gigin/git/agentic_migration/mcp_server.py`

## Available Tools

Once Cursor restarts or reloads the MCP configuration, you'll have access to:

1. **execute_query** - Execute SQL queries on your Oracle database
2. **test_connection** - Test database connectivity

## How to Use

1. **Restart Cursor** or reload the MCP configuration
2. The server will automatically start when Cursor needs to use it
3. You can use the tools in Cursor's Composer or when asking me to query the database

## Testing

To verify the server works, try asking me:
- "Test the database connection"
- "Run a query: SELECT * FROM user_tables WHERE rownum <= 5"

## Troubleshooting

If the server doesn't work:

1. Check that the virtual environment has all dependencies:
   ```bash
   cd /Users/gigin/git/agentic_migration
   source venv/bin/activate
   pip list | grep -E "(mcp|oracledb|dotenv)"
   ```

2. Verify the .env file is configured:
   ```bash
   cat /Users/gigin/git/agentic_migration/.env
   ```

3. Test the server manually:
   ```bash
   cd /Users/gigin/git/agentic_migration
   source venv/bin/activate
   python mcp_server.py
   ```

4. Check Cursor's MCP logs (usually in Cursor's developer console or logs directory)

