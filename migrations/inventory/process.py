#!/usr/bin/env python3
"""
Inventory Migration Process

This script:
1. Loads YAML specifications
2. Queries source database for inventory data
3. Performs transformations
4. Generates SQL INSERT statements for PostgreSQL
5. Creates ResourceCategory, ProductKnowledge, Product, InventoryItem, ChargeItemDefinition, and FacilityLocation
"""

import os
import sys
import json
import yaml
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from decimal import Decimal

# Add project root to path for database utilities
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import shared database query utility
from core.db_query import execute_query

# Facility ID - must be set in environment or provided
FACILITY_ID = int(os.getenv("FACILITY_ID", "1"))  # Default to 1, should be overridden

def load_yaml(filepath: Path) -> Dict[str, Any]:
    """Load and parse a YAML file."""
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)

def sql_escape_string(value: str) -> str:
    """Escape string for SQL insertion."""
    if value is None:
        return 'NULL'
    # Replace single quotes with double single quotes
    escaped = str(value).replace("'", "''")
    return f"'{escaped}'"

def sql_format_value(value: Any, field_type: str) -> str:
    """Format a value for SQL insertion based on field type."""
    if value is None:
        return 'NULL'
    
    if field_type == 'uuid':
        if isinstance(value, uuid.UUID):
            return f"'{str(value)}'"
        return f"'{str(uuid.uuid4())}'"
    elif field_type == 'string' or field_type == 'text':
        return sql_escape_string(value)
    elif field_type == 'integer' or field_type == 'number':
        try:
            return str(int(value))
        except (ValueError, TypeError):
            return 'NULL'
    elif field_type == 'float':
        try:
            return str(float(value))
        except (ValueError, TypeError):
            return 'NULL'
    elif field_type == 'boolean':
        if isinstance(value, bool):
            return 'TRUE' if value else 'FALSE'
        if isinstance(value, str):
            return 'TRUE' if value.upper() in ('Y', 'YES', '1', 'TRUE') else 'FALSE'
        return 'FALSE'
    elif field_type == 'date':
        if isinstance(value, date):
            return f"'{value.isoformat()}'"
        if isinstance(value, datetime):
            return f"'{value.date().isoformat()}'"
        if isinstance(value, str):
            try:
                dt = datetime.strptime(value[:10], '%Y-%m-%d')
                return f"'{dt.date().isoformat()}'"
            except:
                return 'NULL'
        return 'NULL'
    elif field_type == 'datetime':
        if isinstance(value, datetime):
            return f"'{value.isoformat()}'"
        if isinstance(value, date):
            return f"'{value.isoformat()} 00:00:00'"
        if isinstance(value, str):
            try:
                dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
                return f"'{dt.isoformat()}'"
            except:
                return 'NULL'
        return 'NULL'
    elif field_type == 'json':
        if isinstance(value, (dict, list)):
            return sql_escape_string(json.dumps(value, default=str))
        if isinstance(value, str):
            try:
                json.loads(value)
                return sql_escape_string(value)
            except:
                return sql_escape_string(json.dumps(value))
        return sql_escape_string(json.dumps(value))
    else:
        return sql_escape_string(str(value))

def generate_uuid_from_string(seed: str) -> uuid.UUID:
    """Generate deterministic UUID from a string seed."""
    return uuid.uuid5(uuid.NAMESPACE_OID, seed)

def split_igst_to_cgst_sgst(igst_per: Optional[float]) -> Tuple[float, float]:
    """Split IGST percentage equally into CGST and SGST."""
    if igst_per is None or igst_per == 0:
        return 0.0, 0.0
    half = igst_per / 2.0
    return half, half

def get_price_components(selling_price: Optional[float], purchase_rate: Optional[float],
                         packing: Optional[float], cgst_per: Optional[float], 
                         sgst_per: Optional[float], igst_per: Optional[float]) -> List[Dict[str, Any]]:
    """Create price components array with base_price, purchase_price, mrp, CGST and SGST."""
    components = []
    
    # Base price (selling_price)
    if selling_price is not None and selling_price > 0:
        components.append({
            "monetary_component_type": "base",
            "code": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "base_price", "display": "Base Price"},
            "amount": float(selling_price)
        })
    
    # Purchase price (purchase_rate)
    if purchase_rate is not None and purchase_rate > 0:
        components.append({
            "monetary_component_type": "informational",
            "code": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "purchase_price", "display": "Purchase Price"},
            "amount": float(purchase_rate)
        })
    
    # MRP (selling_price * packing)
    if selling_price is not None and packing is not None and selling_price > 0 and packing > 0:
        mrp = float(selling_price) * float(packing)
        components.append({
            "monetary_component_type": "informational",
            "code": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "mrp", "display": "Maximum Retail Price"},
            "amount": mrp
        })
    
    # Calculate CGST and SGST factors
    cgst_factor = 0.0
    sgst_factor = 0.0
    
    # If IGST exists and CGST/SGST don't, split IGST
    if (igst_per is not None and igst_per > 0) and \
       ((cgst_per is None or cgst_per == 0) and (sgst_per is None or sgst_per == 0)):
        cgst_factor, sgst_factor = split_igst_to_cgst_sgst(igst_per)
        cgst_factor = cgst_factor / 100.0
        sgst_factor = sgst_factor / 100.0
    else:
        # Use CGST and SGST if available
        if cgst_per is not None and cgst_per > 0:
            cgst_factor = cgst_per / 100.0
        if sgst_per is not None and sgst_per > 0:
            sgst_factor = sgst_per / 100.0
    
    # Add CGST component
    components.append({
        "monetary_component_type": "tax",
        "code": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "CGST", "display": "Central GST"},
        "factor": cgst_factor
    })
    
    # Add SGST component
    components.append({
        "monetary_component_type": "tax",
        "code": {"system": "http://terminology.hl7.org/CodeSystem/v3-ActCode", "code": "SGST", "display": "State GST"},
        "factor": sgst_factor
    })
    
    return components

def fetch_resource_categories() -> List[Dict[str, Any]]:
    """Fetch pharmaceutical categories from PHARMCATG_MAS."""
    query = """
        SELECT 
            PHARMCATG,
            PHARMCATG_NAME,
            TEMP,
            INDIVIDUAL_BILL
        FROM SSMMHOS.PHARMCATG_MAS
        ORDER BY PHARMCATG
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Error fetching resource categories: {result['error']}")
    return result['rows']

def fetch_items_with_stock() -> List[Dict[str, Any]]:
    """Fetch items that have stock in CURSTOCK (STOCKCODE='P1', QTY > 0)."""
    query = """
        SELECT DISTINCT
            i.ITCODE,
            i.ITNAME,
            i.PHARMCATG,
            i.HSN_CODE,
            i.MANUFA,
            i.GENERIC,
            i.PACKING,
            i.ROUTE_CODE,
            i.DOSAGE,
            i.VOLUME,
            cs.QTY as STOCK_QTY
        FROM SSMMHOS.ITEM i
        INNER JOIN SSMMHOS.CURSTOCK cs ON i.ITCODE = cs.ITCODE
        WHERE cs.STOCKCODE = 'P1'
          AND cs.QTY > 0
        ORDER BY i.ITCODE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Error fetching items: {result['error']}")
    return result['rows']

def fetch_phtrans_for_item(itcode: int, stockcode: str = 'P1') -> List[Dict[str, Any]]:
    """Fetch last billed PHTRANS2 records for an item (TRANSTYPE='PP', STOCKCODE, not cancelled)."""
    query = f"""
        SELECT 
            TRANS2NO,
            BILLDATE,
            ITCODE,
            QTY,
            RATE,
            SELLING_PRICE,
            BATCH_CODE,
            EXPR_DATE,
            MRP,
            PACKING,
            CGST_PER,
            SGST_PER,
            IGST_PER,
            CGST_AMOUNT,
            SGST_AMOUNT,
            IGST_AMOUNT,
            STOCKCODE
        FROM SSMMHOS.PHTRANS2
        WHERE TRANSTYPE = 'PP'
          AND STOCKCODE = '{stockcode}'
          AND ITCODE = {itcode}
          AND (ISCANCEL IS NULL OR ISCANCEL != 'Y')
        ORDER BY BILLDATE DESC, TRANS2NO DESC
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Error fetching PHTRANS2 for ITCODE {itcode} and STOCKCODE {stockcode}: {result['error']}")
    return result['rows']

def fetch_phtrans_with_fallback(itcode: int) -> List[Dict[str, Any]]:
    """Fetch PHTRANS2 records, trying P1 first, then M1 as fallback."""
    # Try P1 first
    p1_records = fetch_phtrans_for_item(itcode, 'P1')
    if p1_records:
        return p1_records
    
    # Fallback to M1
    m1_records = fetch_phtrans_for_item(itcode, 'M1')
    if m1_records:
        print(f"   Using M1 fallback for ITCODE {itcode}")
        return m1_records
    
    return []

def process_migration():
    """Main migration processing function."""
    migration_dir = Path(__file__).parent
    output_dir = migration_dir / "output"
    output_dir.mkdir(exist_ok=True)
    
    # Load specifications
    source_meta = load_yaml(migration_dir / "source_meta.yml")
    output_spec = load_yaml(migration_dir / "output.yml")
    
    print("Starting inventory migration...")
    print(f"Facility ID: {FACILITY_ID}")
    
    # Storage for all records
    resource_categories = []
    product_knowledge_records = []
    facility_locations = []
    charge_item_definitions = []
    products = []
    inventory_items = []
    supply_deliveries = []
    
    # Lookup maps (external_id -> id)
    category_lookup = {}  # PHARMCATG -> external_id -> id
    product_knowledge_lookup = {}  # ITCODE -> external_id -> id
    charge_item_lookup = {}  # ITCODE -> external_id -> id
    location_lookup = {}  # location name -> external_id -> id
    product_lookup = {}  # (ITCODE, BATCH_CODE, TRANS2NO) -> external_id -> id
    inventory_item_lookup = {}  # inventory_item external_id -> id
    
    # ID counters (start from 1)
    category_id_counter = 1
    location_id_counter = 1
    product_knowledge_id_counter = 1
    charge_item_id_counter = 1
    product_id_counter = 1
    inventory_item_id_counter = 1
    supply_delivery_id_counter = 1
    
    # Step 1: Create ResourceCategory from PHARMCATG_MAS
    print("\n1. Processing ResourceCategory from PHARMCATG_MAS...")
    pharmcatg_records = fetch_resource_categories()
    for record in pharmcatg_records:
        pharmcatg = record['PHARMCATG']
        pharmcatg_name = record.get('PHARMCATG_NAME', f"Category {pharmcatg}")
        
        external_id = generate_uuid_from_string(f"resource-category-{pharmcatg}")
        category_id = category_id_counter
        category_id_counter += 1
        category_lookup[pharmcatg] = {'external_id': str(external_id), 'id': category_id}
        
        resource_categories.append({
            'id': category_id,
            'external_id': str(external_id),
            'facility_id': FACILITY_ID,
            'resource_type': 'ProductKnowledge',
            'resource_sub_type': 'ProductKnowledge',
            'title': pharmcatg_name or f"Category {pharmcatg}",
            'slug': str(pharmcatg),
            'description': None
        })
    
    print(f"   Created {len(resource_categories)} ResourceCategory records")
    
    # Step 2: Create FacilityLocation - Ground Floor (parent) and Main Pharmacy (child)
    print("\n2. Creating FacilityLocation records...")
    
    # Ground Floor (parent)
    ground_floor_external_id = generate_uuid_from_string("location-ground-floor")
    ground_floor_id = location_id_counter
    location_id_counter += 1
    location_lookup['Ground Floor'] = {'external_id': str(ground_floor_external_id), 'id': ground_floor_id}
    facility_locations.append({
        'id': ground_floor_id,
        'external_id': str(ground_floor_external_id),
        'facility_id': FACILITY_ID,
        'status': 'active',
        'operational_status': 'operational',
        'name': 'Ground Floor',
        'description': 'Ground Floor',
        'mode': 'instance',
        'location_type': {},
        'form': 'room',
        'parent_id': None
    })
    
    # Main Pharmacy (child)
    main_pharmacy_external_id = generate_uuid_from_string("location-main-pharmacy")
    main_pharmacy_id = location_id_counter
    location_id_counter += 1
    location_lookup['Main Pharmacy'] = {'external_id': str(main_pharmacy_external_id), 'id': main_pharmacy_id}
    facility_locations.append({
        'id': main_pharmacy_id,
        'external_id': str(main_pharmacy_external_id),
        'facility_id': FACILITY_ID,
        'status': 'active',
        'operational_status': 'operational',
        'name': 'Main Pharmacy',
        'description': 'Main Pharmacy',
        'mode': 'instance',
        'location_type': {},
        'form': 'room',
        'parent_id': ground_floor_id  # Direct ID reference
    })
    
    print(f"   Created {len(facility_locations)} FacilityLocation records")
    
    # Step 3: Create ProductKnowledge from ITEM (for items with stock)
    print("\n3. Processing ProductKnowledge from ITEM...")
    items_with_stock = fetch_items_with_stock()
    
    for item in items_with_stock:
        itcode = item['ITCODE']
        itname = item.get('ITNAME', f"Item {itcode}")
        pharmcatg = item.get('PHARMCATG')
        hsn_code = item.get('HSN_CODE')
        
        external_id = generate_uuid_from_string(f"product-knowledge-{itcode}")
        product_knowledge_id = product_knowledge_id_counter
        product_knowledge_id_counter += 1
        product_knowledge_lookup[itcode] = {'external_id': str(external_id), 'id': product_knowledge_id}
        
        # Build names array
        names = []
        if item.get('MANUFA'):
            names.append(item['MANUFA'])
        if item.get('GENERIC'):
            names.append(item['GENERIC'])
        
        # Build code JSON
        code = {}
        if hsn_code:
            code['HSN_CODE'] = hsn_code
        
        # Build definitional JSON
        definitional = {}
        if item.get('PACKING'):
            definitional['packing'] = item['PACKING']
        if item.get('ROUTE_CODE'):
            definitional['route_code'] = item['ROUTE_CODE']
        if item.get('DOSAGE'):
            definitional['dosage'] = item['DOSAGE']
        if item.get('VOLUME'):
            definitional['volume'] = item['VOLUME']
        
        # Get category ID
        category_id = category_lookup.get(pharmcatg, {}).get('id') if pharmcatg else None
        
        product_knowledge_records.append({
            'id': product_knowledge_id,
            'external_id': str(external_id),
            'facility_id': FACILITY_ID,
            'slug': str(itcode),
            'alternate_identifier': str(itcode),
            'status': 'active',
            'product_type': 'medication',
            'code': code if code else None,
            'name': itname,
            'names': names if names else None,
            'storage_guidelines': [],
            'definitional': definitional if definitional else None,
            'base_unit': {},
            'category_id': category_id
        })
    
    print(f"   Created {len(product_knowledge_records)} ProductKnowledge records")
    
    # Step 4: For each item, create ChargeItemDefinition, Products, and InventoryItems
    print("\n4. Processing Products, InventoryItems, and ChargeItemDefinitions...")
    
    main_pharmacy_id = location_lookup['Main Pharmacy']['id']
    
    # Track total inventory value for sanity check
    total_inventory_value = 0.0
    
    for item in items_with_stock:
        itcode = item['ITCODE']
        itname = item.get('ITNAME', f"Item {itcode}")
        stock_qty = float(item['STOCK_QTY'])
        pharmcatg = item.get('PHARMCATG')
        
        # Get ProductKnowledge ID
        product_knowledge_id = product_knowledge_lookup[itcode]['id']
        
        # Get category ID
        category_id = category_lookup.get(pharmcatg, {}).get('id') if pharmcatg else None
        
        # Create ChargeItemDefinition (one per ITCODE)
        charge_item_external_id = generate_uuid_from_string(f"charge-item-{itcode}")
        charge_item_id = charge_item_id_counter
        charge_item_id_counter += 1
        charge_item_lookup[itcode] = {'external_id': str(charge_item_external_id), 'id': charge_item_id}
        
        # Get tax info from first PHTRANS2 record (most recent)
        # Try P1 first, fallback to M1 if needed
        phtrans_records = fetch_phtrans_with_fallback(itcode)
        if phtrans_records:
            first_trans = phtrans_records[0]
            selling_price = first_trans.get('SELLING_PRICE')
            purchase_rate = first_trans.get('RATE')
            packing = first_trans.get('PACKING')
            cgst_per = first_trans.get('CGST_PER')
            sgst_per = first_trans.get('SGST_PER')
            igst_per = first_trans.get('IGST_PER')
        else:
            selling_price = None
            purchase_rate = None
            packing = None
            cgst_per = None
            sgst_per = None
            igst_per = None
        
        price_components = get_price_components(selling_price, purchase_rate, packing, cgst_per, sgst_per, igst_per)
        
        charge_item_definitions.append({
            'id': charge_item_id,
            'external_id': str(charge_item_external_id),
            'facility_id': FACILITY_ID,
            'version': 1,
            'status': 'active',
            'title': itname,
            'slug': str(itcode),
            'derived_from_uri': None,
            'description': None,
            'purpose': None,
            'price_components': price_components,
            'category_id': category_id
        })
        
        # Process PHTRANS2 records to create Products and InventoryItems
        # Each batch gets its own Product and InventoryItem
        # Filter out expired stock (expiration date before 2026-01-01)
        remaining_qty = stock_qty
        expiry_cutoff_date = datetime(2026, 1, 1).date()
        
        for trans in phtrans_records:
            if remaining_qty <= 0:
                break
            
            trans2no = trans['TRANS2NO']
            batch_code = trans.get('BATCH_CODE', '')
            qty = float(trans.get('QTY', 0))
            expr_date = trans.get('EXPR_DATE')
            
            # Skip expired stock (expiration date before 2026-01-01)
            if expr_date:
                # Convert expr_date to date if it's a datetime or string
                if isinstance(expr_date, datetime):
                    expr_date_obj = expr_date.date()
                elif isinstance(expr_date, str):
                    try:
                        expr_date_obj = datetime.strptime(expr_date[:10], '%Y-%m-%d').date()
                    except:
                        expr_date_obj = None
                elif isinstance(expr_date, date):
                    expr_date_obj = expr_date
                else:
                    expr_date_obj = None
                
                # Skip if expired before cutoff date
                if expr_date_obj and expr_date_obj < expiry_cutoff_date:
                    continue  # Skip this expired transaction
            
            # Create Product (one per unique batch/transaction)
            product_key = (itcode, batch_code, trans2no)
            if product_key not in product_lookup:
                product_external_id = generate_uuid_from_string(f"product-{itcode}-{batch_code}-{trans2no}")
                product_id = product_id_counter
                product_id_counter += 1
                product_lookup[product_key] = {'external_id': str(product_external_id), 'id': product_id}
                
                # Build batch JSON
                batch_json = {'batch_code': batch_code}
                if expr_date:
                    batch_json['expiration_date'] = str(expr_date)
                
                products.append({
                    'id': product_id,
                    'external_id': str(product_external_id),
                    'facility_id': FACILITY_ID,
                    'product_knowledge_id': product_knowledge_id,
                    'charge_item_definition_id': charge_item_id,
                    'status': 'active',
                    'product_type': 'medication',
                    'batch': batch_json,
                    'expiration_date': expr_date,
                    'extensions': {}
                })
            else:
                product_id = product_lookup[product_key]['id']
                product_external_id = product_lookup[product_key]['external_id']
            
            # Create InventoryItem
            # Use the quantity from transaction, but cap at remaining_qty
            inventory_qty = min(qty, remaining_qty)
            
            # Track inventory value (qty * rate)
            rate = float(trans.get('RATE', 0) or 0)
            inventory_value = inventory_qty * rate
            total_inventory_value += inventory_value
            
            # Each Product gets its own InventoryItem (unique by product+location)
            # Generate unique external_id for each inventory item
            inventory_item_external_id = generate_uuid_from_string(
                f"inventory-item-{product_external_id}-{main_pharmacy_id}"
            )
            inventory_item_id = inventory_item_id_counter
            inventory_item_id_counter += 1
            inventory_item_lookup[str(inventory_item_external_id)] = inventory_item_id
            
            # Get packing size for SupplyDelivery creation
            packing_size = float(trans.get('PACKING', 1) or 1)
            
            inventory_items.append({
                'id': inventory_item_id,
                'external_id': str(inventory_item_external_id),
                'location_id': main_pharmacy_id,
                'product_id': product_id,
                'status': 'available',
                'net_content': inventory_qty
            })
            
            # Create SupplyDelivery for this InventoryItem
            supplied_item_quantity = inventory_qty
            supplied_item_pack_quantity = int(supplied_item_quantity / packing_size) if packing_size > 0 else 0
            
            supply_delivery_external_id = generate_uuid_from_string(
                f"supply-delivery-{inventory_item_external_id}"
            )
            
            supply_deliveries.append({
                'id': supply_delivery_id_counter,
                'external_id': str(supply_delivery_external_id),
                'status': 'completed',
                'supplied_item_pack_size': int(packing_size) if packing_size > 0 else None,
                'supplied_item_quantity': supplied_item_quantity,
                'supplied_item_pack_quantity': supplied_item_pack_quantity if supplied_item_pack_quantity > 0 else None,
                'supplied_inventory_item_id': inventory_item_id,
                'supplied_item_condition': 'normal',
                'delivery_type': 'product',
                'order_id': None,  # No delivery order for initial stock
                'extensions': {}
            })
            supply_delivery_id_counter += 1
            
            remaining_qty -= inventory_qty
        
        if remaining_qty > 0:
            print(f"   Warning: ITCODE {itcode} has remaining QTY {remaining_qty} not covered by transactions")
    
    print(f"   Created {len(charge_item_definitions)} ChargeItemDefinition records")
    print(f"   Created {len(products)} Product records")
    print(f"   Created {len(inventory_items)} InventoryItem records")
    print(f"   Created {len(supply_deliveries)} SupplyDelivery records")
    
    # Step 5: Generate SQL files
    print("\n5. Generating SQL files...")
    
    generate_sql_file(
        output_dir / "resource_categories.sql",
        "emr_resourcecategory",
        resource_categories,
        output_spec['output']['datasets'][0]['fields']
    )
    
    generate_sql_file(
        output_dir / "facility_locations.sql",
        "emr_facilitylocation",
        facility_locations,
        output_spec['output']['datasets'][2]['fields']
    )
    
    generate_sql_file(
        output_dir / "product_knowledge.sql",
        "emr_productknowledge",
        product_knowledge_records,
        output_spec['output']['datasets'][1]['fields']
    )
    
    generate_sql_file(
        output_dir / "charge_item_definitions.sql",
        "emr_chargeitemdefinition",
        charge_item_definitions,
        output_spec['output']['datasets'][5]['fields']
    )
    
    generate_sql_file(
        output_dir / "products.sql",
        "emr_product",
        products,
        output_spec['output']['datasets'][3]['fields']
    )
    
    generate_sql_file(
        output_dir / "inventory_items.sql",
        "emr_inventoryitem",
        inventory_items,
        output_spec['output']['datasets'][4]['fields']
    )
    
    generate_sql_file(
        output_dir / "supply_deliveries.sql",
        "emr_supplydelivery",
        supply_deliveries,
        output_spec['output']['datasets'][6]['fields']
    )
    
    # Generate combined file
    print("\n6. Generating combined SQL file...")
    generate_combined_sql(output_dir)
    
    print("\nMigration completed successfully!")
    print(f"Total records:")
    print(f"  ResourceCategory: {len(resource_categories)}")
    print(f"  FacilityLocation: {len(facility_locations)}")
    print(f"  ProductKnowledge: {len(product_knowledge_records)}")
    print(f"  ChargeItemDefinition: {len(charge_item_definitions)}")
    print(f"  Product: {len(products)}")
    print(f"  InventoryItem: {len(inventory_items)}")
    print(f"  SupplyDelivery: {len(supply_deliveries)}")
    print(f"\nSanity Check - Total Inventory Value:")
    print(f"  Total Value (QTY * RATE): {total_inventory_value:,.2f}")

def generate_sql_file(filepath: Path, table_name: str, records: List[Dict], 
                     fields_spec: List[Dict], *lookups):
    """Generate SQL INSERT statements for a table with direct ID references."""
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(f"-- {table_name} INSERT statements\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n")
        f.write(f"-- Total records: {len(records)}\n\n")
        
        for record in records:
            # Build column and value lists
            columns = []
            values = []
            
            for field_spec in fields_spec:
                field_name = field_spec['name']
                field_type = field_spec['type']
                
                # Skip internal fields (prefixed with _)
                if field_name.startswith('_'):
                    continue
                
                # Use direct ID if available in record
                if field_name in record:
                    value = record[field_name]
                    
                    # Handle JSON fields
                    if field_type == 'json' and isinstance(value, (dict, list)):
                        value = json.dumps(value, default=str)
                    
                    columns.append(field_name)
                    values.append(sql_format_value(value, field_type))
            
            if columns:
                columns_str = ', '.join(columns)
                values_str = ', '.join(values)
                f.write(f"INSERT INTO {table_name} ({columns_str}) VALUES ({values_str});\n")
        
        f.write(f"\n-- End of {table_name} INSERT statements\n")

def generate_combined_sql(output_dir: Path):
    """Generate a combined SQL file with all INSERT statements in order."""
    combined_file = output_dir / "all_migration.sql"
    
    files_order = [
        "resource_categories.sql",
        "facility_locations.sql",
        "product_knowledge.sql",
        "charge_item_definitions.sql",
        "products.sql",
        "inventory_items.sql",
        "supply_deliveries.sql"
    ]
    
    with open(combined_file, 'w', encoding='utf-8') as f:
        f.write("-- Combined Inventory Migration SQL\n")
        f.write(f"-- Generated: {datetime.now().isoformat()}\n\n")
        
        for filename in files_order:
            filepath = output_dir / filename
            if filepath.exists():
                f.write(f"\n-- ============================================\n")
                f.write(f"-- {filename}\n")
                f.write(f"-- ============================================\n\n")
                with open(filepath, 'r', encoding='utf-8') as src:
                    # Skip header comments
                    lines = src.readlines()
                    in_content = False
                    for line in lines:
                        if line.strip().startswith('INSERT INTO'):
                            in_content = True
                        if in_content:
                            f.write(line)
                f.write("\n")

if __name__ == "__main__":
    try:
        process_migration()
    except Exception as e:
        print(f"Error during migration: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)

