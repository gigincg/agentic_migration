-- Query to calculate total stock value from source database
-- This should be comparable to the migrated inventory value
-- Logic: CURSTOCK.QTY * RATE from newest PP transaction (P1 first, M1 fallback)

WITH stock_items AS (
    -- Get all items with stock in P1
    SELECT 
        ITCODE,
        QTY as STOCK_QTY
    FROM SSMMHOS.CURSTOCK
    WHERE STOCKCODE = 'P1'
      AND QTY > 0
),
p1_transactions AS (
    -- Get most recent P1 transaction for each item
    SELECT 
        pt.ITCODE,
        pt.RATE,
        pt.BILLDATE,
        pt.TRANS2NO,
        ROW_NUMBER() OVER (PARTITION BY pt.ITCODE ORDER BY pt.BILLDATE DESC, pt.TRANS2NO DESC) as rn
    FROM SSMMHOS.PHTRANS2 pt
    INNER JOIN stock_items si ON pt.ITCODE = si.ITCODE
    WHERE pt.TRANSTYPE = 'PP'
      AND pt.STOCKCODE = 'P1'
      AND (pt.ISCANCEL IS NULL OR pt.ISCANCEL != 'Y')
),
p1_latest AS (
    -- Get only the latest P1 transaction per item
    SELECT ITCODE, RATE
    FROM p1_transactions
    WHERE rn = 1
),
m1_transactions AS (
    -- Get most recent M1 transaction for items without P1 transactions
    SELECT 
        pt.ITCODE,
        pt.RATE,
        pt.BILLDATE,
        pt.TRANS2NO,
        ROW_NUMBER() OVER (PARTITION BY pt.ITCODE ORDER BY pt.BILLDATE DESC, pt.TRANS2NO DESC) as rn
    FROM SSMMHOS.PHTRANS2 pt
    INNER JOIN stock_items si ON pt.ITCODE = si.ITCODE
    WHERE pt.TRANSTYPE = 'PP'
      AND pt.STOCKCODE = 'M1'
      AND (pt.ISCANCEL IS NULL OR pt.ISCANCEL != 'Y')
      AND NOT EXISTS (SELECT 1 FROM p1_latest WHERE p1_latest.ITCODE = pt.ITCODE)
),
m1_latest AS (
    -- Get only the latest M1 transaction per item
    SELECT ITCODE, RATE
    FROM m1_transactions
    WHERE rn = 1
),
latest_rates AS (
    -- Combine P1 and M1, preferring P1
    SELECT 
        si.ITCODE,
        si.STOCK_QTY,
        COALESCE(p1.RATE, m1.RATE) as RATE,
        CASE 
            WHEN p1.RATE IS NOT NULL THEN 'P1'
            WHEN m1.RATE IS NOT NULL THEN 'M1'
            ELSE NULL
        END as SOURCE_STOCKCODE
    FROM stock_items si
    LEFT JOIN p1_latest p1 ON si.ITCODE = p1.ITCODE
    LEFT JOIN m1_latest m1 ON si.ITCODE = m1.ITCODE
)
SELECT 
    COUNT(*) as TOTAL_ITEMS,
    SUM(STOCK_QTY) as TOTAL_QTY,
    SUM(STOCK_QTY * COALESCE(RATE, 0)) as TOTAL_VALUE,
    SUM(CASE WHEN SOURCE_STOCKCODE = 'P1' THEN 1 ELSE 0 END) as ITEMS_WITH_P1_RATE,
    SUM(CASE WHEN SOURCE_STOCKCODE = 'M1' THEN 1 ELSE 0 END) as ITEMS_WITH_M1_RATE,
    SUM(CASE WHEN RATE IS NULL THEN 1 ELSE 0 END) as ITEMS_WITHOUT_RATE
FROM latest_rates;
