# Cursor Rules — Adaptive Data Migration Project

## Core Assumptions

- Source database connection is defined in `.env` at project root
- **Target database type MUST be specified** in `.env` as `TARGET_DB_TYPE`
- Supported sources include (but are not limited to):
  - Oracle
  - PostgreSQL
  - MySQL
  - SQLite
- Supported target databases include (but are not limited to):
  - PostgreSQL
  - MySQL
  - SQLite
- Cursor must NEVER assume a specific database dialect without inspection

## Connectivity Rules

- Cursor must read `.env` to determine:
  - Source database type (DB_TYPE)
  - Source host / container
  - Source credentials
  - **Target database type (TARGET_DB_TYPE) - REQUIRED**
  - **Target test database configuration - REQUIRED**
- All source queries are executed via an MCP Server
- Cursor NEVER connects directly to the source database
- Cursor sends queries to MCP; MCP executes and returns results
- **Target test database connection is direct** (via utilities in `/core`)
- Target test DB is used to validate migrated data and test constraints

## Agentic Execution Model

- The project operates in an agentic manner:
  - Observe → Inspect → Reason → Decide → Act → Document
- Cursor must explicitly reason before exporting data
- All reasoning must be persisted to disk

## Migration Isolation

- Each migration lives in its own subdirectory
- No migration may affect another migration
- Shared utilities are allowed only in `/core`

## Mandatory Files Per Migration

Every migration MUST contain:

1. `source_meta.yml`
2. `output.yml`
3. `source_map.yml`
4. `process.py`
5. `thinking.md`
6. **`target_schema.sql`** - SQL DDL file that creates target database tables, constraints, and indexes

Cursor must NOT proceed if any are missing.

## source_meta.yml Rules

- Describes:
  - Relevant source tables
  - Important columns
  - Known constraints
  - Domain semantics
- Used as **context**, not as truth
- Must be validated against actual DB inspection

## output.yml Rules

- Defines the required output contract
- Is the **absolute source of truth** for output
- Defines:
  - Structure
  - Types
  - Hierarchy
  - Relationships
- Cursor must NEVER invent output fields

## Hierarchical Output Handling

- If `output.yml` defines hierarchy using foreign keys:
  - Integer or UUID references
- Cursor MUST:
  - Split exports into separate datasets
  - Preserve joinability via keys
- Nested output in YAML ≠ nested output files

## source_map.yml Rules

- Documents the FINAL mapping used
- Must include:
  - Source table
  - Source column
  - Transformations
  - Derived logic
- This is a **post-analysis artifact**, not a plan

## process.py Rules

- Each migration owns its own `process.py`
- process.py MUST:
  - Load YAML specs
  - Request data via MCP
  - Perform transformations
  - Validate output
  - Write results (SQL INSERT files)
  - **Check if target tables exist in target test DB**
  - **If tables don't exist, execute `target_schema.sql` to create them**
  - **Execute migration SQL files to load data into target test DB**
  - **Validate constraints and report results**
- process.py must be:
  - Idempotent
  - Re-runnable
  - Deterministic

## thinking.md Rules

- thinking.md MUST explain:
  - Why specific tables were chosen
  - Why columns were ignored
  - How joins were inferred
  - Why transformations exist
- This is human-readable reasoning
- Cursor must update thinking.md as understanding evolves

## Validation Rules

- Validate output against output.yml:
  - Types
  - Required fields
  - Cardinality
- Validate counts where applicable
- **MUST validate migrated data against target test database:**
  - Ensure tables exist (create from `target_schema.sql` if needed)
  - Load migrated data into target test DB
  - Verify all constraints (primary keys, foreign keys, unique constraints, check constraints)
  - Verify required fields are not null
  - Verify referential integrity
- Use utilities in `/core` for target DB operations:
  - `core/target_db.py` - Connect to target test DB, check table existence, execute SQL files
  - `core/constraint_validator.py` - Test all constraints against actual database
- Cursor must surface ambiguity, not hide it

## Migration Testing Requirements

- **Every migration MUST be tested against the target test database**
- Testing is NOT optional - it is a mandatory step in the migration process
- The `process.py` script MUST:
  1. Use `core/target_db.ensure_schema()` to verify/create target tables
  2. Use `core/target_db.execute_sql_file()` to load migration SQL into target test DB
  3. Use `core/constraint_validator` functions to validate:
     - Primary key constraints (no duplicates, no NULLs)
     - Foreign key constraints (referential integrity)
     - Unique constraints (no duplicates)
     - NOT NULL constraints (no NULLs in required fields)
  4. Report validation results (success/failure with details)
- Migration is considered incomplete if:
  - Data is not loaded into target test DB
  - Constraints are not validated
  - Validation errors are not reported
- Cursor must NOT skip testing or validation steps
- If validation fails, Cursor must report specific errors and not proceed as if migration succeeded

## Prohibited Behaviors

- Do NOT assume schema without querying
- Do NOT skip MCP
- Do NOT hardcode business logic
- Do NOT merge migrations
- Do NOT hide uncertainty

## Output Expectations

- Prefer executable artifacts over prose
- Prefer YAML contracts over assumptions
- Prefer traceability over cleverness

## Primary Key ID Strategy

- All target tables have a primary key named `id` (integer)
- **ID Mapping Rule**: The `id` field MUST always be mapped from a source field to preserve joins
- The source field used for `id` is typically the source table's primary key
- In SQL INSERT statements, IDs are specified directly from the source field value
- This preserves join relationships between source and target systems
- Example:

  ```sql
  -- CORRECT: ID mapped from source field
  INSERT INTO emr_patient (id, external_id, name, ...)
  VALUES (<OP_NO>, '<uuid>', '<name>', ...);
  -- id is mapped directly from source OP_NO

  -- CORRECT: Foreign key reference using mapped ID
  INSERT INTO emr_encounter (id, external_id, patient_id, ...)
  VALUES (<OP_REGNO>, '<uuid>', <OP_NO>, ...);
  -- patient_id references the mapped patient id (OP_NO)
  ```

- This applies to ALL target schemas and ALL migrations
- The `id` field mapping must be documented in both `output.yml` and `source_map.yml`
- Never generate IDs sequentially or use auto-increment - always map from source fields

## Target Database and Schema Rules

- **TARGET_DB_TYPE MUST be specified in `.env`** (postgresql, mysql, sqlite)
- **Target test database configuration MUST be in `.env`**:
  - For PostgreSQL: `TARGET_POSTGRES_*` variables
  - For MySQL: `TARGET_MYSQL_*` variables
  - For SQLite: `TARGET_SQLITE_PATH`
- **Every migration MUST have `target_schema.sql`** - SQL DDL file containing:
  - CREATE TABLE statements
  - PRIMARY KEY constraints
  - FOREIGN KEY constraints
  - UNIQUE constraints
  - CHECK constraints
  - INDEX definitions
- `target_schema.sql` is the **source of truth** for target database structure
- Before loading migration data:
  1. Check if target tables exist
  2. If tables don't exist, execute `target_schema.sql` to create them
  3. Then execute migration SQL files (INSERT statements)
- Migration is considered successful only if:
  1. Tables are created successfully (if needed)
  2. Data loads successfully into target test DB
  3. All constraints pass validation (checked against actual DB)
  4. All foreign key relationships are valid
  5. All required fields are populated
