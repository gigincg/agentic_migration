# Migration Reasoning - Inventory Migration

## Overview
This document explains the reasoning behind mapping source database tables (Oracle SSMMHOS schema) to the target CARE EMR schema for inventory items, products, product knowledge, charge item definitions, and facility locations.

## Source Database Analysis

### Key Tables Identified

1. **PHARMCATG_MAS** (SSMMHOS.PHARMCATG_MAS)
   - **Purpose**: Pharmaceutical category master
   - **Key Fields**: PHARMCATG (primary key), PHARMCATG_NAME
   - **Observations**:
     - Contains 14 unique categories
     - Used to classify items into categories
     - Maps directly to ResourceCategory in target system

2. **ITEM** (SSMMHOS.ITEM)
   - **Purpose**: Master table for all inventory items
   - **Key Fields**: ITCODE (primary key), ITNAME, PHARMCATG, HSN_CODE, MANUFA, GENERIC
   - **Observations**:
     - Contains 15,568 unique items
     - ITCODE is the unique identifier
     - PHARMCATG links to PHARMCATG_MAS
     - HSN_CODE available for many items (useful for alternate_identifier)
     - Some items have manufacturer and generic names

3. **CURSTOCK** (SSMMHOS.CURSTOCK)
   - **Purpose**: Current stock levels by location
   - **Key Fields**: STOCKCODE (location), ITCODE, QTY
   - **Observations**:
     - Contains 3,588 stock records for STOCKCODE='P1' with QTY > 0
     - STOCKCODE='P1' represents the Main Pharmacy location
     - QTY is the current quantity - this is a snapshot
     - Only items with QTY > 0 are migrated

4. **PHTRANS2** (SSMMHOS.PHTRANS2)
   - **Purpose**: Pharmacy transaction details
   - **Key Fields**: TRANS2NO, ITCODE, QTY, BATCH_CODE, EXPR_DATE, tax components
   - **Observations**:
     - Contains detailed transaction lines with batch codes and expiration dates
     - BATCH_CODE is required (NOT NULL) - every transaction has a batch
     - EXPR_DATE may be NULL if expiration tracking is not used
     - Tax components (CGST, SGST, IGST) stored per transaction line
     - Transaction types: 'PP' (Purchase) is used
     - Cancelled transactions marked with ISCANCEL='Y'
     - Only STOCKCODE='P1' transactions are used
     - Transactions are ordered by BILLDATE DESC to get most recent purchases first

## Mapping Decisions

### 1. ResourceCategory Mapping

**Decision**: Map each unique PHARMCATG to one ResourceCategory record.

**Reasoning**:
- ResourceCategory provides category classification for products
- PHARMCATG is the unique identifier for each category
- PHARMCATG_NAME maps to ResourceCategory.title
- PHARMCATG maps to ResourceCategory.slug (as string)

**Key Mappings**:
- `slug`: String representation of PHARMCATG
- `title`: PHARMCATG_NAME or default to "Category {PHARMCATG}"
- `resource_type`: Always "ProductKnowledge"
- `resource_sub_type`: Always "ProductKnowledge"

### 2. ProductKnowledge Mapping

**Decision**: Map each unique ITCODE (that has stock) to one ProductKnowledge record.

**Reasoning**:
- ProductKnowledge represents "what a product is" - the definition that doesn't change
- ITCODE is the unique identifier for each item type
- Multiple product instances (with different batches) can share the same product knowledge
- Only items with stock (CURSTOCK.QTY > 0, STOCKCODE='P1') are migrated

**Key Mappings**:
- `slug`: String representation of ITCODE
- `alternate_identifier`: ITCODE as string
- `name`: ITNAME from ITEM table
- `code`: JSON object with HSN_CODE if available
- `names`: JSON array with MANUFA and GENERIC if available
- `category_id`: Links to ResourceCategory via PHARMCATG

### 3. FacilityLocation Mapping

**Decision**: Create two static locations - "Ground Floor" (parent) and "Main Pharmacy" (child).

**Reasoning**:
- The migration only handles stock from STOCKCODE='P1' (Main Pharmacy)
- Ground Floor is created as the parent location
- Main Pharmacy is created as a child of Ground Floor
- These locations are created programmatically, not from source data

**Key Mappings**:
- Ground Floor: parent location with no parent
- Main Pharmacy: child location with Ground Floor as parent
- Both locations are active and operational

### 4. ChargeItemDefinition Mapping

**Decision**: Map each unique ITCODE (that has stock) to one ChargeItemDefinition record.

**Reasoning**:
- ChargeItemDefinition provides billing information for items
- One definition per item type (ITCODE)
- Tax information comes from most recent PHTRANS2 transaction
- Tax handling: Always create CGST and SGST components (split IGST if needed)

**Key Mappings**:
- `slug`: String representation of ITCODE
- `title`: ITNAME from ITEM table
- `price_components`: JSON array with base_price, purchase_price, mrp, CGST and SGST components
- `category_id`: Links to ResourceCategory via PHARMCATG

**Price Components Structure**:
- `base_price`: Base component with amount = SELLING_PRICE from PHTRANS2
- `purchase_price`: Informational component with amount = RATE (purchase price) from PHTRANS2
- `mrp`: Informational component with amount = SELLING_PRICE * PACKING (Maximum Retail Price)
- `cgst`: Tax component with factor = CGST_PER / 100.0
- `sgst`: Tax component with factor = SGST_PER / 100.0

**Tax Handling Logic**:
- If IGST_PER exists and CGST_PER/SGST_PER don't, split IGST_PER equally into CGST and SGST
- Always create both CGST and SGST components in price_components
- Factor is calculated as percentage / 100.0

### 5. Product Mapping

**Decision**: Map unique (ITCODE, BATCH_CODE, TRANS2NO) combinations from PHTRANS2 to Products.

**Reasoning**:
- Products represent specific instances with batch and expiration information
- Each unique batch/expiration combination is a distinct product instance
- Products are created from most recent purchase transactions until CURSTOCK.QTY is covered
- This allows tracking of different batches with different expiration dates

**Key Mappings**:
- `batch`: JSON object with batch_code and expiration_date
- `expiration_date`: EXPR_DATE from PHTRANS2 (may be NULL)
- `product_knowledge_id`: Links to ProductKnowledge via ITCODE
- `charge_item_definition_id`: Links to ChargeItemDefinition via ITCODE

**Processing Logic**:
- For each ITCODE with stock:
  - Get CURSTOCK.QTY
  - Fetch PHTRANS2 records with fallback logic:
    - First try: STOCKCODE='P1' transactions (TRANSTYPE='PP', not cancelled)
    - Fallback: If no P1 transactions exist, use STOCKCODE='M1' transactions
    - Order by BILLDATE DESC, TRANS2NO DESC
  - Loop through transactions:
    - Skip transactions with EXPR_DATE before 2026-01-01 (expired stock exclusion)
    - Create Product for each unique (ITCODE, BATCH_CODE, TRANS2NO)
    - Continue until CURSTOCK.QTY is covered

**M1 Fallback Logic**:
- Some items may have stock in CURSTOCK (STOCKCODE='P1') but no corresponding purchase transactions in PHTRANS2 with STOCKCODE='P1'
- In such cases, the migration falls back to using transactions with STOCKCODE='M1'
- This ensures maximum coverage of stock items while maintaining data integrity
- The fallback is logged when used for traceability

### 6. InventoryItem Mapping

**Decision**: Map Products to Locations via InventoryItem records.

**Reasoning**:
- InventoryItem links Products to FacilityLocations
- Each Product gets its own InventoryItem at Main Pharmacy location
- net_content comes from PHTRANS2.QTY (capped at remaining CURSTOCK.QTY)
- The model enforces uniqueness on (location, product), so each Product+Location combination is unique

**Key Mappings**:
- `location_id`: Main Pharmacy location
- `product_id`: Links to Product
- `net_content`: Quantity from PHTRANS2.QTY (until CURSTOCK.QTY is covered)
- `status`: Always "available"

**Processing Logic**:
- For each Product created:
  - Skip if EXPR_DATE is before 2026-01-01 (expired stock exclusion)
  - Create InventoryItem with net_content from PHTRANS2.QTY
  - Cap net_content at remaining CURSTOCK.QTY
  - Track inventory value: Add (net_content * RATE) to total_inventory_value
  - Create SupplyDelivery for this InventoryItem:
    - supplied_item_pack_size = PACKING from PHTRANS2
    - supplied_item_quantity = net_content from InventoryItem
    - supplied_item_pack_quantity = int(supplied_item_quantity / supplied_item_pack_size)
    - status = 'completed', condition = 'normal', delivery_type = 'product'
  - Subtract from remaining_qty
  - Stop when remaining_qty <= 0

**Inventory Value Tracking**:
- For each InventoryItem created, calculate value as: QTY * RATE (from PHTRANS2)
- Accumulate total inventory value across all items
- At end of migration, print total inventory value as sanity check
- This helps verify that the migration captured all inventory correctly

### 7. SupplyDelivery Mapping

**Decision**: Create one SupplyDelivery record for each InventoryItem.

**Reasoning**:
- SupplyDelivery tracks the delivery/receipt of inventory items
- Each InventoryItem represents stock that was delivered, so it needs a corresponding SupplyDelivery
- This maintains the audit trail of how inventory arrived in the system

**Key Mappings**:
- `supplied_item_pack_size`: PACKING from PHTRANS2 (pack size)
- `supplied_item_quantity`: net_content from InventoryItem (total quantity)
- `supplied_item_pack_quantity`: Calculated as int(supplied_item_quantity / supplied_item_pack_size)
- `supplied_inventory_item_id`: Links to InventoryItem
- `status`: Always "completed" (stock is already received)
- `supplied_item_condition`: Always "normal"
- `delivery_type`: Always "product"
- `order_id`: NULL (no delivery order for initial stock migration)

## Data Quality Considerations

### Filtering
- Only STOCKCODE='P1' stock is migrated from CURSTOCK
- Only items with CURSTOCK.QTY > 0 are migrated
- Only TRANSTYPE='PP' (Purchase) transactions are used
- Transactions must not be cancelled (ISCANCEL != 'Y' OR ISCANCEL IS NULL)
- Transaction source: P1 first, M1 as fallback if P1 has no transactions
- Expired stock exclusion: Transactions with EXPR_DATE before 2026-01-01 are skipped

### Tax Handling
- IGST is split equally into CGST and SGST (IGST_PER/2 each)
- Always create both CGST and SGST components in price_components
- If no tax information is available, create components with factor 0.0

### Stock Coverage
- Products are created from most recent purchase transactions until CURSTOCK.QTY is covered
- Transaction source priority: P1 first, then M1 fallback if P1 has no transactions
- Expired stock exclusion: Stock with EXPR_DATE before 2026-01-01 is excluded from migration
- If remaining_qty > 0 after processing all transactions (both P1 and M1), a warning is logged
- This ensures we don't create more stock than exists in CURSTOCK
- Expired stock is not migrated, which may result in fewer Products/InventoryItems than CURSTOCK.QTY suggests

### Inventory Value Sanity Check
- Total inventory value is calculated as sum of (QTY * RATE) for all InventoryItems
- RATE comes from PHTRANS2 transaction records
- This provides a sanity check to verify migration completeness
- Value is printed at the end of migration for validation

### Batch Handling
- Each unique batch gets its own Product
- Batch information comes from PHTRANS2.BATCH_CODE
- Expiration dates come from PHTRANS2.EXPR_DATE (may be NULL)

## Migration Flow

1. **ResourceCategory**: Create from PHARMCATG_MAS
2. **FacilityLocation**: Create Ground Floor and Main Pharmacy
3. **ProductKnowledge**: Create from ITEM (for items with stock)
4. **ChargeItemDefinition**: Create from ITEM + PHTRANS2 (for items with stock)
5. **Product**: Create from PHTRANS2 (until CURSTOCK.QTY is covered)
6. **InventoryItem**: Create from Product + Location
7. **SupplyDelivery**: Create for each InventoryItem

## Output Format

SQL INSERT statements are generated for direct import to PostgreSQL:
- `resource_categories.sql`
- `facility_locations.sql`
- `product_knowledge.sql`
- `charge_item_definitions.sql`
- `products.sql`
- `inventory_items.sql`
- `supply_deliveries.sql`
- `all_migration.sql` (combined file)

Foreign key references use subqueries:
```sql
(SELECT id FROM emr_resourcecategory WHERE external_id = '...')
```

## Conclusion

This migration approach:
1. **Preserves Data**: All relevant inventory data is migrated
2. **Maintains Relationships**: Foreign keys are properly mapped via external_id lookups
3. **Handles Tax Correctly**: IGST is split into CGST and SGST as required
4. **Tracks Batches**: Each batch gets its own Product and InventoryItem
5. **Respects Stock Levels**: Only creates Products/InventoryItems up to CURSTOCK.QTY
6. **Provides Traceability**: Source identifiers stored in external_id and meta fields
7. **M1 Fallback**: Uses M1 transactions when P1 transactions are unavailable, maximizing coverage
8. **Value Validation**: Calculates and reports total inventory value for sanity checking
9. **Complete Price Components**: Includes base_price, purchase_price, mrp, CGST, and SGST in ChargeItemDefinition
10. **Delivery Tracking**: Creates SupplyDelivery records for each InventoryItem to maintain delivery audit trail

The migration is designed to be:
- **Idempotent**: Can be re-run (with proper handling of duplicates)
- **Traceable**: Source data preserved in external_id fields
- **Deterministic**: UUIDs are generated deterministically from source data
