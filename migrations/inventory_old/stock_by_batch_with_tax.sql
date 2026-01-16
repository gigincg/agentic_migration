-- Query: Current Stock by Location, Batch, with Tax Configuration
-- This query calculates current stock from transaction history (PHTRANS1/PHTRANS2)
-- since CURSTOCK doesn't track batch information
--
-- Key Findings:
-- 1. CURSTOCK table aggregates stock across batches - doesn't have batch info
-- 2. PHTRANS2 contains batch codes (BATCH_CODE) and tax rates (CGST_PER, SGST_PER, IGST_PER)
-- 3. PH_PURCHASE_MV is a materialized view of purchase transactions with batch and tax info
-- 4. Stock must be calculated from transactions: Purchases + Transfers In + Adjustments (positive) - Sales - Transfers Out - Adjustments (negative)
--
-- Tax Configuration:
-- - CGST_PER + SGST_PER = Total GST for intra-state transactions (e.g., 9% + 9% = 18%)
-- - IGST_PER = Total GST for inter-state transactions (e.g., 18%)
-- - Tax rates can vary by transaction, so we use the most recent rate per batch

WITH stock_movements AS (
    -- Calculate stock movements (in and out) per batch per location
    SELECT 
        pt2.ITCODE,
        pt2.STOCKCODE,
        pt2.BATCH_CODE,
        pt2.EXPR_DATE,
        pt2.CGST_PER,
        pt2.SGST_PER,
        pt2.IGST_PER,
        -- Stock IN: Purchases (PI, PP), Transfers In (TR to this location), Positive Adjustments (AD)
        SUM(CASE 
            WHEN pt1.TRANSTYPE IN ('PI', 'PP') AND (pt1.ISCANCEL IS NULL OR pt1.ISCANCEL != 'Y') THEN pt2.QTY
            WHEN pt1.TRANSTYPE = 'TR' AND pt2.STOCKCODE = pt1.TOSTOCK AND (pt1.ISCANCEL IS NULL OR pt1.ISCANCEL != 'Y') THEN pt2.QTY
            WHEN pt1.TRANSTYPE = 'AD' AND pt2.QTY > 0 AND (pt1.ISCANCEL IS NULL OR pt1.ISCANCEL != 'Y') THEN pt2.QTY
            ELSE 0 
        END) as IN_QTY,
        -- Stock OUT: Sales (SA), Transfers Out (TR from this location), Negative Adjustments (AD)
        SUM(CASE 
            WHEN pt1.TRANSTYPE IN ('SA') AND (pt1.ISCANCEL IS NULL OR pt1.ISCANCEL != 'Y') THEN pt2.QTY
            WHEN pt1.TRANSTYPE = 'TR' AND pt2.STOCKCODE = pt1.STOCKCODE AND (pt1.ISCANCEL IS NULL OR pt1.ISCANCEL != 'Y') THEN pt2.QTY
            WHEN pt1.TRANSTYPE = 'AD' AND pt2.QTY < 0 AND (pt1.ISCANCEL IS NULL OR pt1.ISCANCEL != 'Y') THEN ABS(pt2.QTY)
            ELSE 0 
        END) as OUT_QTY
    FROM SSMMHOS.PHTRANS2 pt2
    INNER JOIN SSMMHOS.PHTRANS1 pt1 ON pt2.TRANS1NO = pt1.TRANS1NO AND pt2.YEARCODE = pt1.YEARCODE
    WHERE pt2.BATCH_CODE IS NOT NULL
      AND pt2.ITCODE IS NOT NULL
    GROUP BY pt2.ITCODE, pt2.STOCKCODE, pt2.BATCH_CODE, pt2.EXPR_DATE, pt2.CGST_PER, pt2.SGST_PER, pt2.IGST_PER
),
stock_by_batch_tax AS (
    -- Aggregate stock by batch and tax configuration
    -- Note: Same batch might have different tax rates in different transactions
    SELECT 
        ITCODE,
        STOCKCODE,
        BATCH_CODE,
        EXPR_DATE,
        CGST_PER,
        SGST_PER,
        IGST_PER,
        SUM(IN_QTY - OUT_QTY) as CURRENT_STOCK
    FROM stock_movements
    GROUP BY ITCODE, STOCKCODE, BATCH_CODE, EXPR_DATE, CGST_PER, SGST_PER, IGST_PER
    HAVING SUM(IN_QTY - OUT_QTY) > 0  -- Only show batches with positive stock
),
latest_tax_per_batch AS (
    -- Get the most recent tax configuration for each batch
    -- This handles cases where the same batch has different tax rates in different transactions
    SELECT 
        pt2.ITCODE,
        pt2.STOCKCODE,
        pt2.BATCH_CODE,
        pt2.EXPR_DATE,
        pt2.CGST_PER,
        pt2.SGST_PER,
        pt2.IGST_PER,
        ROW_NUMBER() OVER (
            PARTITION BY pt2.ITCODE, pt2.STOCKCODE, pt2.BATCH_CODE, pt2.EXPR_DATE 
            ORDER BY pt1.BILLDATE DESC
        ) as rn
    FROM SSMMHOS.PHTRANS2 pt2
    INNER JOIN SSMMHOS.PHTRANS1 pt1 ON pt2.TRANS1NO = pt1.TRANS1NO AND pt2.YEARCODE = pt1.YEARCODE
    WHERE pt2.BATCH_CODE IS NOT NULL
      AND (pt2.CGST_PER IS NOT NULL OR pt2.SGST_PER IS NOT NULL OR pt2.IGST_PER IS NOT NULL)
)
SELECT 
    sbt.ITCODE,
    i.ITNAME,
    sbt.STOCKCODE,
    COALESCE(lm.DESCRIPTION, sbt.STOCKCODE) as LOCATION_NAME,
    sbt.BATCH_CODE,
    sbt.EXPR_DATE as EXPIRATION_DATE,
    sbt.CURRENT_STOCK,
    -- Tax configuration: Use most recent tax rate if available, otherwise use rate from stock calculation
    COALESCE(lt.CGST_PER, sbt.CGST_PER) as CGST_PERCENT,
    COALESCE(lt.SGST_PER, sbt.SGST_PER) as SGST_PERCENT,
    COALESCE(lt.IGST_PER, sbt.IGST_PER) as IGST_PERCENT,
    -- Calculate total GST: CGST+SGST for intra-state, or IGST for inter-state
    CASE 
        WHEN COALESCE(lt.CGST_PER, sbt.CGST_PER) IS NOT NULL AND COALESCE(lt.SGST_PER, sbt.SGST_PER) IS NOT NULL 
        THEN COALESCE(lt.CGST_PER, sbt.CGST_PER) + COALESCE(lt.SGST_PER, sbt.SGST_PER)
        WHEN COALESCE(lt.IGST_PER, sbt.IGST_PER) IS NOT NULL 
        THEN COALESCE(lt.IGST_PER, sbt.IGST_PER)
        ELSE NULL
    END as TOTAL_GST_PERCENT,
    i.HSN_CODE,
    i.PRICE,
    i.PURCH_RATE
FROM stock_by_batch_tax sbt
INNER JOIN SSMMHOS.ITEM i ON sbt.ITCODE = i.ITCODE
LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON sbt.STOCKCODE = lm.SHORTCODE
LEFT JOIN latest_tax_per_batch lt ON sbt.ITCODE = lt.ITCODE 
    AND sbt.STOCKCODE = lt.STOCKCODE 
    AND sbt.BATCH_CODE = lt.BATCH_CODE 
    AND sbt.EXPR_DATE = lt.EXPR_DATE
    AND lt.rn = 1
WHERE i.STORE = 'P'
  AND i.IS_ACTIVE = 'Y'
  AND i.ITNAME IS NOT NULL
  AND LENGTH(TRIM(i.ITNAME)) > 0
ORDER BY sbt.ITCODE, sbt.STOCKCODE, sbt.BATCH_CODE;

-- Example: Filter for specific items (e.g., Cetaphil)
-- Add this WHERE clause to the final SELECT:
-- WHERE i.ITCODE IN (362493, 365008)  -- Cetaphil items
--   OR UPPER(i.ITNAME) LIKE '%CETAPHIL%'


