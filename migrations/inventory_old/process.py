#!/usr/bin/env python3
"""
Inventory Migration Process

This script:
1. Loads YAML specifications
2. Queries source database
3. Performs transformations
4. Validates output
5. Writes results (product_knowledge.json, products.json, inventory_items.json, charge_item_definitions.json)
"""

import os
import sys
import json
import yaml
import uuid
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Any, Optional
from collections import defaultdict

# Add project root to path for database utilities
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Import shared database query utility
from core.db_query import execute_query

# UUID namespace for deterministic UUID generation
UUID_NAMESPACE = uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8')


def load_yaml(filepath: Path) -> Dict[str, Any]:
    """Load and parse a YAML file."""
    with open(filepath, 'r') as f:
        return yaml.safe_load(f)


def generate_uuid(seed: str) -> str:
    """Generate deterministic UUID5 from seed string."""
    return str(uuid.uuid5(UUID_NAMESPACE, str(seed)))


def map_unit_to_ucum(prunits: Optional[str]) -> Dict[str, str]:
    """Map PRUNITS to UCUM code."""
    unit_map = {
        'NOS': {'system': 'http://unitsofmeasure.org', 'code': '{count}', 'display': 'count'},
        'ML': {'system': 'http://unitsofmeasure.org', 'code': 'ml', 'display': 'milliliter'},
        'L': {'system': 'http://unitsofmeasure.org', 'code': 'l', 'display': 'liter'},
        'MG': {'system': 'http://unitsofmeasure.org', 'code': 'mg', 'display': 'milligram'},
        'GM': {'system': 'http://unitsofmeasure.org', 'code': 'g', 'display': 'gram'},
        'KG': {'system': 'http://unitsofmeasure.org', 'code': 'kg', 'display': 'kilogram'},
    }
    if prunits:
        prunits_upper = prunits.upper().strip()
        return unit_map.get(prunits_upper, unit_map['NOS'])
    return unit_map['NOS']


def format_date_or_null(dt: Any) -> Optional[str]:
    """Format date to ISO 8601 string or return None."""
    if dt is None:
        return None
    if isinstance(dt, str):
        # Try to parse and reformat
        try:
            dt_obj = datetime.fromisoformat(dt.replace(' ', 'T'))
            return dt_obj.strftime('%Y-%m-%dT%H:%M:%S')
        except:
            return None
    if isinstance(dt, (datetime, date)):
        if isinstance(dt, date) and not isinstance(dt, datetime):
            return dt.strftime('%Y-%m-%dT%H:%M:%S')
        return dt.strftime('%Y-%m-%dT%H:%M:%S')
    return None


def fetch_product_knowledge() -> List[Dict[str, Any]]:
    """Fetch product knowledge from source database."""
    query = """
        SELECT 
            i.ITCODE,
            i.ITNAME,
            i.ITSHORT,
            i.TYPE,
            i.IS_ACTIVE,
            i.HSN_CODE,
            i.GENERIC,
            i.MANUFA,
            i.PRUNITS,
            i.DOSAGE,
            i.ROUTE_CODE,
            i.VOLUME,
            pm.TEMP as PHARMCATG_TEMP
        FROM SSMMHOS.ITEM i
        LEFT JOIN SSMMHOS.PHARMCATG_MAS pm ON i.PHARMCATG = pm.PHARMCATG
        WHERE i.STORE = 'P'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
        ORDER BY i.ITCODE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    
    return result['rows']


def transform_product_knowledge(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform items to product knowledge format."""
    output = []
    
    for item in items:
        itcode = item.get('ITCODE') or item.get('itcode')
        itname = item.get('ITNAME') or item.get('itname') or item.get('ITSHORT') or f"Item {itcode}"
        itname = itname.strip() if itname else f"Item {itcode}"
        item_type = item.get('TYPE') or item.get('type') or 'C'
        is_active = item.get('IS_ACTIVE') or item.get('is_active')
        hsn_code = item.get('HSN_CODE') or item.get('hsn_code')
        generic = item.get('GENERIC') or item.get('generic')
        manufa = item.get('MANUFA') or item.get('manufa')
        itshort = item.get('ITSHORT') or item.get('itshort')
        prunits = item.get('PRUNITS') or item.get('prunits')
        dosage = item.get('DOSAGE') or item.get('dosage')
        route_code = item.get('ROUTE_CODE') or item.get('route_code')
        volume = item.get('VOLUME') or item.get('volume')
        temp = item.get('PHARMCATG_TEMP') or item.get('pharmcatg_temp')
        
        # Status mapping
        if is_active == 'Y':
            status = 'active'
        elif is_active == 'N':
            status = 'retired'
        else:
            status = 'unknown'
        
        # Product type mapping
        if item_type == 'I':
            product_type = 'medication'
        else:
            product_type = 'consumable'
        
        # Build names array
        names = []
        if generic:
            names.append({'name_type': 'generic', 'name': generic})
        if manufa:
            names.append({'name_type': 'manufacturer', 'name': manufa})
        if itshort:
            names.append({'name_type': 'alias', 'name': itshort})
        
        # Build code object
        code_obj = None
        if hsn_code and hsn_code.strip():
            code_obj = {
                'system': 'http://www.nic.in/hsn',
                'code': hsn_code.strip(),
                'display': hsn_code.strip()
            }
        else:
            code_obj = {
                'system': 'internal',
                'code': str(itcode),
                'display': itname
            }
        
        # Build storage guidelines
        storage_guidelines = []
        if temp is not None:
            storage_guidelines.append({
                'note': f"Store at {temp}°C",
                'stability_duration': None
            })
        
        # Build definitional object
        definitional = {
            'dosage_form': None,
            'intended_routes': [],
            'ingredients': [],
            'nutrients': [],
            'drug_characteristic': []
        }
        
        if dosage:
            definitional['dosage_form'] = {
                'system': 'internal',
                'code': dosage,
                'display': dosage
            }
        
        if route_code:
            definitional['intended_routes'] = [{
                'system': 'internal',
                'code': str(route_code),
                'display': None
            }]
        
        if volume:
            definitional['drug_characteristic'] = [{
                'type': 'volume',
                'value': {
                    'value': float(volume),
                    'unit': 'ml'
                }
            }]
        
        pk = {
            'slug': f"item-{itcode}",
            'alternate_identifier': hsn_code.strip() if hsn_code and hsn_code.strip() else None,
            'status': status,
            'product_type': product_type,
            'code': code_obj,
            'name': itname,
            'names': names if names else None,
            'base_unit': map_unit_to_ucum(prunits),
            'storage_guidelines': storage_guidelines if storage_guidelines else None,
            'definitional': definitional if any(definitional.values()) else None
        }
        
        # Remove None values for optional fields
        pk = {k: v for k, v in pk.items() if v is not None}
        
        output.append(pk)
    
    return output


def fetch_products() -> List[Dict[str, Any]]:
    """Fetch unique products (batches) from transactions and items with stock."""
    # First, try to get products from transactions
    query_transactions = """
        SELECT DISTINCT
            pt.ITCODE,
            pt.BATCH_CODE,
            pt.EXPR_DATE,
            pt.ISCANCEL,
            i.TYPE,
            pt.MRP,
            pt.PACKING,
            pt.RATE,
            pt.SELLING_PRICE
        FROM SSMMHOS.PHTRANS2 pt
        INNER JOIN SSMMHOS.ITEM i ON pt.ITCODE = i.ITCODE
        WHERE pt.ITCODE IS NOT NULL
          AND pt.BATCH_CODE IS NOT NULL
          AND pt.ISCANCEL != 'Y'
          AND i.STORE = 'P'
        ORDER BY pt.ITCODE, pt.BATCH_CODE, pt.EXPR_DATE
    """
    result = execute_query(query_transactions)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    
    products_from_transactions = result['rows']
    
    # If no transactions, create synthetic products for items with stock
    if not products_from_transactions:
        query_items_with_stock = """
            SELECT DISTINCT
                i.ITCODE,
                i.TYPE,
                NULL as BATCH_CODE,
                NULL as EXPR_DATE,
                'N' as ISCANCEL,
                i.PRICE as MRP,
                i.PACKING,
                i.PURCH_RATE as RATE,
                i.PRICE as SELLING_PRICE
            FROM SSMMHOS.ITEM i
            INNER JOIN SSMMHOS.CURSTOCK cs ON i.ITCODE = cs.ITCODE
            WHERE i.STORE = 'P'
              AND i.ITNAME IS NOT NULL
              AND LENGTH(TRIM(i.ITNAME)) > 0
              AND cs.QTY > 0
            ORDER BY i.ITCODE
        """
        result = execute_query(query_items_with_stock)
        if result['error']:
            raise Exception(f"Query failed: {result['error']}")
        
        return result['rows']
    
    return products_from_transactions


def transform_products(batches: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform batches to products format."""
    output = []
    today = datetime.now().date()
    
    for batch in batches:
        itcode = batch.get('ITCODE') or batch.get('itcode')
        batch_code = batch.get('BATCH_CODE') or batch.get('batch_code')
        expr_date = batch.get('EXPR_DATE') or batch.get('expr_date')
        iscancel = batch.get('ISCANCEL') or batch.get('iscancel')
        item_type = batch.get('TYPE') or batch.get('type') or 'C'
        mrp = batch.get('MRP') or batch.get('mrp')
        packing = batch.get('PACKING') or batch.get('packing')
        rate = batch.get('RATE') or batch.get('rate')
        selling_price = batch.get('SELLING_PRICE') or batch.get('selling_price')
        
        # Generate UUID
        uuid_seed = f"{itcode}|{batch_code}|{expr_date or 'NULL'}"
        product_id = generate_uuid(uuid_seed)
        
        # Status determination
        status = 'active'
        if expr_date:
            try:
                if isinstance(expr_date, str):
                    expr_dt = datetime.fromisoformat(expr_date.replace(' ', 'T')).date()
                elif isinstance(expr_date, datetime):
                    expr_dt = expr_date.date()
                elif isinstance(expr_date, date):
                    expr_dt = expr_date
                else:
                    expr_dt = None
                
                if expr_dt and expr_dt < today:
                    status = 'inactive'
            except:
                pass
        
        if iscancel == 'Y':
            status = 'entered_in_error'
        
        # Product type
        product_type = 'medication' if item_type == 'I' else 'consumable'
        
        # Build product
        product = {
            'id': product_id,
            'product_knowledge_slug': f"item-{itcode}",
            'status': status,
            'product_type': product_type,
            'batch': {'lot_number': batch_code} if batch_code else None,
            'expiration_date': format_date_or_null(expr_date),
            'extensions': {
                'source_mrp': float(mrp) if mrp is not None else None,
                'source_packing': float(packing) if packing is not None else None,
                'source_purchase_rate': float(rate) if rate is not None else None,
                'source_selling_price': float(selling_price) if selling_price is not None else None
            },
            'charge_item_definition_slug': f"item-{itcode}"
        }
        
        # Remove None values for optional fields
        if product['batch'] is None:
            del product['batch']
        if product['expiration_date'] is None:
            del product['expiration_date']
        product['extensions'] = {k: v for k, v in product['extensions'].items() if v is not None}
        
        output.append(product)
    
    return output


def fetch_inventory_items() -> List[Dict[str, Any]]:
    """Fetch inventory items from CURSTOCK."""
    query = """
        SELECT 
            cs.STOCKCODE,
            cs.ITCODE,
            cs.QTY,
            i.TYPE,
            lm.ID as LOCATION_ID,
            lm.DESCRIPTION as LOCATION_NAME
        FROM SSMMHOS.CURSTOCK cs
        INNER JOIN SSMMHOS.ITEM i ON cs.ITCODE = i.ITCODE
        LEFT JOIN SSMMEMR.LOCATION_MASTER lm ON cs.STOCKCODE = lm.SHORTCODE
        WHERE cs.QTY IS NOT NULL
          AND i.STORE = 'P'
        ORDER BY cs.STOCKCODE, cs.ITCODE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    
    return result['rows']


def transform_inventory_items(stock_records: List[Dict[str, Any]], products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform stock records to inventory items format."""
    output = []
    
    # Build a map of ITCODE to most recent product ID
    # For items without batch info, we'll use the first product found
    itcode_to_product_id = {}
    for product in products:
        # Extract ITCODE from product_knowledge_slug
        slug = product.get('product_knowledge_slug', '')
        if slug.startswith('item-'):
            itcode = int(slug.replace('item-', ''))
            # Use the first product found for each ITCODE (or most recent if we had dates)
            if itcode not in itcode_to_product_id:
                itcode_to_product_id[itcode] = product['id']
    
    for record in stock_records:
        stockcode = record.get('STOCKCODE') or record.get('stockcode')
        itcode = record.get('ITCODE') or record.get('itcode')
        qty = record.get('QTY') or record.get('qty') or 0
        location_id_val = record.get('LOCATION_ID') or record.get('location_id')
        
        # Get product_id
        product_id = itcode_to_product_id.get(itcode)
        if not product_id:
            # Create a synthetic product ID if not found
            # This handles items that never appear in transactions
            product_id = generate_uuid(f"item-{itcode}|synthetic-batch|NULL")
        
        # Generate inventory item UUID
        inventory_uuid_seed = f"{itcode}|{stockcode}"
        inventory_id = generate_uuid(inventory_uuid_seed)
        
        # Status
        status = 'active' if qty > 0 else 'inactive'
        
        # Location ID - use location-{STOCKCODE} format
        location_id = f"location-{stockcode}"
        
        # Ensure non-negative quantity
        net_content = max(0.0, float(qty) if qty is not None else 0.0)
        
        inventory_item = {
            'id': inventory_id,
            'product_id': product_id,
            'location_id': location_id,
            'status': status,
            'net_content': net_content
        }
        
        output.append(inventory_item)
    
    return output


def fetch_charge_item_definitions() -> List[Dict[str, Any]]:
    """Fetch charge item definitions with tax information."""
    # Get items with tax rates from TAX_TEMP1 (via TAXSEQ1) and CESSPER
    query = """
        SELECT 
            i.ITCODE,
            i.ITNAME,
            i.IS_ACTIVE,
            i.PRICE,
            i.CATEGORY,
            i.TAXSEQ1,
            tt.TAX_PERC,
            i.CESSPER,
            i.CESSACC
        FROM SSMMHOS.ITEM i
        LEFT JOIN SSMMHOS.TAX_TEMP1 tt ON i.TAXSEQ1 = tt.TAXSEQ1
        WHERE i.STORE = 'P'
          AND i.IS_ACTIVE = 'Y'
          AND i.ITNAME IS NOT NULL
          AND LENGTH(TRIM(i.ITNAME)) > 0
        ORDER BY i.ITCODE
    """
    result = execute_query(query)
    if result['error']:
        raise Exception(f"Query failed: {result['error']}")
    
    return result['rows']


def build_price_components(item: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Build price components array with taxes only when tax information exists."""
    components = []
    
    # Get values (handle both uppercase and lowercase)
    price = item.get('PRICE') or item.get('price') or 0
    tax_perc = item.get('TAX_PERC') or item.get('tax_perc')
    cessper = item.get('CESSPER') or item.get('cessper')
    
    # Base price component (informational) - always include
    components.append({
        'monetary_component_type': 'informational',
        'code': {
            'system': 'internal',
            'code': 'base_price',
            'display': 'Base Price'
        },
        'amount': float(price) if price else 0.0,
        'title': 'Base Price'
    })
    
    # Only add tax components if tax information exists
    # TAX_PERC from TAX_TEMP1 is the GST rate (could be CGST+SGST or IGST depending on transaction type)
    # Since we don't know if it's intrastate (CGST+SGST) or interstate (IGST), we'll use IGST as a generic GST
    # In practice, this might need to be split based on business rules
    if tax_perc is not None and float(tax_perc) > 0:
        # Use IGST as the generic GST component
        # Note: In reality, this might need to be split into CGST/SGST for intrastate or IGST for interstate
        # For now, we'll use IGST as a generic GST tax component
        components.append({
            'monetary_component_type': 'tax',
            'code': {
                'system': 'internal',
                'code': 'GST',
                'display': 'GST'
            },
            'factor': float(tax_perc) / 100.0,
            'title': 'GST'
        })
    
    # CESS component - only include if > 0
    if cessper is not None and float(cessper) > 0:
        components.append({
            'monetary_component_type': 'tax',
            'code': {
                'system': 'internal',
                'code': 'CESS',
                'display': 'CESS'
            },
            'factor': float(cessper) / 100.0,
            'title': 'CESS'
        })
    
    return components


def transform_charge_item_definitions(items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Transform items to charge item definitions format."""
    output = []
    
    for item in items:
        itcode = item.get('ITCODE') or item.get('itcode')
        itname = item.get('ITNAME') or item.get('itname') or f"Item {itcode}"
        itname = itname.strip() if itname else f"Item {itcode}"
        is_active = item.get('IS_ACTIVE') or item.get('is_active')
        category = item.get('CATEGORY') or item.get('category')
        price = item.get('PRICE') or item.get('price')
        
        # Status mapping
        if is_active == 'Y':
            status = 'active'
        elif is_active == 'N':
            status = 'retired'
        else:
            status = 'draft'
        
        # Build price components with all applicable taxes
        price_components = build_price_components(item)
        
        # Ensure at least one tax component exists if price > 0
        # Check if we have any tax components
        has_tax = any(c.get('monetary_component_type') == 'tax' for c in price_components)
        
        # If we have a price but no taxes, that's a warning but we'll still create the definition
        # The price_components will have at least the base_price informational component
        
        charge_def = {
            'slug': f"item-{itcode}",
            'version': 1,
            'status': status,
            'title': itname,
            'description': category if category else None,
            'price_components': price_components
        }
        
        # Remove None values
        charge_def = {k: v for k, v in charge_def.items() if v is not None}
        
        output.append(charge_def)
    
    return output


def validate_product_knowledge(pk_list: List[Dict[str, Any]], output_spec: Dict[str, Any]) -> List[str]:
    """Validate product knowledge against output.yml specification."""
    errors = []
    slugs = []
    
    for idx, pk in enumerate(pk_list):
        # Check required fields
        if 'slug' not in pk:
            errors.append(f"ProductKnowledge {idx}: Missing 'slug'")
        else:
            slugs.append(pk['slug'])
        
        if 'name' not in pk or not pk['name']:
            errors.append(f"ProductKnowledge {idx}: Missing or empty 'name'")
        
        if 'status' not in pk:
            errors.append(f"ProductKnowledge {idx}: Missing 'status'")
        elif pk['status'] not in ['draft', 'active', 'retired', 'unknown']:
            errors.append(f"ProductKnowledge {idx}: Invalid status '{pk['status']}'")
        
        if 'product_type' not in pk:
            errors.append(f"ProductKnowledge {idx}: Missing 'product_type'")
        elif pk['product_type'] not in ['medication', 'nutritional_product', 'consumable']:
            errors.append(f"ProductKnowledge {idx}: Invalid product_type '{pk['product_type']}'")
        
        if 'base_unit' not in pk:
            errors.append(f"ProductKnowledge {idx}: Missing 'base_unit'")
    
    # Check uniqueness
    if len(slugs) != len(set(slugs)):
        duplicates = [s for s in slugs if slugs.count(s) > 1]
        errors.append(f"Duplicate slugs: {set(duplicates)}")
    
    return errors


def validate_products(products: List[Dict[str, Any]], output_spec: Dict[str, Any]) -> List[str]:
    """Validate products against output.yml specification."""
    errors = []
    ids = []
    
    for idx, product in enumerate(products):
        if 'id' not in product:
            errors.append(f"Product {idx}: Missing 'id'")
        else:
            ids.append(product['id'])
        
        if 'product_knowledge_slug' not in product:
            errors.append(f"Product {idx}: Missing 'product_knowledge_slug'")
        
        if 'status' not in product:
            errors.append(f"Product {idx}: Missing 'status'")
        elif product['status'] not in ['active', 'inactive', 'entered_in_error']:
            errors.append(f"Product {idx}: Invalid status '{product['status']}'")
        
        if 'product_type' not in product:
            errors.append(f"Product {idx}: Missing 'product_type'")
        
        if 'extensions' not in product:
            errors.append(f"Product {idx}: Missing 'extensions'")
    
    # Check uniqueness
    if len(ids) != len(set(ids)):
        duplicates = [i for i in ids if ids.count(i) > 1]
        errors.append(f"Duplicate product IDs: {set(duplicates)}")
    
    return errors


def validate_inventory_items(inv_items: List[Dict[str, Any]], output_spec: Dict[str, Any]) -> List[str]:
    """Validate inventory items against output.yml specification."""
    errors = []
    ids = []
    product_location_pairs = []
    
    for idx, item in enumerate(inv_items):
        if 'id' not in item:
            errors.append(f"InventoryItem {idx}: Missing 'id'")
        else:
            ids.append(item['id'])
        
        if 'product_id' not in item:
            errors.append(f"InventoryItem {idx}: Missing 'product_id'")
        
        if 'location_id' not in item:
            errors.append(f"InventoryItem {idx}: Missing 'location_id'")
        
        if 'status' not in item:
            errors.append(f"InventoryItem {idx}: Missing 'status'")
        elif item['status'] not in ['active', 'inactive', 'entered_in_error']:
            errors.append(f"InventoryItem {idx}: Invalid status '{item['status']}'")
        
        if 'net_content' not in item:
            errors.append(f"InventoryItem {idx}: Missing 'net_content'")
        elif item['net_content'] < 0:
            errors.append(f"InventoryItem {idx}: net_content cannot be negative: {item['net_content']}")
        
        # Check composite unique constraint
        product_id = item.get('product_id')
        location_id = item.get('location_id')
        if product_id and location_id:
            pair = (product_id, location_id)
            product_location_pairs.append(pair)
    
    # Check uniqueness of IDs
    if len(ids) != len(set(ids)):
        duplicates = [i for i in ids if ids.count(i) > 1]
        errors.append(f"Duplicate inventory item IDs: {set(duplicates)}")
    
    # Check composite uniqueness (product_id, location_id)
    if len(product_location_pairs) != len(set(product_location_pairs)):
        duplicates = [p for p in product_location_pairs if product_location_pairs.count(p) > 1]
        errors.append(f"Duplicate (product_id, location_id) pairs: {set(duplicates)}")
    
    return errors


def validate_charge_item_definitions(charge_defs: List[Dict[str, Any]], output_spec: Dict[str, Any]) -> List[str]:
    """Validate charge item definitions against output.yml specification."""
    errors = []
    slugs = []
    
    for idx, charge_def in enumerate(charge_defs):
        if 'slug' not in charge_def:
            errors.append(f"ChargeItemDefinition {idx}: Missing 'slug'")
        else:
            slugs.append(charge_def['slug'])
        
        if 'title' not in charge_def or not charge_def['title']:
            errors.append(f"ChargeItemDefinition {idx}: Missing or empty 'title'")
        
        if 'status' not in charge_def:
            errors.append(f"ChargeItemDefinition {idx}: Missing 'status'")
        elif charge_def['status'] not in ['draft', 'active', 'retired']:
            errors.append(f"ChargeItemDefinition {idx}: Invalid status '{charge_def['status']}'")
        
        if 'version' not in charge_def:
            errors.append(f"ChargeItemDefinition {idx}: Missing 'version'")
        
        # Validate price_components
        if 'price_components' not in charge_def:
            errors.append(f"ChargeItemDefinition {idx}: Missing 'price_components'")
        else:
            price_components = charge_def['price_components']
            if not isinstance(price_components, list):
                errors.append(f"ChargeItemDefinition {idx}: price_components must be an array")
            elif len(price_components) == 0:
                errors.append(f"ChargeItemDefinition {idx}: price_components cannot be empty")
            else:
                # Check each component
                for comp_idx, component in enumerate(price_components):
                    if 'monetary_component_type' not in component:
                        errors.append(f"ChargeItemDefinition {idx}, Component {comp_idx}: Missing 'monetary_component_type'")
                    elif component['monetary_component_type'] not in ['surcharge', 'discount', 'tax', 'informational']:
                        errors.append(f"ChargeItemDefinition {idx}, Component {comp_idx}: Invalid monetary_component_type")
                    
                    # Check that either factor or amount is present (not both)
                    has_factor = 'factor' in component and component['factor'] is not None
                    has_amount = 'amount' in component and component['amount'] is not None
                    
                    if not has_factor and not has_amount:
                        errors.append(f"ChargeItemDefinition {idx}, Component {comp_idx}: Must have either 'factor' or 'amount'")
                    if has_factor and has_amount:
                        errors.append(f"ChargeItemDefinition {idx}, Component {comp_idx}: Cannot have both 'factor' and 'amount'")
                    
                    # For tax components, ensure they have a code
                    if component.get('monetary_component_type') == 'tax':
                        if 'code' not in component or not component['code']:
                            errors.append(f"ChargeItemDefinition {idx}, Component {comp_idx}: Tax component must have 'code'")
                
                # Check for duplicate tax codes
                tax_components = [c for c in price_components if c.get('monetary_component_type') == 'tax']
                tax_codes = []
                for comp in tax_components:
                    code_obj = comp.get('code', {})
                    code_val = code_obj.get('code') if isinstance(code_obj, dict) else None
                    if code_val:
                        tax_codes.append(code_val)
                
                if len(tax_codes) != len(set(tax_codes)):
                    duplicates = [c for c in tax_codes if tax_codes.count(c) > 1]
                    errors.append(f"ChargeItemDefinition {idx}: Duplicate tax codes: {set(duplicates)}")
    
    # Check uniqueness of slugs
    if len(slugs) != len(set(slugs)):
        duplicates = [s for s in slugs if slugs.count(s) > 1]
        errors.append(f"Duplicate charge item definition slugs: {set(duplicates)}")
    
    return errors


def write_output(
    product_knowledge: List[Dict[str, Any]],
    products: List[Dict[str, Any]],
    inventory_items: List[Dict[str, Any]],
    charge_item_definitions: List[Dict[str, Any]],
    output_dir: Path
):
    """Write output to JSON files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Write product_knowledge
    pk_file = output_dir / 'product_knowledge.json'
    with open(pk_file, 'w') as f:
        json.dump(product_knowledge, f, indent=2)
    print(f"✓ Product knowledge written to {pk_file}")
    print(f"  Records: {len(product_knowledge)}")
    
    # Write products
    products_file = output_dir / 'products.json'
    with open(products_file, 'w') as f:
        json.dump(products, f, indent=2)
    print(f"✓ Products written to {products_file}")
    print(f"  Records: {len(products)}")
    
    # Write inventory_items
    inv_file = output_dir / 'inventory_items.json'
    with open(inv_file, 'w') as f:
        json.dump(inventory_items, f, indent=2)
    print(f"✓ Inventory items written to {inv_file}")
    print(f"  Records: {len(inventory_items)}")
    
    # Write charge_item_definitions
    charge_file = output_dir / 'charge_item_definitions.json'
    with open(charge_file, 'w') as f:
        json.dump(charge_item_definitions, f, indent=2)
    print(f"✓ Charge item definitions written to {charge_file}")
    print(f"  Records: {len(charge_item_definitions)}")
    
    # Summary statistics
    print(f"\nSummary:")
    print(f"  Product Knowledge: {len(product_knowledge)}")
    print(f"  Products: {len(products)}")
    print(f"  Inventory Items: {len(inventory_items)}")
    print(f"  Charge Item Definitions: {len(charge_item_definitions)}")
    
    # Check tax coverage
    charge_defs_with_taxes = sum(1 for c in charge_item_definitions 
                                 if any(comp.get('monetary_component_type') == 'tax' 
                                       for comp in c.get('price_components', [])))
    print(f"\nTax Coverage:")
    print(f"  Charge definitions with taxes: {charge_defs_with_taxes} / {len(charge_item_definitions)}")
    if charge_defs_with_taxes < len(charge_item_definitions):
        print(f"  ⚠ Warning: {len(charge_item_definitions) - charge_defs_with_taxes} charge definitions without tax components")


def main():
    """Main migration process."""
    migration_dir = Path(__file__).parent
    
    print("=" * 60)
    print("Inventory Migration Process")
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
        import traceback
        traceback.print_exc()
        return 1
    
    # Fetch product knowledge
    print("\n[2] Fetching product knowledge from source database...")
    try:
        items_raw = fetch_product_knowledge()
        print(f"✓ Fetched {len(items_raw)} items")
    except Exception as e:
        print(f"✗ Error fetching product knowledge: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Transform product knowledge
    print("\n[3] Transforming product knowledge...")
    try:
        product_knowledge = transform_product_knowledge(items_raw)
        print(f"✓ Transformed {len(product_knowledge)} product knowledge records")
    except Exception as e:
        print(f"✗ Error transforming product knowledge: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Fetch products (batches)
    print("\n[4] Fetching products (batches) from source database...")
    try:
        batches_raw = fetch_products()
        print(f"✓ Fetched {len(batches_raw)} batch records")
    except Exception as e:
        print(f"✗ Error fetching products: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Transform products
    print("\n[5] Transforming products...")
    try:
        products = transform_products(batches_raw)
        print(f"✓ Transformed {len(products)} product records")
    except Exception as e:
        print(f"✗ Error transforming products: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Fetch inventory items
    print("\n[6] Fetching inventory items from source database...")
    try:
        stock_raw = fetch_inventory_items()
        print(f"✓ Fetched {len(stock_raw)} stock records")
    except Exception as e:
        print(f"✗ Error fetching inventory items: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Transform inventory items
    print("\n[7] Transforming inventory items...")
    try:
        inventory_items = transform_inventory_items(stock_raw, products)
        print(f"✓ Transformed {len(inventory_items)} inventory item records")
    except Exception as e:
        print(f"✗ Error transforming inventory items: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Fetch charge item definitions
    print("\n[8] Fetching charge item definitions from source database...")
    try:
        charge_items_raw = fetch_charge_item_definitions()
        print(f"✓ Fetched {len(charge_items_raw)} items for charge definitions")
    except Exception as e:
        print(f"✗ Error fetching charge item definitions: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Transform charge item definitions
    print("\n[9] Transforming charge item definitions...")
    try:
        charge_item_definitions = transform_charge_item_definitions(charge_items_raw)
        print(f"✓ Transformed {len(charge_item_definitions)} charge item definition records")
        
        # Check tax coverage
        charge_defs_with_taxes = sum(1 for c in charge_item_definitions 
                                     if any(comp.get('monetary_component_type') == 'tax' 
                                           for comp in c.get('price_components', [])))
        print(f"  Charge definitions with taxes: {charge_defs_with_taxes} / {len(charge_item_definitions)}")
    except Exception as e:
        print(f"✗ Error transforming charge item definitions: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Validate output
    print("\n[10] Validating output...")
    try:
        pk_errors = validate_product_knowledge(product_knowledge, output_spec)
        prod_errors = validate_products(products, output_spec)
        inv_errors = validate_inventory_items(inventory_items, output_spec)
        charge_errors = validate_charge_item_definitions(charge_item_definitions, output_spec)
        
        all_errors = pk_errors + prod_errors + inv_errors + charge_errors
        
        if all_errors:
            print(f"✗ Validation errors found:")
            for error in all_errors[:20]:  # Show first 20 errors
                print(f"  - {error}")
            if len(all_errors) > 20:
                print(f"  ... and {len(all_errors) - 20} more errors")
            return 1
        print("✓ Validation passed")
    except Exception as e:
        print(f"✗ Error during validation: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Write output
    print("\n[11] Writing output...")
    try:
        output_dir = migration_dir / 'output'
        write_output(product_knowledge, products, inventory_items, charge_item_definitions, output_dir)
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

