# Thinking: Accounts Migration with Account Groups

## Why This Migration?

The accounts migration extracts the chart of accounts from the SSMMAC schema, including account codes, names, opening balances, and account groups. Account groups define code prefix ranges that categorize accounts.

## Table Selection Rationale

### ACCOUNTS Table
- **Why chosen**: Master table containing all account definitions
- **Key fields**: ACCOUNTCODE (unique identifier), DESCRIPTION (account name), ACCOUNTTYPE (group classification)
- **Why other fields ignored**: 
  - Contact information not needed for basic export
  - Business rules are application-specific
  - Tax fields may be needed later but not for initial migration

### ACCOUNTTYPE Table
- **Why chosen**: Defines account groups/types
- **Key fields**: ACCOUNTTYPE (code), ACCOUNTTYPEDESC (group name)
- **Purpose**: Each type represents an account group (Bank, Cash, Counter, General, etc.)

### LEDGER2 Table
- **Why chosen**: Contains transaction details needed to calculate opening balances
- **Key fields**: ACCOUNTCODE (link), DRAMOUNT, CRAMOUNT (for balance calculation)

## Account Groups - Code Prefix Logic

### Current Understanding
Account groups are derived from ACCOUNTTYPE:
- Each ACCOUNTTYPE (GN, CH, CN, CR, BK, ST, DR) represents a group
- Group name comes from ACCOUNTTYPEDESC
- Code prefix ranges are calculated as MIN/MAX ACCOUNTCODE for each type

### Observations from Data
1. **Overlapping Ranges**: 
   - GN (General) spans 1-352844, which includes almost all other types
   - This suggests either:
     * Accounts can belong to multiple groups
     * The grouping is hierarchical (GN is parent, others are children)
     * The code prefix logic is different than MIN/MAX

2. **Type Distribution**:
   - GN: 3,157 accounts (largest)
   - CR: 495 accounts
   - BK: 31 accounts
   - ST: 20 accounts
   - CH: 2 accounts
   - CN: 2 accounts

3. **Code Patterns**:
   - Some accounts have codes like 344253, 344274 (similar prefixes)
   - These might indicate sub-groupings within GN
   - PREACCOUNTCODE might define hierarchical relationships

### Ambiguities

1. **Code Prefix Definition**:
   - **Assumption**: MIN/MAX ACCOUNTCODE per ACCOUNTTYPE
   - **Alternative 1**: Numeric prefix patterns (e.g., all codes starting with 344)
   - **Alternative 2**: Hierarchical grouping via PREACCOUNTCODE
   - **Alternative 3**: Business-defined ranges not in database
   - **Action needed**: Verify actual grouping logic with business

2. **Overlapping Ranges**:
   - GN includes all codes, making other groups subsets
   - **Interpretation 1**: GN is parent group, others are specializations
   - **Interpretation 2**: Accounts belong to multiple groups
   - **Interpretation 3**: Code prefix logic is wrong
   - **Action needed**: Clarify how groups are used in business logic

3. **PREACCOUNTCODE Usage**:
   - Many accounts have PREACCOUNTCODE pointing to parent accounts
   - This might define a different grouping structure
   - **Action needed**: Determine if PREACCOUNTCODE should be used for grouping

## Column Mapping Decisions

### Account Groups

#### group_name → ACCOUNTTYPEDESC
- Direct mapping with trim
- Examples: "Bank", "Cash", "Counter", "General"

#### code_prefix_start → MIN(ACCOUNTCODE) per ACCOUNTTYPE
- Calculated from ACCOUNTS table
- Represents the lowest account code in the group
- **Note**: May need revision based on actual grouping logic

#### code_prefix_end → MAX(ACCOUNTCODE) per ACCOUNTTYPE
- Calculated from ACCOUNTS table
- Represents the highest account code in the group
- **Note**: May need revision based on actual grouping logic

### Accounts

#### code → ACCOUNTCODE
- Direct mapping, no transformation needed
- ACCOUNTCODE is numeric and unique

#### name → DESCRIPTION
- Direct mapping with trim to remove whitespace
- DESCRIPTION is required (NOT NULL) so always present

#### opening_balance → Calculated from LEDGER2
- **Why calculated**: No direct opening balance field exists
- **Calculation**: SUM(DRAMOUNT) - SUM(CRAMOUNT) for each account
- **Considerations**:
  - Need to determine if this is all-time balance or balance at specific date
  - May need to filter by YEARCODE if multiple financial years exist
  - Should exclude cancelled transactions (check LEDGER1.ISCANCEL)
  - Default to 0 if no transactions exist

## Join Logic

### Account Groups
- **Type**: LEFT JOIN from ACCOUNTTYPE to ACCOUNTS
- **Reason**: Get all account types, even if some have no accounts
- **Aggregation**: GROUP BY ACCOUNTTYPE to calculate MIN/MAX

### Accounts
- **Type**: LEFT JOIN from ACCOUNTS to LEDGER2
- **Reason**: Want all accounts even if they have no transactions (opening_balance = 0)
- **Join condition**: ACCOUNTS.ACCOUNTCODE = LEDGER2.ACCOUNTCODE

## Filtering Decisions

### Active Accounts Only?
- **Decision**: Include accounts where ISACTIVE != 'N' (or ISACTIVE IS NULL)
- **Reason**: Inactive accounts may still be needed for historical reference
- **Alternative considered**: Include all accounts regardless of status

### Company Filtering?
- **Consideration**: ACCOUNTS has COMPANYCODE field
- **Decision**: May need to filter by company if multiple companies exist in database
- **Implementation**: Check if multiple COMPANYCODE values exist, filter if needed

### Account Groups Filtering?
- **Decision**: Include all types from ACCOUNTTYPE table
- **Reason**: Even if a type has no accounts, it's still a valid group definition
- **Note**: Types with no accounts will have NULL code_prefix_start/end

## Transformations

1. **Group Name**: Trim whitespace from ACCOUNTTYPEDESC
2. **Code Prefixes**: 
   - Calculate MIN/MAX from ACCOUNTS
   - Handle NULLs appropriately (types with no accounts)
3. **Account Name**: Trim whitespace from DESCRIPTION
4. **Opening Balance**: 
   - Aggregate DRAMOUNT and CRAMOUNT from LEDGER2
   - Handle NULLs as 0
   - Consider account type for sign convention (may need ACCOUNTTYPE)

## Validation Requirements

### Account Groups
1. Group name must be unique (enforced by ACCOUNTTYPE primary key)
2. code_prefix_start <= code_prefix_end (if both are not NULL)
3. Ranges may overlap (this is expected given GN includes all)

### Accounts
1. All accounts must have a code (ACCOUNTCODE is NOT NULL)
2. All accounts must have a name (DESCRIPTION is NOT NULL)
3. Code must be unique (enforced by primary key)
4. Opening balance must be numeric (can be 0, positive, or negative)

## Next Steps

1. **Verify Code Prefix Logic**:
   - Query actual data to understand grouping patterns
   - Check if numeric prefixes (e.g., 344xxx) form groups
   - Verify if PREACCOUNTCODE defines groups
   - Consult with business users on actual grouping logic

2. **Test Account Group Calculation**:
   - Verify MIN/MAX ranges match business expectations
   - Check if overlapping ranges are correct
   - Validate group names are meaningful

3. **Test Opening Balance Calculation**:
   - Verify against known account balances if available
   - Check for edge cases (no transactions, all debits, all credits)
   
4. **Determine Final Definitions**:
   - All-time balance vs. balance at specific date
   - Year filtering requirements
   - Cancelled transaction handling
   - Code prefix grouping logic

