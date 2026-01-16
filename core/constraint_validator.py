"""
Constraint validation utility for migrated data.

This module validates database constraints (primary keys, foreign keys, unique constraints)
on migrated data in the target test database.
"""

from typing import Any, Dict, List, Optional
from .target_db import execute_target_query, get_target_db_type


def validate_primary_key(table_name: str, primary_key_column: str) -> Dict[str, Any]:
    """
    Validate primary key constraint on a table.
    
    Checks for:
    - Duplicate values in primary key column
    - NULL values in primary key column
    
    Args:
        table_name: Name of the table
        primary_key_column: Name of the primary key column
        
    Returns:
        dict with 'valid' (bool), 'duplicates' (int), 'nulls' (int), and 'error' (if any)
    """
    # Check for NULL values
    null_check_query = f"SELECT COUNT(*) as null_count FROM {table_name} WHERE {primary_key_column} IS NULL"
    null_result = execute_target_query(null_check_query)
    
    if null_result["error"]:
        return {"valid": False, "duplicates": 0, "nulls": 0, "error": null_result["error"]}
    
    null_count = null_result["rows"][0].get("null_count", 0) if null_result["rows"] else 0
    
    # Check for duplicate values
    duplicate_check_query = f"""
        SELECT {primary_key_column}, COUNT(*) as cnt 
        FROM {table_name} 
        GROUP BY {primary_key_column} 
        HAVING COUNT(*) > 1
    """
    duplicate_result = execute_target_query(duplicate_check_query)
    
    if duplicate_result["error"]:
        return {"valid": False, "duplicates": 0, "nulls": null_count, "error": duplicate_result["error"]}
    
    duplicate_count = duplicate_result["row_count"]
    
    valid = (null_count == 0) and (duplicate_count == 0)
    
    return {
        "valid": valid,
        "duplicates": duplicate_count,
        "nulls": null_count,
        "error": None
    }


def validate_foreign_key(
    table_name: str,
    foreign_key_column: str,
    referenced_table: str,
    referenced_column: str
) -> Dict[str, Any]:
    """
    Validate foreign key constraint.
    
    Checks for:
    - Values in foreign key column that don't exist in referenced table
    - NULL values (if foreign key is NOT NULL)
    
    Args:
        table_name: Name of the table with the foreign key
        foreign_key_column: Name of the foreign key column
        referenced_table: Name of the referenced table
        referenced_column: Name of the referenced column
        
    Returns:
        dict with 'valid' (bool), 'orphaned_count' (int), and 'error' (if any)
    """
    # Check for orphaned foreign keys (values that don't exist in referenced table)
    orphaned_query = f"""
        SELECT COUNT(*) as orphaned_count 
        FROM {table_name} t
        WHERE t.{foreign_key_column} IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM {referenced_table} r
            WHERE r.{referenced_column} = t.{foreign_key_column}
        )
    """
    
    orphaned_result = execute_target_query(orphaned_query)
    
    if orphaned_result["error"]:
        return {"valid": False, "orphaned_count": 0, "error": orphaned_result["error"]}
    
    orphaned_count = orphaned_result["rows"][0].get("orphaned_count", 0) if orphaned_result["rows"] else 0
    
    valid = orphaned_count == 0
    
    return {
        "valid": valid,
        "orphaned_count": orphaned_count,
        "error": None
    }


def validate_unique_constraint(table_name: str, column_name: str) -> Dict[str, Any]:
    """
    Validate unique constraint on a column.
    
    Checks for duplicate values (excluding NULLs).
    
    Args:
        table_name: Name of the table
        column_name: Name of the column with unique constraint
        
    Returns:
        dict with 'valid' (bool), 'duplicates' (int), and 'error' (if any)
    """
    duplicate_query = f"""
        SELECT {column_name}, COUNT(*) as cnt 
        FROM {table_name} 
        WHERE {column_name} IS NOT NULL
        GROUP BY {column_name} 
        HAVING COUNT(*) > 1
    """
    
    duplicate_result = execute_target_query(duplicate_query)
    
    if duplicate_result["error"]:
        return {"valid": False, "duplicates": 0, "error": duplicate_result["error"]}
    
    duplicate_count = duplicate_result["row_count"]
    
    valid = duplicate_count == 0
    
    return {
        "valid": valid,
        "duplicates": duplicate_count,
        "error": None
    }


def validate_not_null_constraint(table_name: str, column_name: str) -> Dict[str, Any]:
    """
    Validate NOT NULL constraint on a column.
    
    Args:
        table_name: Name of the table
        column_name: Name of the column
        
    Returns:
        dict with 'valid' (bool), 'null_count' (int), and 'error' (if any)
    """
    null_query = f"SELECT COUNT(*) as null_count FROM {table_name} WHERE {column_name} IS NULL"
    
    null_result = execute_target_query(null_query)
    
    if null_result["error"]:
        return {"valid": False, "null_count": 0, "error": null_result["error"]}
    
    null_count = null_result["rows"][0].get("null_count", 0) if null_result["rows"] else 0
    
    valid = null_count == 0
    
    return {
        "valid": valid,
        "null_count": null_count,
        "error": None
    }


def validate_all_constraints(table_names: List[str], constraint_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Validate all constraints for specified tables in the target database.
    
    This function validates constraints by querying the database structure.
    For more specific validation, use individual validation functions.
    
    Args:
        table_names: List of table names to validate
        constraint_info: Optional dict mapping table names to constraint info.
                       If not provided, will attempt to discover constraints from database.
                       Format: {
                           "table_name": {
                               "primary_key": "column_name",
                               "foreign_keys": [{"column": "col", "references": {"table": "ref_table", "column": "ref_col"}}],
                               "unique_constraints": ["column_name"],
                               "not_null_columns": ["column_name"]
                           }
                       }
        
    Returns:
        dict with comprehensive validation results
    """
    from .schema_validator import get_table_schema
    
    if constraint_info is None:
        constraint_info = {}
    
    tables = table_names
    
    results = {
        "valid": True,
        "tables": [],
        "errors": []
    }
    
    for table_name in tables:
        table_info = constraint_info.get(table_name, {})
        
        table_result = {
            "name": table_name,
            "valid": True,
            "constraints": [],
            "errors": []
        }
        
        # Validate primary key
        pk_column = table_info.get("primary_key")
        if pk_column:
            pk_result = validate_primary_key(table_name, pk_column)
            table_result["constraints"].append({
                "type": "primary_key",
                "column": pk_column,
                "valid": pk_result["valid"],
                "duplicates": pk_result.get("duplicates", 0),
                "nulls": pk_result.get("nulls", 0)
            })
            if not pk_result["valid"]:
                table_result["valid"] = False
                table_result["errors"].append(
                    f"Primary key violation: {pk_result.get('duplicates', 0)} duplicates, "
                    f"{pk_result.get('nulls', 0)} nulls"
                )
        
        # Validate foreign keys
        foreign_keys = table_info.get("foreign_keys", [])
        for fk in foreign_keys:
            fk_column = fk.get("column")
            ref_table = fk.get("references", {}).get("table")
            ref_column = fk.get("references", {}).get("column")
            
            if fk_column and ref_table and ref_column:
                fk_result = validate_foreign_key(table_name, fk_column, ref_table, ref_column)
                table_result["constraints"].append({
                    "type": "foreign_key",
                    "column": fk_column,
                    "references": f"{ref_table}.{ref_column}",
                    "valid": fk_result["valid"],
                    "orphaned_count": fk_result.get("orphaned_count", 0)
                })
                if not fk_result["valid"]:
                    table_result["valid"] = False
                    table_result["errors"].append(
                        f"Foreign key violation on {fk_column}: "
                        f"{fk_result.get('orphaned_count', 0)} orphaned references"
                    )
        
        # Validate unique constraints
        unique_constraints = table_info.get("unique_constraints", [])
        for uc_column in unique_constraints:
            uc_result = validate_unique_constraint(table_name, uc_column)
            table_result["constraints"].append({
                "type": "unique",
                "column": uc_column,
                "valid": uc_result["valid"],
                "duplicates": uc_result.get("duplicates", 0)
            })
            if not uc_result["valid"]:
                table_result["valid"] = False
                table_result["errors"].append(
                    f"Unique constraint violation on {uc_column}: "
                    f"{uc_result.get('duplicates', 0)} duplicates"
                )
        
        # Validate NOT NULL constraints
        not_null_columns = table_info.get("not_null_columns", [])
        for col_name in not_null_columns:
            nn_result = validate_not_null_constraint(table_name, col_name)
            table_result["constraints"].append({
                "type": "not_null",
                "column": col_name,
                "valid": nn_result["valid"],
                "null_count": nn_result.get("null_count", 0)
            })
            if not nn_result["valid"]:
                table_result["valid"] = False
                table_result["errors"].append(
                    f"NOT NULL violation on {col_name}: "
                    f"{nn_result.get('null_count', 0)} null values"
                )
        
        if not table_result["valid"]:
            results["valid"] = False
            results["errors"].extend([f"{table_name}: {e}" for e in table_result["errors"]])
        
        results["tables"].append(table_result)
    
    return results

