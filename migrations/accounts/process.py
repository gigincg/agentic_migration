#!/usr/bin/env python3
"""
Accounts Migration Process

This script:
1. Loads YAML specifications
2. Queries source database
3. Performs transformations
4. Validates output
5. Writes results (account_groups.json and accounts.json)
"""

import os
import sys
import json
import yaml
from pathlib import Path
from typing import Dict, List, Any

# Add project root to path for database utilities
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import shared database query utility
from core.db_query import execute_query

def load_yaml(filepath: Path) -> Dict[str, Any]:
    """Load and parse a YAML file."""
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)

def validate_account_groups(groups: List[Dict[str, Any]], output_spec: Dict[str, Any]) -> List[str]:
    """Validate account groups against output.yml specification."""
    errors = []
    
    # Check required fields
    for idx, group in enumerate(groups):
        if 'group_name' not in group or not group['group_name']:
            errors.append(f"Group {idx}: Missing or empty 'group_name'")
        if 'code_prefix_start' not in group:
            errors.append(f"Group {idx}: Missing 'code_prefix_start'")
        if 'code_prefix_end' not in group:
            errors.append(f"Group {idx}: Missing 'code_prefix_end'")
        
        # Check range validity
        start = group.get('code_prefix_start')
        end = group.get('code_prefix_end')
        if start is not None and end is not None and start > end:
            errors.append(f"Group {idx} ({group.get('group_name', 'unknown')}): code_prefix_start ({start}) > code_prefix_end ({end})")
    
    # Check uniqueness of group names
    names = [g.get('group_name') for g in groups if g.get('group_name')]
    if len(names) != len(set(names)):
        duplicates = [n for n in names if names.count(n) > 1]
        errors.append(f"Duplicate group names: {set(duplicates)}")
    
    return errors

def validate_accounts(accounts: List[Dict[str, Any]], output_spec: Dict[str, Any]) -> List[str]:
    """Validate accounts against output.yml specification."""
    errors = []
    fields_spec = {f['name']: f for f in output_spec['output']['datasets'][1]['fields']}
    
    for idx, record in enumerate(accounts):
        # Check required fields
        for field_name, field_spec in fields_spec.items():
            if field_spec.get('required', False):
                if field_name not in record:
                    errors.append(f"Account {idx}: Missing required field '{field_name}'")
                elif record[field_name] is None:
                    errors.append(f"Account {idx}: Required field '{field_name}' is None")
        
        # Check name is not empty
        if 'name' in record and (not record['name'] or record['name'].strip() == ''):
            errors.append(f"Account {idx}: Field 'name' cannot be empty")
    
    # Check code uniqueness
    codes = [r.get('code') for r in accounts]
    if len(codes) != len(set(codes)):
        duplicates = [c for c in codes if codes.count(c) > 1]
        errors.append(f"Duplicate account codes: {set(duplicates)}")
    
    return errors

def fetch_account_groups() -> List[Dict[str, Any]]:
    """Fetch account groups from source database."""
    query = """
        SELECT 
            at.ACCOUNTTYPE,
            TRIM(at.ACCOUNTTYPEDESC) as group_name,
            MIN(a.ACCOUNTCODE) as code_prefix_start,
            MAX(a.ACCOUNTCODE) as code_prefix_end
        FROM SSMMAC.ACCOUNTTYPE at
        LEFT JOIN SSMMAC.ACCOUNTS a ON at.ACCOUNTTYPE = a.ACCOUNTTYPE
        WHERE a.ISACTIVE != 'N' OR a.ISACTIVE IS NULL OR a.ISACTIVE IS NULL
        GROUP BY at.ACCOUNTTYPE, at.ACCOUNTTYPEDESC
        ORDER BY at.ACCOUNTTYPE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    
    groups = []
    for row in result['rows']:
        # Handle both lowercase and uppercase column names
        group_name = row.get('group_name') or row.get('GROUP_NAME') or row.get('ACCOUNTTYPEDESC')
        start = row.get('code_prefix_start') or row.get('CODE_PREFIX_START')
        end = row.get('code_prefix_end') or row.get('CODE_PREFIX_END')
        
        if group_name:
            groups.append({
                'group_name': group_name,
                'code_prefix_start': int(start) if start is not None else None,
                'code_prefix_end': int(end) if end is not None else None
            })
    
    return groups

def fetch_accounts() -> List[Dict[str, Any]]:
    """Fetch accounts from source database."""
    query = """
        SELECT 
            ACCOUNTCODE as code,
            TRIM(DESCRIPTION) as name
        FROM SSMMAC.ACCOUNTS
        WHERE ISACTIVE != 'N' OR ISACTIVE IS NULL
        ORDER BY ACCOUNTCODE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    return result['rows']

def calculate_opening_balances(account_codes: List[int]) -> Dict[int, float]:
    """Calculate opening balances for accounts."""
    if not account_codes:
        return {}
    
    # Build query with account codes
    codes_str = ','.join(map(str, account_codes))
    query = f"""
        SELECT 
            ACCOUNTCODE,
            COALESCE(SUM(DRAMOUNT), 0) - COALESCE(SUM(CRAMOUNT), 0) as opening_balance
        FROM SSMMAC.LEDGER2
        WHERE ACCOUNTCODE IN ({codes_str})
        GROUP BY ACCOUNTCODE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    
    # Convert to dictionary: ACCOUNTCODE -> opening_balance
    balances = {}
    for row in result['rows']:
        # Handle both lowercase and uppercase column names
        accountcode = row.get('ACCOUNTCODE') or row.get('accountcode')
        opening_balance = row.get('OPENING_BALANCE') or row.get('opening_balance') or 0
        
        if accountcode is not None:
            accountcode_int = int(accountcode)
            balances[accountcode_int] = float(opening_balance) if opening_balance is not None else 0.0
    
    return balances

def transform_accounts(accounts: List[Dict[str, Any]], balances: Dict[int, float]) -> List[Dict[str, Any]]:
    """Transform accounts data to output format."""
    output = []
    for account in accounts:
        # Handle both lowercase and uppercase column names from Oracle
        code = account.get('code') or account.get('CODE')
        name = account.get('name') or account.get('NAME')
        
        if code is None:
            continue  # Skip accounts without code
            
        code_int = int(code)
        output.append({
            'code': code_int,
            'name': name or '',
            'opening_balance': balances.get(code_int, 0.0)
        })
    return output

def write_output(account_groups: List[Dict[str, Any]], accounts: List[Dict[str, Any]], output_dir: Path):
    """Write output to JSON files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Write account groups
    groups_file = output_dir / 'account_groups.json'
    with open(groups_file, 'w') as f:
        json.dump(account_groups, f, indent=2)
    print(f"✓ Account groups written to {groups_file}")
    print(f"  Groups: {len(account_groups)}")
    
    # Write accounts
    accounts_file = output_dir / 'accounts.json'
    with open(accounts_file, 'w') as f:
        json.dump(accounts, f, indent=2)
    print(f"✓ Accounts written to {accounts_file}")
    print(f"  Records: {len(accounts)}")

def main():
    """Main migration process."""
    migration_dir = Path(__file__).parent
    
    print("=" * 60)
    print("Accounts Migration Process (with Account Groups)")
    print("=" * 60)
    
    # Load specifications
    print("\n[1] Loading specifications...")
    try:
        output_spec = load_yaml(migration_dir / 'output.yml')
        source_meta = load_yaml(migration_dir / 'source_meta.yml')
        source_map = load_yaml(migration_dir / 'source_map.yml')
        print("✓ Specifications loaded")
    except Exception as e:
        print(f"✗ Error loading specifications: {e}")
        return 1
    
    # Fetch account groups
    print("\n[2] Fetching account groups from source database...")
    try:
        account_groups = fetch_account_groups()
        print(f"✓ Fetched {len(account_groups)} account groups")
    except Exception as e:
        print(f"✗ Error fetching account groups: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Fetch accounts
    print("\n[3] Fetching accounts from source database...")
    try:
        accounts_raw = fetch_accounts()
        print(f"✓ Fetched {len(accounts_raw)} accounts")
    except Exception as e:
        print(f"✗ Error fetching accounts: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Calculate opening balances
    print("\n[4] Calculating opening balances...")
    try:
        # Handle both lowercase and uppercase column names
        account_codes = []
        for acc in accounts_raw:
            code = acc.get('code') or acc.get('CODE')
            if code is None:
                continue
            account_codes.append(int(code))
        
        if not account_codes:
            print("✗ No valid account codes found")
            return 1
            
        balances = calculate_opening_balances(account_codes)
        print(f"✓ Calculated balances for {len(balances)} accounts")
    except Exception as e:
        print(f"✗ Error calculating balances: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Transform data
    print("\n[5] Transforming data...")
    try:
        accounts = transform_accounts(accounts_raw, balances)
        print(f"✓ Transformed {len(accounts)} account records")
    except Exception as e:
        print(f"✗ Error transforming data: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Validate output
    print("\n[6] Validating output...")
    try:
        group_errors = validate_account_groups(account_groups, output_spec)
        account_errors = validate_accounts(accounts, output_spec)
        errors = group_errors + account_errors
        
        if errors:
            print(f"✗ Validation errors found:")
            for error in errors:
                print(f"  - {error}")
            return 1
        print("✓ Validation passed")
    except Exception as e:
        print(f"✗ Error during validation: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Write output
    print("\n[7] Writing output...")
    try:
        output_dir = migration_dir / 'output'
        write_output(account_groups, accounts, output_dir)
    except Exception as e:
        print(f"✗ Error writing output: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    print("\n" + "=" * 60)
    print("✓ Migration completed successfully!")
    print("=" * 60)
    
    return 0

if __name__ == "__main__":
    sys.exit(main())

