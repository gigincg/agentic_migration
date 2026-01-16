#!/usr/bin/env python3
"""
Inventory Analytics Export

This script exports various analytics for sanity checks:
1. All items in FLTC location
2. All items without HSN code that have current stock
3. Location summary - total stock summarized by location

Output: CSV files in analytics/ directory
"""

import os
import sys
import csv
from pathlib import Path
from typing import Dict, List, Any

# Add project root to path for database utilities
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import shared database query utility
from core.db_query import execute_query


def ensure_analytics_dir() -> Path:
    """Ensure analytics directory exists."""
    analytics_dir = Path(__file__).parent / "analytics"
    analytics_dir.mkdir(exist_ok=True)
    return analytics_dir


def export_fltc_items(analytics_dir: Path) -> None:
    """Export all items in FLTC location to CSV."""
    print("Exporting FLTC items...")
    
    query = """
        SELECT 
            cs.COMPANYCODE,
            cs.STOCKCODE,
            cs.ITCODE,
            i.ITNAME,
            cs.QTY as CURRENT_STOCK,
            i.TYPE,
            i.IS_ACTIVE,
            i.PRICE,
            i.PURCH_RATE,
            i.HSN_CODE,
            i.MANUFA,
            i.GENERIC,
            i.CATEGORY,
            i.PHARMCATG,
            (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        WHERE cs.STOCKCODE = 'FLTC'
        ORDER BY cs.QTY DESC
    """
    
    result = execute_query(query)
    
    if result['error']:
        print(f"✗ Error querying FLTC items: {result['error']}")
        return
    
    output_file = analytics_dir / "fltc_items.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for FLTC items")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} items to {output_file}")
    print(f"    Total quantity: {sum(row.get('CURRENT_STOCK', 0) or 0 for row in result['rows'])}")
    print(f"    Total stock value: ₹{sum(row.get('STOCK_VALUE', 0) or 0 for row in result['rows']):,.2f}")


def export_items_without_hsn(analytics_dir: Path) -> None:
    """Export all items without HSN code that have current stock."""
    print("Exporting items without HSN code (with current stock)...")
    
    query = """
        SELECT 
            cs.COMPANYCODE,
            cs.STOCKCODE,
            cs.ITCODE,
            i.ITNAME,
            cs.QTY as CURRENT_STOCK,
            i.TYPE,
            i.IS_ACTIVE,
            i.PRICE,
            i.PURCH_RATE,
            i.HSN_CODE,
            i.MANUFA,
            i.GENERIC,
            i.CATEGORY,
            i.PHARMCATG,
            (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        WHERE cs.QTY > 0
          AND (i.HSN_CODE IS NULL OR TRIM(i.HSN_CODE) = '')
        ORDER BY cs.QTY DESC
    """
    
    result = execute_query(query)
    
    if result['error']:
        print(f"✗ Error querying items without HSN: {result['error']}")
        return
    
    output_file = analytics_dir / "items_without_hsn_with_stock.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for items without HSN")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} items to {output_file}")
    print(f"    Total quantity: {sum(row.get('CURRENT_STOCK', 0) or 0 for row in result['rows'])}")
    print(f"    Total stock value: ₹{sum(row.get('STOCK_VALUE', 0) or 0 for row in result['rows']):,.2f}")
    
    # Additional statistics
    stockcode_counts = {}
    for row in result['rows']:
        stockcode = row.get('STOCKCODE', 'UNKNOWN')
        stockcode_counts[stockcode] = stockcode_counts.get(stockcode, 0) + 1
    
    print(f"    Items by location:")
    for stockcode, count in sorted(stockcode_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"      {stockcode}: {count} items")


def export_location_summary(analytics_dir: Path) -> None:
    """Export location summary - total stock aggregated by location."""
    print("Exporting location summary...")
    
    query = """
        SELECT 
            cs.STOCKCODE,
            COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME,
            COUNT(DISTINCT cs.ITCODE) as TOTAL_ITEMS,
            SUM(cs.QTY) as TOTAL_QUANTITY,
            AVG(cs.QTY) as AVG_QUANTITY,
            MIN(cs.QTY) as MIN_QUANTITY,
            MAX(cs.QTY) as MAX_QUANTITY,
            SUM(cs.QTY * COALESCE(i.PRICE, 0)) as TOTAL_STOCK_VALUE,
            SUM(cs.QTY * COALESCE(i.PURCH_RATE, 0)) as TOTAL_PURCHASE_VALUE,
            COUNT(CASE WHEN i.IS_ACTIVE = 'Y' THEN 1 END) as ACTIVE_ITEMS,
            COUNT(CASE WHEN i.IS_ACTIVE = 'N' OR i.IS_ACTIVE IS NULL THEN 1 END) as INACTIVE_ITEMS,
            COUNT(CASE WHEN i.TYPE = 'I' THEN 1 END) as TYPE_INVENTORY,
            COUNT(CASE WHEN i.TYPE = 'C' THEN 1 END) as TYPE_CONSUMABLE,
            COUNT(CASE WHEN cs.QTY = 0 THEN 1 END) as ZERO_STOCK_ITEMS,
            COUNT(CASE WHEN cs.QTY > 0 THEN 1 END) as ITEMS_WITH_STOCK
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
        GROUP BY cs.STOCKCODE, COALESCE(lm.DESCRIPTION, cs.STOCKCODE)
        ORDER BY TOTAL_QUANTITY DESC
    """
    
    result = execute_query(query)
    
    if result['error']:
        print(f"✗ Error querying location summary: {result['error']}")
        return
    
    output_file = analytics_dir / "location_summary.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for location summary")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} locations to {output_file}")
    
    # Calculate totals
    total_items = sum(row.get('TOTAL_ITEMS', 0) or 0 for row in result['rows'])
    total_quantity = sum(row.get('TOTAL_QUANTITY', 0) or 0 for row in result['rows'])
    total_stock_value = sum(row.get('TOTAL_STOCK_VALUE', 0) or 0 for row in result['rows'])
    total_purchase_value = sum(row.get('TOTAL_PURCHASE_VALUE', 0) or 0 for row in result['rows'])
    
    print(f"    Total locations: {len(result['rows'])}")
    print(f"    Total items across all locations: {total_items}")
    print(f"    Total quantity across all locations: {total_quantity:,.0f}")
    print(f"    Total stock value: ₹{total_stock_value:,.2f}")
    print(f"    Total purchase value: ₹{total_purchase_value:,.2f}")
    
    # Top 5 locations by quantity
    print(f"    Top 5 locations by quantity:")
    for i, row in enumerate(result['rows'][:5], 1):
        stockcode = row.get('STOCKCODE', 'UNKNOWN')
        location_name = row.get('LOCATION_NAME', stockcode)
        quantity = row.get('TOTAL_QUANTITY', 0) or 0
        value = row.get('TOTAL_STOCK_VALUE', 0) or 0
        items = row.get('TOTAL_ITEMS', 0) or 0
        print(f"      {i}. {location_name} ({stockcode}): {quantity:,.0f} units, {items} items, ₹{value:,.2f}")


def export_stock_availability_analytics(analytics_dir: Path) -> None:
    """Export stock availability analytics including tax information."""
    print("Exporting stock availability analytics...")
    
    # Summary query
    summary_query = """
        SELECT 
            COUNT(DISTINCT i.ITCODE) as TOTAL_ITEMS,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 THEN i.ITCODE END) as ITEMS_WITH_STOCK,
            COUNT(DISTINCT CASE WHEN cs.QTY <= 0 OR cs.QTY IS NULL THEN i.ITCODE END) as ITEMS_WITHOUT_STOCK,
            SUM(CASE WHEN cs.QTY > 0 THEN cs.QTY ELSE 0 END) as TOTAL_STOCK_QUANTITY,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND tt.TAX_PERC IS NOT NULL AND tt.TAX_PERC > 0 THEN i.ITCODE END) as ITEMS_WITH_STOCK_AND_GST,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND i.CESSPER IS NOT NULL AND i.CESSPER > 0 THEN i.ITCODE END) as ITEMS_WITH_STOCK_AND_CESS,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND (tt.TAX_PERC IS NOT NULL AND tt.TAX_PERC > 0 OR i.CESSPER IS NOT NULL AND i.CESSPER > 0) THEN i.ITCODE END) as ITEMS_WITH_STOCK_AND_ANY_TAX,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND (tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0) AND (i.CESSPER IS NULL OR i.CESSPER = 0) THEN i.ITCODE END) as ITEMS_WITH_STOCK_NO_TAX,
            ROUND(COUNT(DISTINCT CASE WHEN cs.QTY > 0 THEN i.ITCODE END) * 100.0 / COUNT(DISTINCT i.ITCODE), 2) as STOCK_AVAILABILITY_PERCENT,
            ROUND(COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND tt.TAX_PERC IS NOT NULL AND tt.TAX_PERC > 0 THEN i.ITCODE END) * 100.0 / NULLIF(COUNT(DISTINCT CASE WHEN cs.QTY > 0 THEN i.ITCODE END), 0), 2) as GST_COVERAGE_PERCENT
        FROM SSMMHOS.ITEM i
        LEFT JOIN SSMMHOS.CURSTOCK cs ON i.ITCODE = cs.ITCODE
        LEFT JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        WHERE i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
    """
    
    result = execute_query(summary_query)
    if result['error']:
        print(f"✗ Error querying stock availability summary: {result['error']}")
        return
    
    # Write summary
    summary_file = analytics_dir / "stock_availability_summary.csv"
    with open(summary_file, 'w', newline='', encoding='utf-8') as f:
        if result['rows']:
            writer = csv.DictWriter(f, fieldnames=result['columns'])
            writer.writeheader()
            writer.writerows(result['rows'])
    
    if result['rows']:
        row = result['rows'][0]
        print(f"  ✓ Summary written to {summary_file}")
        print(f"    Total items: {row.get('TOTAL_ITEMS', 0):,}")
        print(f"    Items with stock: {row.get('ITEMS_WITH_STOCK', 0):,} ({row.get('STOCK_AVAILABILITY_PERCENT', 0)}%)")
        print(f"    Items without stock: {row.get('ITEMS_WITHOUT_STOCK', 0):,}")
        print(f"    Total stock quantity: {row.get('TOTAL_STOCK_QUANTITY', 0):,}")
        print(f"    Items with stock and GST: {row.get('ITEMS_WITH_STOCK_AND_GST', 0):,} ({row.get('GST_COVERAGE_PERCENT', 0)}% of items with stock)")
        print(f"    Items with stock and CESS: {row.get('ITEMS_WITH_STOCK_AND_CESS', 0):,}")
        print(f"    Items with stock and any tax: {row.get('ITEMS_WITH_STOCK_AND_ANY_TAX', 0):,}")
        print(f"    Items with stock but no tax: {row.get('ITEMS_WITH_STOCK_NO_TAX', 0):,}")
    
    # Detailed query by GST category
    detail_query = """
        SELECT 
            CASE 
                WHEN tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0 THEN 'No GST'
                WHEN tt.TAX_PERC > 0 AND tt.TAX_PERC <= 5 THEN 'GST 1-5%'
                WHEN tt.TAX_PERC > 5 AND tt.TAX_PERC <= 10 THEN 'GST 6-10%'
                WHEN tt.TAX_PERC > 10 AND tt.TAX_PERC <= 15 THEN 'GST 11-15%'
                WHEN tt.TAX_PERC > 15 THEN 'GST >15%'
            END as GST_CATEGORY,
            COUNT(DISTINCT i.ITCODE) as TOTAL_ITEMS,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 THEN i.ITCODE END) as ITEMS_WITH_STOCK,
            SUM(CASE WHEN cs.QTY > 0 THEN cs.QTY ELSE 0 END) as TOTAL_STOCK_QUANTITY,
            ROUND(COUNT(DISTINCT CASE WHEN cs.QTY > 0 THEN i.ITCODE END) * 100.0 / NULLIF(COUNT(DISTINCT i.ITCODE), 0), 2) as STOCK_AVAILABILITY_PERCENT
        FROM SSMMHOS.ITEM i
        LEFT JOIN SSMMHOS.CURSTOCK cs ON i.ITCODE = cs.ITCODE
        LEFT JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        WHERE i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
        GROUP BY 
            CASE 
                WHEN tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0 THEN 'No GST'
                WHEN tt.TAX_PERC > 0 AND tt.TAX_PERC <= 5 THEN 'GST 1-5%'
                WHEN tt.TAX_PERC > 5 AND tt.TAX_PERC <= 10 THEN 'GST 6-10%'
                WHEN tt.TAX_PERC > 10 AND tt.TAX_PERC <= 15 THEN 'GST 11-15%'
                WHEN tt.TAX_PERC > 15 THEN 'GST >15%'
            END
        ORDER BY 
            CASE 
                WHEN CASE 
                    WHEN tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0 THEN 'No GST'
                    WHEN tt.TAX_PERC > 0 AND tt.TAX_PERC <= 5 THEN 'GST 1-5%'
                    WHEN tt.TAX_PERC > 5 AND tt.TAX_PERC <= 10 THEN 'GST 6-10%'
                    WHEN tt.TAX_PERC > 10 AND tt.TAX_PERC <= 15 THEN 'GST 11-15%'
                    WHEN tt.TAX_PERC > 15 THEN 'GST >15%'
                END = 'No GST' THEN 0
                WHEN CASE 
                    WHEN tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0 THEN 'No GST'
                    WHEN tt.TAX_PERC > 0 AND tt.TAX_PERC <= 5 THEN 'GST 1-5%'
                    WHEN tt.TAX_PERC > 5 AND tt.TAX_PERC <= 10 THEN 'GST 6-10%'
                    WHEN tt.TAX_PERC > 10 AND tt.TAX_PERC <= 15 THEN 'GST 11-15%'
                    WHEN tt.TAX_PERC > 15 THEN 'GST >15%'
                END = 'GST 1-5%' THEN 1
                WHEN CASE 
                    WHEN tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0 THEN 'No GST'
                    WHEN tt.TAX_PERC > 0 AND tt.TAX_PERC <= 5 THEN 'GST 1-5%'
                    WHEN tt.TAX_PERC > 5 AND tt.TAX_PERC <= 10 THEN 'GST 6-10%'
                    WHEN tt.TAX_PERC > 10 AND tt.TAX_PERC <= 15 THEN 'GST 11-15%'
                    WHEN tt.TAX_PERC > 15 THEN 'GST >15%'
                END = 'GST 6-10%' THEN 2
                WHEN CASE 
                    WHEN tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0 THEN 'No GST'
                    WHEN tt.TAX_PERC > 0 AND tt.TAX_PERC <= 5 THEN 'GST 1-5%'
                    WHEN tt.TAX_PERC > 5 AND tt.TAX_PERC <= 10 THEN 'GST 6-10%'
                    WHEN tt.TAX_PERC > 10 AND tt.TAX_PERC <= 15 THEN 'GST 11-15%'
                    WHEN tt.TAX_PERC > 15 THEN 'GST >15%'
                END = 'GST 11-15%' THEN 3
                ELSE 4
            END
    """
    
    result = execute_query(detail_query)
    if result['error']:
        print(f"✗ Error querying stock availability by GST category: {result['error']}")
        return
    
    # Write detail by GST category
    detail_file = analytics_dir / "stock_availability_by_gst_category.csv"
    with open(detail_file, 'w', newline='', encoding='utf-8') as f:
        if result['rows']:
            writer = csv.DictWriter(f, fieldnames=result['columns'])
            writer.writeheader()
            writer.writerows(result['rows'])
    
    if result['rows']:
        print(f"  ✓ Detail by GST category written to {detail_file}")
        print(f"    Categories: {len(result['rows'])}")
        for row in result['rows']:
            print(f"      {row.get('GST_CATEGORY')}: {row.get('ITEMS_WITH_STOCK', 0):,} items with stock ({row.get('STOCK_AVAILABILITY_PERCENT', 0)}% of category)")


def export_location_stock_tax_analytics(analytics_dir: Path) -> None:
    """Export location-wise stock and tax statistics."""
    print("Exporting location stock and tax analytics...")
    
    query = """
        SELECT 
            cs.STOCKCODE,
            COALESCE(lm.DESCRIPTION, cs.STOCKCODE) AS LOCATION_NAME,
            COUNT(DISTINCT cs.ITCODE) as ITEMS_WITH_STOCK,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND tt.TAX_PERC IS NOT NULL AND tt.TAX_PERC > 0 THEN cs.ITCODE END) as ITEMS_WITH_STOCK_AND_TAX,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND i.CESSPER IS NOT NULL AND i.CESSPER > 0 THEN cs.ITCODE END) as ITEMS_WITH_STOCK_AND_CESS,
            COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND (tt.TAX_PERC IS NOT NULL AND tt.TAX_PERC > 0 OR i.CESSPER IS NOT NULL AND i.CESSPER > 0) THEN cs.ITCODE END) as ITEMS_WITH_STOCK_AND_ANY_TAX,
            SUM(cs.QTY) as TOTAL_STOCK_QUANTITY,
            ROUND(COUNT(DISTINCT CASE WHEN cs.QTY > 0 AND tt.TAX_PERC IS NOT NULL AND tt.TAX_PERC > 0 THEN cs.ITCODE END) * 100.0 / NULLIF(COUNT(DISTINCT cs.ITCODE), 0), 2) as TAX_COVERAGE_PERCENT
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
        LEFT JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        WHERE cs.QTY > 0
          AND i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
        GROUP BY cs.STOCKCODE, lm.DESCRIPTION
        ORDER BY ITEMS_WITH_STOCK DESC
    """
    
    result = execute_query(query)
    if result['error']:
        print(f"✗ Error querying location stock and tax analytics: {result['error']}")
        return
    
    output_file = analytics_dir / "location_stock_tax_analytics.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for location stock and tax analytics")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} locations to {output_file}")
    
    # Calculate totals
    total_items_with_stock = sum(row.get('ITEMS_WITH_STOCK', 0) or 0 for row in result['rows'])
    total_items_with_tax = sum(row.get('ITEMS_WITH_STOCK_AND_TAX', 0) or 0 for row in result['rows'])
    total_quantity = sum(row.get('TOTAL_STOCK_QUANTITY', 0) or 0 for row in result['rows'])
    
    print(f"    Total locations: {len(result['rows'])}")
    print(f"    Total items with stock across all locations: {total_items_with_stock:,}")
    print(f"    Total items with stock and tax across all locations: {total_items_with_tax:,}")
    print(f"    Total stock quantity: {total_quantity:,.0f}")
    
    # Top 5 locations by items with stock
    print(f"    Top 5 locations by items with stock:")
    for i, row in enumerate(result['rows'][:5], 1):
        location_name = row.get('LOCATION_NAME', row.get('STOCKCODE', 'UNKNOWN'))
        stockcode = row.get('STOCKCODE', 'UNKNOWN')
        items_with_stock = row.get('ITEMS_WITH_STOCK', 0) or 0
        items_with_tax = row.get('ITEMS_WITH_STOCK_AND_TAX', 0) or 0
        tax_percent = row.get('TAX_COVERAGE_PERCENT', 0) or 0
        print(f"      {i}. {location_name} ({stockcode}): {items_with_stock:,} items with stock, {items_with_tax:,} with tax ({tax_percent}%)")


def export_p1_items_without_gst(analytics_dir: Path) -> None:
    """Export all items in P1 location without GST information."""
    print("Exporting P1 location items without GST information...")
    
    query = """
        SELECT 
            cs.COMPANYCODE,
            cs.STOCKCODE,
            cs.ITCODE,
            i.ITNAME,
            cs.QTY as CURRENT_STOCK,
            i.TYPE,
            i.IS_ACTIVE,
            i.PRICE,
            i.PURCH_RATE,
            i.HSN_CODE,
            i.GSTPER as ITEM_GSTPER,
            i.CESSPER as ITEM_CESSPER,
            tt.TAX_PERC as TAX_TEMP1_TAX_PERC,
            i.TAXSEQ1,
            i.MANUFA,
            i.GENERIC,
            i.CATEGORY,
            i.PHARMCATG,
            (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE,
            COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        LEFT JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
        WHERE cs.STOCKCODE = 'P1'
          AND cs.QTY > 0
          AND (tt.TAX_PERC IS NULL OR tt.TAX_PERC = 0)
        ORDER BY cs.QTY DESC
    """
    
    result = execute_query(query)
    
    if result['error']:
        print(f"✗ Error querying P1 items without GST: {result['error']}")
        return
    
    output_file = analytics_dir / "p1_items_without_gst.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for P1 items without GST")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} items to {output_file}")
    print(f"    Total quantity: {sum(row.get('CURRENT_STOCK', 0) or 0 for row in result['rows']):,.0f}")
    print(f"    Total stock value: ₹{sum(row.get('STOCK_VALUE', 0) or 0 for row in result['rows']):,.2f}")
    
    # Additional statistics
    type_counts = {}
    for row in result['rows']:
        item_type = row.get('TYPE', 'UNKNOWN')
        type_counts[item_type] = type_counts.get(item_type, 0) + 1
    
    print(f"    Items by type:")
    for item_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
        type_name = 'Inventory/Medicine' if item_type == 'I' else 'Consumable' if item_type == 'C' else item_type
        print(f"      {type_name} ({item_type}): {count} items")
    
    # Check for items with HSN but no GST
    items_with_hsn = sum(1 for row in result['rows'] if row.get('HSN_CODE') and row.get('HSN_CODE').strip())
    items_without_hsn = len(result['rows']) - items_with_hsn
    print(f"    Items with HSN code: {items_with_hsn}")
    print(f"    Items without HSN code: {items_without_hsn}")


def export_items_with_12_percent_gst(analytics_dir: Path) -> None:
    """Export all items with 12% GST (or closest available rates: 13.5% and 14.5%)."""
    print("Exporting items with 12% GST (or closest available rates)...")
    
    # First, check what GST rates are available
    check_query = """
        SELECT DISTINCT tt.TAX_PERC, COUNT(DISTINCT i.ITCODE) as ITEM_COUNT
        FROM SSMMHOS.ITEM i
        INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        WHERE i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
          AND tt.TAX_PERC IS NOT NULL
          AND tt.TAX_PERC > 0
        GROUP BY tt.TAX_PERC
        ORDER BY tt.TAX_PERC
    """
    
    check_result = execute_query(check_query)
    if not check_result['error'] and check_result['rows']:
        print(f"    Available GST rates in database:")
        for row in check_result['rows']:
            print(f"      {row.get('TAX_PERC')}%: {row.get('ITEM_COUNT')} items")
    
    # Try to find items with exactly 12% GST first
    query_12 = """
        SELECT 
            cs.COMPANYCODE,
            cs.STOCKCODE,
            cs.ITCODE,
            i.ITNAME,
            cs.QTY as CURRENT_STOCK,
            i.TYPE,
            i.IS_ACTIVE,
            i.PRICE,
            i.PURCH_RATE,
            i.HSN_CODE,
            i.GSTPER as ITEM_GSTPER,
            i.CESSPER as ITEM_CESSPER,
            tt.TAX_PERC as TAX_TEMP1_TAX_PERC,
            i.TAXSEQ1,
            i.MANUFA,
            i.GENERIC,
            i.CATEGORY,
            i.PHARMCATG,
            (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE,
            COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
        WHERE cs.QTY > 0
          AND tt.TAX_PERC = 12
          AND i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
        ORDER BY cs.QTY DESC
    """
    
    result = execute_query(query_12)
    
    # If no items with exactly 12%, try closest rates (13.5% and 14.5%)
    if result['error']:
        print(f"✗ Error querying items with 12% GST: {result['error']}")
        return
    
    if not result['rows']:
        print(f"    No items found with exactly 12% GST")
        print(f"    Exporting items with closest GST rates (13.5% and 14.5%)...")
        
        query_closest = """
            SELECT 
                cs.COMPANYCODE,
                cs.STOCKCODE,
                cs.ITCODE,
                i.ITNAME,
                cs.QTY as CURRENT_STOCK,
                i.TYPE,
                i.IS_ACTIVE,
                i.PRICE,
                i.PURCH_RATE,
                i.HSN_CODE,
                i.GSTPER as ITEM_GSTPER,
                i.CESSPER as ITEM_CESSPER,
                tt.TAX_PERC as TAX_TEMP1_TAX_PERC,
                i.TAXSEQ1,
                i.MANUFA,
                i.GENERIC,
                i.CATEGORY,
                i.PHARMCATG,
                (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE,
                COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME
            FROM SSMMHOS.CURSTOCK cs
            INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
            INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
            LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
            WHERE cs.QTY > 0
              AND tt.TAX_PERC IN (13.5, 14.5)
              AND i.STORE = 'P'
              AND i.IS_ACTIVE = 'Y'
              AND i.ITNAME IS NOT NULL
              AND LENGTH(TRIM(i.ITNAME)) > 0
            ORDER BY tt.TAX_PERC, cs.QTY DESC
        """
        
        result = execute_query(query_closest)
        
        if result['error']:
            print(f"✗ Error querying items with closest GST rates: {result['error']}")
            return
    
    output_file = analytics_dir / "items_with_12_percent_gst.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for items with 12% GST or closest rates")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} items to {output_file}")
    print(f"    Total quantity: {sum(row.get('CURRENT_STOCK', 0) or 0 for row in result['rows']):,.0f}")
    print(f"    Total stock value: ₹{sum(row.get('STOCK_VALUE', 0) or 0 for row in result['rows']):,.2f}")
    
    # Additional statistics
    location_counts = {}
    type_counts = {}
    gst_rate_counts = {}
    for row in result['rows']:
        stockcode = row.get('STOCKCODE', 'UNKNOWN')
        location_counts[stockcode] = location_counts.get(stockcode, 0) + 1
        item_type = row.get('TYPE', 'UNKNOWN')
        type_counts[item_type] = type_counts.get(item_type, 0) + 1
        gst_rate = row.get('TAX_TEMP1_TAX_PERC', 0) or 0
        gst_rate_counts[gst_rate] = gst_rate_counts.get(gst_rate, 0) + 1
    
    print(f"    Items by GST rate:")
    for gst_rate, count in sorted(gst_rate_counts.items()):
        print(f"      {gst_rate}%: {count} items")
    
    print(f"    Items by location:")
    for stockcode, count in sorted(location_counts.items(), key=lambda x: x[1], reverse=True):
        location_name = next((row.get('LOCATION_NAME', stockcode) for row in result['rows'] if row.get('STOCKCODE') == stockcode), stockcode)
        print(f"      {location_name} ({stockcode}): {count} items")
    
    print(f"    Items by location:")
    for stockcode, count in sorted(location_counts.items(), key=lambda x: x[1], reverse=True):
        location_name = next((row.get('LOCATION_NAME', stockcode) for row in result['rows'] if row.get('STOCKCODE') == stockcode), stockcode)
        print(f"      {location_name} ({stockcode}): {count} items")
    
    print(f"    Items by type:")
    for item_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
        type_name = 'Inventory/Medicine' if item_type == 'I' else 'Consumable' if item_type == 'C' else item_type
        print(f"      {type_name} ({item_type}): {count} items")
    
    # Check for items with HSN
    items_with_hsn = sum(1 for row in result['rows'] if row.get('HSN_CODE') and row.get('HSN_CODE').strip())
    items_without_hsn = len(result['rows']) - items_with_hsn
    print(f"    Items with HSN code: {items_with_hsn}")
    print(f"    Items without HSN code: {items_without_hsn}")


def export_items_with_18_percent_gst(analytics_dir: Path) -> None:
    """Export all items with 18% GST (or closest available rates)."""
    print("Exporting items with 18% GST (or closest available rates)...")
    
    # First, check what GST rates are available
    check_query = """
        SELECT DISTINCT tt.TAX_PERC, COUNT(DISTINCT i.ITCODE) as ITEM_COUNT
        FROM SSMMHOS.ITEM i
        INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        WHERE i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
          AND tt.TAX_PERC IS NOT NULL
          AND tt.TAX_PERC > 0
        GROUP BY tt.TAX_PERC
        ORDER BY tt.TAX_PERC
    """
    
    check_result = execute_query(check_query)
    if not check_result['error'] and check_result['rows']:
        print(f"    Available GST rates in database:")
        for row in check_result['rows']:
            print(f"      {row.get('TAX_PERC')}%: {row.get('ITEM_COUNT')} items")
    
    # Try to find items with exactly 18% GST first
    query_18 = """
        SELECT 
            cs.COMPANYCODE,
            cs.STOCKCODE,
            cs.ITCODE,
            i.ITNAME,
            cs.QTY as CURRENT_STOCK,
            i.TYPE,
            i.IS_ACTIVE,
            i.PRICE,
            i.PURCH_RATE,
            i.HSN_CODE,
            i.GSTPER as ITEM_GSTPER,
            i.CESSPER as ITEM_CESSPER,
            tt.TAX_PERC as TAX_TEMP1_TAX_PERC,
            i.TAXSEQ1,
            i.MANUFA,
            i.GENERIC,
            i.CATEGORY,
            i.PHARMCATG,
            (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE,
            COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
        WHERE cs.QTY > 0
          AND tt.TAX_PERC = 18
          AND i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
        ORDER BY cs.QTY DESC
    """
    
    result = execute_query(query_18)
    
    # If no items with exactly 18%, try range around 18% (17-19%)
    if result['error']:
        print(f"✗ Error querying items with 18% GST: {result['error']}")
        return
    
    if not result['rows']:
        print(f"    No items found with exactly 18% GST")
        print(f"    Checking for items with GST in 17-19% range...")
        
        query_range = """
            SELECT 
                cs.COMPANYCODE,
                cs.STOCKCODE,
                cs.ITCODE,
                i.ITNAME,
                cs.QTY as CURRENT_STOCK,
                i.TYPE,
                i.IS_ACTIVE,
                i.PRICE,
                i.PURCH_RATE,
                i.HSN_CODE,
                i.GSTPER as ITEM_GSTPER,
                i.CESSPER as ITEM_CESSPER,
                tt.TAX_PERC as TAX_TEMP1_TAX_PERC,
                i.TAXSEQ1,
                i.MANUFA,
                i.GENERIC,
                i.CATEGORY,
                i.PHARMCATG,
                (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE,
                COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME
            FROM SSMMHOS.CURSTOCK cs
            INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
            INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
            LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
            WHERE cs.QTY > 0
              AND tt.TAX_PERC BETWEEN 17 AND 19
              AND i.STORE = 'P'
              AND i.IS_ACTIVE = 'Y'
              AND i.ITNAME IS NOT NULL
              AND LENGTH(TRIM(i.ITNAME)) > 0
            ORDER BY tt.TAX_PERC, cs.QTY DESC
        """
        
        result = execute_query(query_range)
        
        if result['error']:
            print(f"✗ Error querying items with GST in 17-19% range: {result['error']}")
            return
        
        # If still no items, export highest available rates (14.5% is the highest)
        if not result['rows']:
            print(f"    No items found with GST in 17-19% range")
            print(f"    Exporting items with highest available GST rate (14.5%)...")
            
            query_highest = """
                SELECT 
                    cs.COMPANYCODE,
                    cs.STOCKCODE,
                    cs.ITCODE,
                    i.ITNAME,
                    cs.QTY as CURRENT_STOCK,
                    i.TYPE,
                    i.IS_ACTIVE,
                    i.PRICE,
                    i.PURCH_RATE,
                    i.HSN_CODE,
                    i.GSTPER as ITEM_GSTPER,
                    i.CESSPER as ITEM_CESSPER,
                    tt.TAX_PERC as TAX_TEMP1_TAX_PERC,
                    i.TAXSEQ1,
                    i.MANUFA,
                    i.GENERIC,
                    i.CATEGORY,
                    i.PHARMCATG,
                    (cs.QTY * COALESCE(i.PRICE, 0)) as STOCK_VALUE,
                    COALESCE(lm.DESCRIPTION, cs.STOCKCODE) as LOCATION_NAME
                FROM SSMMHOS.CURSTOCK cs
                INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
                INNER JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
                LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
                WHERE cs.QTY > 0
                  AND tt.TAX_PERC = 14.5
                  AND i.STORE = 'P'
                  AND i.IS_ACTIVE = 'Y'
                  AND i.ITNAME IS NOT NULL
                  AND LENGTH(TRIM(i.ITNAME)) > 0
                ORDER BY cs.QTY DESC
            """
            
            result = execute_query(query_highest)
            
            if result['error']:
                print(f"✗ Error querying items with highest GST rate: {result['error']}")
                return
    
    output_file = analytics_dir / "items_with_18_percent_gst.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for items with 18% GST or closest rates")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} items to {output_file}")
    print(f"    Total quantity: {sum(row.get('CURRENT_STOCK', 0) or 0 for row in result['rows']):,.0f}")
    print(f"    Total stock value: ₹{sum(row.get('STOCK_VALUE', 0) or 0 for row in result['rows']):,.2f}")
    
    # Additional statistics
    location_counts = {}
    type_counts = {}
    gst_rate_counts = {}
    for row in result['rows']:
        stockcode = row.get('STOCKCODE', 'UNKNOWN')
        location_counts[stockcode] = location_counts.get(stockcode, 0) + 1
        item_type = row.get('TYPE', 'UNKNOWN')
        type_counts[item_type] = type_counts.get(item_type, 0) + 1
        gst_rate = row.get('TAX_TEMP1_TAX_PERC', 0) or 0
        gst_rate_counts[gst_rate] = gst_rate_counts.get(gst_rate, 0) + 1
    
    print(f"    Items by GST rate:")
    for gst_rate, count in sorted(gst_rate_counts.items()):
        print(f"      {gst_rate}%: {count} items")
    
    print(f"    Items by location:")
    for stockcode, count in sorted(location_counts.items(), key=lambda x: x[1], reverse=True):
        location_name = next((row.get('LOCATION_NAME', stockcode) for row in result['rows'] if row.get('STOCKCODE') == stockcode), stockcode)
        print(f"      {location_name} ({stockcode}): {count} items")
    
    print(f"    Items by type:")
    for item_type, count in sorted(type_counts.items(), key=lambda x: x[1], reverse=True):
        type_name = 'Inventory/Medicine' if item_type == 'I' else 'Consumable' if item_type == 'C' else item_type
        print(f"      {type_name} ({item_type}): {count} items")
    
    # Check for items with HSN
    items_with_hsn = sum(1 for row in result['rows'] if row.get('HSN_CODE') and row.get('HSN_CODE').strip())
    items_without_hsn = len(result['rows']) - items_with_hsn
    print(f"    Items with HSN code: {items_with_hsn}")
    print(f"    Items without HSN code: {items_without_hsn}")


def export_stock_by_batch_with_tax(analytics_dir: Path) -> None:
    """Export current stock by location and batch with tax configuration (CGST/SGST/IGST)."""
    print("Exporting stock by batch with tax configuration...")
    
    query = """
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
        ORDER BY sbt.ITCODE, sbt.STOCKCODE, sbt.BATCH_CODE
    """
    
    result = execute_query(query)
    
    if result['error']:
        print(f"✗ Error querying stock by batch with tax: {result['error']}")
        return
    
    output_file = analytics_dir / "stock_by_batch_with_tax.csv"
    
    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        if not result['rows']:
            print(f"  No data found for stock by batch with tax")
            return
        
        writer = csv.DictWriter(f, fieldnames=result['columns'])
        writer.writeheader()
        writer.writerows(result['rows'])
    
    print(f"  ✓ Exported {len(result['rows'])} batch records to {output_file}")
    
    # Calculate statistics
    total_stock = sum(row.get('CURRENT_STOCK', 0) or 0 for row in result['rows'])
    unique_items = len(set(row.get('ITCODE') for row in result['rows']))
    unique_locations = len(set(row.get('STOCKCODE') for row in result['rows']))
    unique_batches = len(set((row.get('ITCODE'), row.get('STOCKCODE'), row.get('BATCH_CODE')) for row in result['rows']))
    
    print(f"    Total stock quantity: {total_stock:,.0f}")
    print(f"    Unique items: {unique_items:,}")
    print(f"    Unique locations: {unique_locations:,}")
    print(f"    Unique item-location-batch combinations: {unique_batches:,}")
    
    # Tax statistics
    items_with_cgst_sgst = sum(1 for row in result['rows'] 
                              if (row.get('CGST_PERCENT') or 0) > 0 and (row.get('SGST_PERCENT') or 0) > 0)
    items_with_igst = sum(1 for row in result['rows'] if (row.get('IGST_PERCENT') or 0) > 0)
    items_with_no_tax = sum(1 for row in result['rows'] 
                           if (row.get('CGST_PERCENT') or 0) == 0 and (row.get('SGST_PERCENT') or 0) == 0 and (row.get('IGST_PERCENT') or 0) == 0)
    
    print(f"    Batches with CGST+SGST: {items_with_cgst_sgst:,}")
    print(f"    Batches with IGST: {items_with_igst:,}")
    print(f"    Batches with no tax: {items_with_no_tax:,}")
    
    # Top 5 locations by stock quantity
    location_stock = {}
    for row in result['rows']:
        location = row.get('LOCATION_NAME', row.get('STOCKCODE', 'UNKNOWN'))
        stock = row.get('CURRENT_STOCK', 0) or 0
        location_stock[location] = location_stock.get(location, 0) + stock
    
    print(f"    Top 5 locations by stock quantity:")
    for i, (location, stock) in enumerate(sorted(location_stock.items(), key=lambda x: x[1], reverse=True)[:5], 1):
        print(f"      {i}. {location}: {stock:,.0f} units")


def main():
    """Main execution function."""
    print("=" * 60)
    print("Inventory Analytics Export")
    print("=" * 60)
    print()
    
    try:
        analytics_dir = ensure_analytics_dir()
        print(f"Output directory: {analytics_dir}")
        print()
        
        # Export analytics
        export_fltc_items(analytics_dir)
        print()
        export_items_without_hsn(analytics_dir)
        print()
        export_location_summary(analytics_dir)
        print()
        export_stock_availability_analytics(analytics_dir)
        print()
        export_location_stock_tax_analytics(analytics_dir)
        print()
        export_p1_items_without_gst(analytics_dir)
        print()
        export_items_with_12_percent_gst(analytics_dir)
        print()
        export_items_with_18_percent_gst(analytics_dir)
        print()
        export_stock_by_batch_with_tax(analytics_dir)
        print()
        
        print("=" * 60)
        print("✓ Analytics export completed successfully")
        print("=" * 60)
        
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

