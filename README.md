# Agentic Data Migration Project

This project provides an agentic approach to data migration, using MCP (Model Context Protocol) servers to execute database queries.

## Setup

### 1. Create a Virtual Environment

It's recommended to use a virtual environment to isolate project dependencies:

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate

# Upgrade pip (recommended)
pip install --upgrade pip
```

**Note**: To deactivate the virtual environment later, simply run `deactivate`. Make sure to activate the virtual environment before running the MCP server.

### 2. Install Dependencies

With the virtual environment activated, install the required packages:

```bash
# Install core dependencies (MCP SDK and python-dotenv)
pip install -r requirements.txt

# Install only the database driver for your specific database type:
# For Oracle:
pip install cx_Oracle

# For PostgreSQL:
pip install psycopg2-binary

# For MySQL:
pip install pymysql

# SQLite is included in Python standard library, no installation needed
```

**Note**: You can also install all database drivers if you plan to work with multiple database types, but typically you only need the one matching your source database.

### 3. Configure Database Connections

Edit the `.env` file in the project root:

#### Source Database Configuration

1. Set `DB_TYPE` to one of: `oracle`, `postgresql`, `mysql`, `sqlite`
2. Uncomment and fill in the configuration variables for your database type

Example for PostgreSQL source:
```env
DB_TYPE=postgresql
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=mydatabase
POSTGRES_USER=myuser
POSTGRES_PASSWORD=mypassword
```

#### Target Database Configuration (Required)

The target database is used to test migrated data and validate constraints. You must specify:

1. `TARGET_DB_TYPE` - one of: `postgresql`, `mysql`, `sqlite`
2. Target database connection details

Example for PostgreSQL target:
```env
TARGET_DB_TYPE=postgresql
TARGET_POSTGRES_HOST=localhost
TARGET_POSTGRES_PORT=5432
TARGET_POSTGRES_DB=test_migration
TARGET_POSTGRES_USER=testuser
TARGET_POSTGRES_PASSWORD=testpassword
```

Example for MySQL target:
```env
TARGET_DB_TYPE=mysql
TARGET_MYSQL_HOST=localhost
TARGET_MYSQL_PORT=3306
TARGET_MYSQL_DB=test_migration
TARGET_MYSQL_USER=testuser
TARGET_MYSQL_PASSWORD=testpassword
```

Example for SQLite target:
```env
TARGET_DB_TYPE=sqlite
TARGET_SQLITE_PATH=/path/to/test_migration.db
```

**Important**: The target database should be a test database where you can safely load and test migrated data. It should have the same schema as your production target database.

### 4. Run the MCP Server

```bash
python mcp_server.py
```

**Important**: This MCP server uses **stdio** (standard input/output) transport, not a network server. This means:
- **No hostname or port** - it's not listening on a network address
- MCP clients (like Cursor) connect by **spawning this process as a subprocess**
- Communication happens via **stdin/stdout pipes**
- The server runs continuously until the client disconnects

To use this server with Cursor or other MCP clients, configure them to run:
```bash
python /path/to/mcp_server.py
```

The client will handle spawning the process and managing the stdio communication.

## MCP Server Tools

The server exposes two tools:

1. **execute_query**: Execute a SQL query on the source database
   - Input: `query` (string) - The SQL query to execute
   - Output: JSON with columns, rows, row_count, and error (if any)

2. **test_connection**: Test the database connection
   - Input: None
   - Output: JSON with connection status, db_type, and error (if any)

## Project Structure

- `.env` - Database configuration (not committed to git)
- `mcp_server.py` - MCP server implementation
- `requirements.txt` - Python dependencies
- `migrations/` - Individual migration subdirectories
- `core/` - Shared utilities:
  - `db_query.py` - Source database query utilities
  - `target_db.py` - Target database connection utilities
  - `schema_validator.py` - Schema validation utilities
  - `constraint_validator.py` - Constraint validation utilities

## Migration Workflow

Each migration lives in its own subdirectory and must contain:
- `source_meta.yml` - Source table metadata
- `output.yml` - Output contract definition
- `source_map.yml` - Final mapping documentation
- `target_schema.sql` - **SQL DDL file** that creates target database tables, constraints, and indexes
- `process.py` - Migration processing script
- `thinking.md` - Reasoning documentation

### Migration Process

1. **Extract**: Query source database via MCP server
2. **Transform**: Apply transformations according to `output.yml` and `source_map.yml`
3. **Load**: Generate SQL INSERT statements or data files
4. **Test**: 
   - Check if target tables exist in target test database
   - If tables don't exist, execute `target_schema.sql` to create them
   - Execute migration SQL files to load data
5. **Validate**: 
   - Validate constraints using `core/constraint_validator.py`
   - Verify all foreign keys, unique constraints, and NOT NULL constraints

### Target Schema Definition

The `target_schema.sql` file is a SQL DDL file that creates the target database structure. It must include:

- `CREATE TABLE` statements for all target tables
- `PRIMARY KEY` constraints
- `FOREIGN KEY` constraints
- `UNIQUE` constraints
- `CHECK` constraints (if applicable)
- `CREATE INDEX` statements (if applicable)

The file should use `CREATE TABLE IF NOT EXISTS` to be idempotent.

See `migrations/*/target_schema.sql.example` for example templates.

### Testing Migrated Data

After generating migration output, the `process.py` script should:

1. Ensure target tables exist (create from `target_schema.sql` if needed) using `core/target_db.py`
2. Execute migration SQL files to load data into target test database
3. Validate all constraints using `core/constraint_validator.py`
4. Report validation results

Example workflow:
```python
from pathlib import Path
from core.target_db import ensure_schema, execute_sql_file, table_exists
from core.constraint_validator import validate_primary_key, validate_foreign_key

# Ensure schema exists (creates tables if they don't exist)
migration_dir = Path(__file__).parent
schema_file = migration_dir / "target_schema.sql"
result = ensure_schema(schema_file, table_names=["emr_encounter", "emr_patient"])

if not result["success"]:
    print(f"✗ Schema creation failed: {result['error']}")
    exit(1)

if result["tables_created"]:
    print(f"✓ Created tables: {result['tables_checked']}")
else:
    print(f"✓ Tables already exist: {result['tables_checked']}")

# Execute migration SQL files
migration_sql = migration_dir / "output" / "migration.sql"
if migration_sql.exists():
    result = execute_sql_file(migration_sql)
    if result["success"]:
        print("✓ Migration data loaded successfully")
    else:
        print(f"✗ Migration data load failed: {result['error']}")
        exit(1)

# Validate constraints
pk_result = validate_primary_key("emr_encounter", "id")
if not pk_result["valid"]:
    print(f"✗ Primary key validation failed: {pk_result}")

fk_result = validate_foreign_key("emr_encounter", "patient_id", "emr_patient", "id")
if not fk_result["valid"]:
    print(f"✗ Foreign key validation failed: {fk_result}")
```

