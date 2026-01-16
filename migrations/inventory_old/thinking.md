# Migration Reasoning - Inventory Items Migration

## Overview
This document explains the reasoning behind mapping source database tables (Oracle SSMMHOS/SSMMAC schemas) to the target CARE EMR schema for inventory items, products, product knowledge, charge item definitions, and related tax components.

## Source Database Analysis

### Key Tables Identified

1. **ITEM** (SSMMHOS.ITEM)
   - **Purpose**: Master table for all inventory items (medicines, consumables)
   - **Key Fields**: ITCODE (primary key), ITNAME, TYPE, PRICE, HSN_CODE, tax fields
   - **Observations**:
     - Contains 15,568 unique items
     - TYPE field distinguishes 'C' (Consumable) vs 'I' (Inventory/Medicine)
     - Tax information stored at item level (GSTPER, CGSTACC, SGSTACC, IGSTACC, CESSPER)
     - HSN_CODE available for many items (useful for alternate_identifier)
     - Some items have generic names, manufacturer info, dosage, route of administration

2. **ITEMBATCH** (SSMMHOS.ITEMBATCH)
   - **Purpose**: Batch/lot information for items
   - **Key Fields**: ITCODE, BATCHCODE, PURCHRATE, PARTY_ACC
   - **Observations**:
     - **Table appears empty or sparsely populated** - sample query returned 0 rows
     - Batch information may be stored transactionally in PHTRANS2 instead
     - This suggests batch tracking is done at transaction level, not master level

3. **CURSTOCK** (SSMMHOS.CURSTOCK)
   - **Purpose**: Current stock levels by location
   - **Key Fields**: STOCKCODE (location), ITCODE, QTY
   - **Observations**:
     - Contains 8,452 stock records
     - STOCKCODE represents different storage locations (e.g., "AMAS" = main store)
     - QTY is the current quantity - this is a snapshot, not calculated
     - **Does not include batch information** - stock is aggregated across batches

4. **PHTRANS1/PHTRANS2** (SSMMHOS)
   - **Purpose**: Pharmacy transaction header and details
   - **Key Fields**: TRANS1NO, ITCODE, QTY, BATCH_CODE, EXPR_DATE, tax components
   - **Observations**:
     - PHTRANS2 contains detailed transaction lines with batch codes and expiration dates
     - BATCH_CODE is required (NOT NULL) - every transaction has a batch
     - EXPR_DATE may be NULL if expiration tracking is not used
     - Tax components (CGST, SGST, IGST, CESS, KFC) stored per transaction line
     - Transaction types: 'SA' (Sale), 'PU' (Purchase), 'TR' (Transfer), 'AD' (Adjustment)
     - Cancelled transactions marked with ISCANCEL='Y'

5. **SERVICES1/SERVICES2** (SSMMHOS)
   - **Purpose**: Service/charge item master
   - **Key Fields**: SVCODE, SVNAME, SVRATE, ACTIVE
   - **Observations**:
     - Some items may be chargeable via SERVICES1 instead of ITEM.PRICE
     - Services may overlap with items or be standalone services
     - Used for lab tests, procedures, consultations, etc.

6. **PHARMCATG_MAS** (SSMMHOS)
   - **Purpose**: Pharmaceutical category master
   - **Key Fields**: PHARMCATG, PHARMCATG_NAME, TEMP
   - **Observations**:
     - Provides regulatory categories (Schedule H, Schedule X, etc.)
     - TEMP field may indicate storage temperature requirements
     - Used for storage guidelines mapping

## Mapping Decisions

### 1. Product Knowledge Mapping

**Decision**: Map each unique ITCODE to one product_knowledge record.

**Reasoning**:
- Product knowledge represents "what a product is" - the definition that doesn't change
- ITCODE is the unique identifier for each item type
- Multiple product instances (with different batches) can share the same product knowledge
- This aligns with the target schema where product_knowledge is the master definition

**Key Mappings**:
- `slug`: Generated as "item-{ITCODE}" for uniqueness
- `product_type`: Mapped from ITEM.TYPE ('I' → 'medication', 'C' → 'consumable')
- `status`: Derived from IS_ACTIVE ('Y' → 'active', 'N' → 'retired', NULL → 'unknown')
- `alternate_identifier`: Uses HSN_CODE if available
- `code`: Uses HSN_CODE for coding system if present, otherwise internal code
- `name`: Primary name from ITNAME
- `names`: Array built from GENERIC, MANUFA, ITSHORT
- `base_unit`: Mapped from PRUNITS to UCUM codes
- `storage_guidelines`: Derived from PHARMCATG_MAS.TEMP if available

**Why this approach**:
- Product knowledge should be stable - changing batch or expiration doesn't change what the product is
- Allows multiple product instances (different batches) to reference the same knowledge
- HSN_CODE provides a standard alternate identifier for regulatory purposes

### 2. Products Mapping

**Decision**: Map unique (ITCODE, BATCH_CODE, EXPR_DATE) combinations from PHTRANS2 to products.

**Reasoning**:
- Products represent specific instances with batch and expiration information
- ITEMBATCH table is empty, so batch info must come from transactions
- Each unique batch/expiration combination is a distinct product instance
- This allows tracking of different batches with different expiration dates

**Key Mappings**:
- `id`: Generated UUID for each unique (ITCODE, BATCH_CODE, EXPR_DATE)
- `product_knowledge_slug`: References "item-{ITCODE}"
- `status`: Active if not expired and not cancelled, inactive if expired
- `batch`: Uses BATCH_CODE from PHTRANS2
- `expiration_date`: Uses EXPR_DATE from PHTRANS2 (may be NULL)
- `extensions`: Stores source MRP, packing, rates for reference

**Why this approach**:
- ITEMBATCH is not populated, so we extract batch info from transactions
- Transactions are the source of truth for batch codes and expiration dates
- Grouping by (ITCODE, BATCH_CODE, EXPR_DATE) gives us unique product instances
- Extensions preserve source data for audit/debugging

**Challenges**:
- Need to handle items that never appear in transactions (no batch info)
- May need to create synthetic batches for items without batch tracking
- Expiration dates may be NULL for some items

### 3. Inventory Items Mapping

**Decision**: Map CURSTOCK records to inventory_items, with product_id derived from most recent batch.

**Reasoning**:
- CURSTOCK provides current stock levels by location
- However, CURSTOCK doesn't track batches - stock is aggregated
- Need to map stock to specific product instances (which have batches)
- May need to use most recent batch or aggregate across batches

**Key Mappings**:
- `id`: Generated UUID for each unique (ITCODE, STOCKCODE)
- `product_id`: Challenge - CURSTOCK doesn't have batch info
  - **Solution**: Use most recent active batch from PHTRANS2 for this ITCODE
  - **Alternative**: Create synthetic batch if none exists
  - **Alternative**: Aggregate all batches for same ITCODE at location
- `location_id`: Map STOCKCODE to location external_id
- `status`: Active if QTY > 0, inactive if QTY = 0
- `net_content`: Use QTY from CURSTOCK (default to 0 if NULL)

**Why this approach**:
- CURSTOCK is the simplest source for current stock
- However, it doesn't align perfectly with product instances (which have batches)
- We need to bridge this gap by finding the most relevant batch

**Challenges**:
- **Major Challenge**: CURSTOCK doesn't track batches, but products do
- Options:
  1. Use most recent batch from PHTRANS2 for each ITCODE
  2. Create synthetic batch for items without batch info
  3. Aggregate stock across all batches for same ITCODE
  4. Calculate stock from PHTRANS1/PHTRANS2 transactions instead
- Location mapping: STOCKCODE needs to map to facility location external_ids
- May need to calculate stock from transactions if CURSTOCK is not reliable

**Alternative Approach**:
- Calculate stock from PHTRANS1/PHTRANS2 transactions:
  - Purchases/Adjustments/Transfers-in: +QTY
  - Sales/Transfers-out: -QTY
  - Group by (ITCODE, STOCKCODE, BATCH_CODE) to get stock per product instance
  - This would align better with product instances but is more complex

### 4. Charge Item Definitions Mapping

**Decision**: Map ITEM records to charge_item_definitions, with tax components from ITEM and PHTRANS2.

**Reasoning**:
- Charge item definitions define pricing and tax structure
- ITEM contains default tax rates (GSTPER, CGSTACC, etc.)
- PHTRANS2 contains actual applied tax rates (may vary by transaction)
- Use ITEM rates as default, but note that actual rates may vary

**Key Mappings**:
- `slug`: "item-{ITCODE}" (same as product_knowledge_slug)
- `title`: ITNAME
- `status`: Derived from IS_ACTIVE
- `price_components`: Array built from:
  - Base price: ITEM.PRICE or SERVICES1.SVRATE
  - Tax components: CGST, SGST, IGST, CESS, KFC (from ITEM or PHTRANS2)
  - Each tax as a separate component with factor (percentage)

**Why this approach**:
- Charge definitions should reflect the pricing structure
- Tax components are stored as percentages (factors)
- Base price is informational (actual price may vary)
- Multiple tax components can apply simultaneously

**Challenges**:
- Tax rates may vary by transaction - use ITEM rates as default
- Some items may be priced via SERVICES1 instead of ITEM
- Need to handle both cases and potentially merge
- KFC (Kerala Flood Cess) is transaction-specific, may not be in ITEM

## Data Quality Considerations

### Missing or Sparse Data

1. **ITEMBATCH Table**: Empty or sparsely populated
   - **Impact**: Batch info must come from PHTRANS2 transactions
   - **Solution**: Extract unique batches from transaction history

2. **CURSTOCK Batch Information**: Not tracked
   - **Impact**: Can't directly map stock to product instances (which have batches)
   - **Solution**: Use most recent batch or aggregate across batches

3. **Expiration Dates**: May be NULL in PHTRANS2
   - **Impact**: Some products won't have expiration dates
   - **Solution**: Allow NULL expiration_date in products

4. **Location Mapping**: STOCKCODE needs external_id mapping
   - **Impact**: Need to map STOCKCODE to facility location external_ids
   - **Solution**: Create mapping table or use STOCKCODE as-is with prefix

### Data Validation

1. **Item Names**: Some items may have NULL or empty ITNAME
   - **Solution**: Use ITSHORT or generate "Item {ITCODE}" as fallback

2. **Stock Quantities**: May be negative in CURSTOCK
   - **Solution**: Set to 0 for net_content (enforce non-negative)

3. **Tax Rates**: May be inconsistent between ITEM and PHTRANS2
   - **Solution**: Use ITEM rates for definitions, note that actual rates may vary

4. **Cancelled Transactions**: Must be excluded
   - **Solution**: Filter by ISCANCEL != 'Y' in all queries

## Alternative Approaches Considered

### Alternative 1: Calculate Stock from Transactions

**Approach**: Calculate inventory_items.net_content from PHTRANS1/PHTRANS2 instead of using CURSTOCK.

**Pros**:
- Aligns perfectly with product instances (tracks batches)
- More accurate if CURSTOCK is not maintained in real-time
- Can track stock history

**Cons**:
- More complex query logic
- Requires processing all transactions
- May be slower for large datasets

**Decision**: Use CURSTOCK as primary source, but provide alternative calculation as fallback.

### Alternative 2: One Product Per ITCODE (No Batch Tracking)

**Approach**: Map one product per ITCODE, ignoring batches.

**Pros**:
- Simpler mapping
- Aligns with CURSTOCK (which doesn't track batches)
- Fewer product records

**Cons**:
- Loses batch and expiration tracking
- Doesn't match target schema (which supports batches)
- May not meet regulatory requirements

**Decision**: Track batches from PHTRANS2 to maintain full functionality.

### Alternative 3: Merge ITEM and SERVICES1 for Charge Definitions

**Approach**: Create charge definitions from both ITEM and SERVICES1, handling overlaps.

**Pros**:
- Captures all chargeable items
- Handles items priced via services

**Cons**:
- More complex logic
- May create duplicates if same item exists in both

**Decision**: Start with ITEM-based definitions, note that services may need separate handling.

## Implementation Notes

### UUID Generation

- Use deterministic UUID generation (UUID5) based on source identifiers
- Ensures idempotent migrations (same source data → same UUIDs)
- Namespace: Use a fixed UUID namespace for this migration

### Batch Extraction Strategy

1. Query PHTRANS2 for all unique (ITCODE, BATCH_CODE, EXPR_DATE) combinations
2. Filter out cancelled transactions (ISCANCEL != 'Y')
3. Group by these fields to get unique products
4. For items without transactions, create synthetic batch or skip

### Stock Calculation Strategy

1. **Primary**: Use CURSTOCK.QTY directly
2. **Fallback**: Calculate from PHTRANS1/PHTRANS2 if CURSTOCK is unreliable
3. **Product Mapping**: Use most recent batch from PHTRANS2 for each ITCODE
4. **Validation**: Ensure stock quantities are non-negative

### Tax Component Extraction

1. Start with ITEM-level tax rates (GSTPER, CGSTACC, etc.)
2. Optionally enrich with most common rates from PHTRANS2
3. Build price_components array with:
   - Base price (informational)
   - Tax components (CGST, SGST, IGST, CESS, KFC)
   - Each with factor (percentage) or amount

## Open Questions

1. **Location Mapping**: How do STOCKCODE values map to facility location external_ids?
   - Need to verify if there's a location master table
   - Or if STOCKCODE can be used directly with a prefix

2. **Service Items**: Should SERVICES1 items be migrated as separate charge definitions?
   - Or merged with ITEM-based definitions?
   - How to handle overlaps?

3. **Stock Accuracy**: Is CURSTOCK maintained in real-time?
   - Or should we calculate from transactions?
   - What's the business process?

4. **Batch Handling for Items Without Transactions**: How to handle items that never appear in PHTRANS2?
   - Create synthetic batch?
   - Skip product creation?
   - Use default batch code?

5. **Tax Rate Variations**: Should charge definitions use ITEM rates or transaction rates?
   - ITEM rates are defaults but may not reflect actual rates
   - Transaction rates are actual but may vary

## Next Steps

1. Verify location mapping (STOCKCODE → location external_id)
2. Test batch extraction from PHTRANS2
3. Validate stock calculation approach
4. Test tax component extraction
5. Handle edge cases (NULL names, missing batches, etc.)



