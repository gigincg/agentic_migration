# Stock by Batch with Tax Configuration - Analysis

## Overview
This document explains how stock is tracked with batch numbers and tax configuration (CGST/SGST/IGST) in the source database.

## Key Findings

### 1. Stock Tracking Challenge
- **CURSTOCK table** aggregates stock across all batches - it does NOT track batch information
- Stock must be calculated from transaction history (PHTRANS1/PHTRANS2) to get batch-level detail
- Each transaction (purchase, sale, transfer, adjustment) includes batch code and tax rates

### 2. Tables Involved

#### PHTRANS2 (Pharmacy Transaction Details)
- **BATCH_CODE**: Batch/lot number (required field)
- **EXPR_DATE**: Expiration date
- **CGST_PER**: Central GST percentage
- **SGST_PER**: State GST percentage  
- **IGST_PER**: Integrated GST percentage
- **STOCKCODE**: Location where transaction occurred
- **QTY**: Quantity in transaction

#### PH_PURCHASE_MV (Materialized View)
- Materialized view of purchase transactions
- Contains: ITCODE, BATCH_CODE, CGST_PER, SGST_PER, IGST_PER, STOCKCODE, QTY
- Useful for quick access to purchase data with tax information

#### CURSTOCK (Current Stock)
- **Limitation**: Does NOT have batch information
- Only has: ITCODE, STOCKCODE, QTY (aggregated across all batches)
- Cannot be used for batch-level stock tracking

### 3. Tax Configuration

#### How Tax Works
- **Intra-state transactions**: CGST + SGST (e.g., 9% + 9% = 18% total)
- **Inter-state transactions**: IGST (e.g., 18%)
- Tax rates are stored at transaction level in PHTRANS2
- Same batch can have different tax rates in different transactions (rate changes over time)

#### Example: Cetaphil Items
- ITCODE 362493: "CETAPHIL GENTLE SKIN CLEANSER 500ML"
- ITCODE 365008: "CETAPHIL GENTLE SKIN CLEANSER 125ML"

**Tax Configuration Found:**
- Most recent: 9% CGST + 9% SGST = 18% total GST
- Older transactions: 6% CGST + 6% SGST = 12% total GST

### 4. Stock Calculation Logic

Stock per batch = Sum of:
- **IN**: Purchases (PI, PP) + Transfers In (TR) + Positive Adjustments (AD)
- **OUT**: Sales (SA) + Transfers Out (TR) + Negative Adjustments (AD)

**Transaction Types:**
- `PI`: Purchase Invoice
- `PP`: Purchase Payment
- `SA`: Sale
- `TR`: Transfer
- `AD`: Adjustment
- `ISCANCEL = 'Y'`: Cancelled transactions (excluded)

### 5. Query Structure

The query (`stock_by_batch_with_tax.sql`) uses CTEs to:

1. **stock_movements**: Calculate IN/OUT quantities per batch per location
2. **stock_by_batch_tax**: Aggregate stock by batch and tax configuration
3. **latest_tax_per_batch**: Get most recent tax rate for each batch (handles rate changes)
4. **Final SELECT**: Combine stock with most recent tax configuration

### 6. Results Format

The query returns:
- ITCODE, ITNAME
- STOCKCODE, LOCATION_NAME
- BATCH_CODE, EXPIRATION_DATE
- CURRENT_STOCK (calculated from transactions)
- CGST_PERCENT, SGST_PERCENT, IGST_PERCENT (separate columns)
- TOTAL_GST_PERCENT (CGST+SGST or IGST)

## Usage

### For All Items
```sql
-- Run the full query from stock_by_batch_with_tax.sql
```

### For Specific Items (e.g., Cetaphil)
```sql
-- Add WHERE clause:
WHERE i.ITCODE IN (362493, 365008)
  OR UPPER(i.ITNAME) LIKE '%CETAPHIL%'
```

### For Specific Location
```sql
-- Add WHERE clause:
WHERE sbt.STOCKCODE = 'P1'
```

## Important Notes

1. **Batch Tracking**: Stock must be calculated from transactions - CURSTOCK cannot be used
2. **Tax Rate Changes**: Same batch may have different tax rates - query uses most recent rate
3. **Missing Batches**: Items without batch codes in transactions won't appear in results
4. **Performance**: Query processes all transactions - may be slow for large datasets
5. **PH_PURCHASE_MV**: Can be used as alternative source for purchase data with batches

## Example Results

For Cetaphil items, the query shows:

| ITCODE | ITNAME | STOCKCODE | BATCH_CODE | CURRENT_STOCK | CGST | SGST | TOTAL_GST |
|--------|--------|-----------|------------|---------------|------|------|-----------|
| 362493 | CETAPHIL GENTLE SKIN CLEANSER 500ML | P1 | B3DK383 | 8 | 9% | 9% | 18% |
| 362493 | CETAPHIL GENTLE SKIN CLEANSER 500ML | P1 | B4NA383 | 4 | 9% | 9% | 18% |
| 365008 | CETAPHIL GENTLE SKIN CLEANSER 125ML | P1 | B5NA535 | 6 | 9% | 9% | 18% |
| 365008 | CETAPHIL GENTLE SKIN CLEANSER 125ML | P1 | B5NA723 | 6 | 9% | 9% | 18% |


