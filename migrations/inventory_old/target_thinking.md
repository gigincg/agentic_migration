# Target Schema Analysis - Inventory Migration

## Overview
This document analyzes the target schema for migrating inventory items, products, product knowledge, charge item definitions, and related tax/price components from the source Oracle database to the CARE EMR system.

## Target Schema Structure

### 1. ProductKnowledge (Master Data)
**Purpose**: Defines what a product is - the "knowledge" or "definition" of a product that can be shared across facilities or be instance-specific.

**Key Characteristics**:
- **Slug-based identification**: Uses slugs for unique identification (can be facility-scoped `f-{facility_id}-{slug}` or instance-scoped `i-{slug}`)
- **Product types**: medication, nutritional_product, consumable
- **Status lifecycle**: draft → active → retired → unknown
- **Rich metadata**:
  - Coding systems (for identification)
  - Multiple names (trade names, aliases, preferred names)
  - Storage guidelines with stability duration
  - Definitional data (dosage form, ingredients, nutrients, drug characteristics)
  - Base unit of measurement (UCUM standard)

**Important Notes**:
- `facility` field is optional - if null, it's instance-level; if set, it's facility-scoped
- `category` links to ResourceCategory for classification
- `code` field is a JSON object (Coding structure) with system, version, code, display
- `base_unit` must be from UCUM valueset

### 2. Product (Instance Data)
**Purpose**: Represents a specific instance of a product with batch and expiration information.

**Key Characteristics**:
- **UUID-based identification**: Uses external_id (UUID) for unique identification
- **References ProductKnowledge**: Links to product knowledge via slug
- **Batch tracking**: JSON field with lot_number
- **Expiration tracking**: DateTime field for expiration dates
- **Status**: active, inactive, entered_in_error
- **Extensions**: JSON field for additional metadata (validated against JSON schema)
- **Optional ChargeItemDefinition**: Can link to pricing definition

**Important Notes**:
- Products are facility-specific (facility foreign key)
- `batch` is a JSON object, not a separate table
- `extensions` must conform to `PRODUCT_EXTENSIONS_JSON_SCHEMA`
- Product type must match the product_knowledge product_type

### 3. InventoryItem (Stock Tracking)
**Purpose**: Tracks current stock quantity of a product at a specific location.

**Key Characteristics**:
- **Composite unique constraint**: One inventory item per (product, location) combination
- **net_content**: Float field representing current stock quantity
- **Status**: active, inactive, entered_in_error
- **Calculated field**: `net_content` is calculated from:
  - Incoming deliveries (completed)
  - Outgoing deliveries (in_progress or completed)
  - Dispenses (non-cancelled)

**Important Notes**:
- Stock is NOT directly stored - it's calculated from SupplyDelivery and MedicationDispense records
- For migration, we'll need to calculate initial stock from source data
- Location must be a FacilityLocation (not just any location)

### 4. ChargeItemDefinition (Pricing Definitions)
**Purpose**: Defines pricing structure including base price, surcharges, discounts, and taxes.

**Key Characteristics**:
- **Slug-based identification**: Similar to ProductKnowledge
- **Versioning**: Integer version field (defaults to 1)
- **Status**: draft, active, retired
- **Price components**: Array of MonetaryComponent objects
- **Category**: Optional ResourceCategory link

**Price Components Structure**:
- **monetary_component_type**: surcharge, discount, tax, informational (base NOT allowed in definition)
- **code**: Optional Coding object for identification
- **factor**: Percentage/multiplier (e.g., 0.18 for 18% tax)
- **amount**: Fixed amount (alternative to factor)
- **conditions**: Optional evaluator conditions
- **title**: Title for the component

**Important Constraints**:
- No duplicate codes for the same component type
- Either `factor` OR `amount` must be present (not both)
- Base component is NOT allowed in definitions (only in actual charge items)
- Tax components typically use `factor` (percentage)

**Tax Handling**:
- Taxes are embedded as price components with `monetary_component_type: "tax"`
- Tax code should reference a coding system (e.g., GST codes)
- Tax calculation: `tax_amount = taxable_price * factor`
- Multiple tax components can exist (e.g., CGST, SGST, IGST)

### 5. Relationships

**ProductKnowledge → Product**:
- One-to-many relationship
- Product references ProductKnowledge via slug
- ProductKnowledge can exist without Products (draft state)

**Product → InventoryItem**:
- One-to-many relationship (one product can have inventory at multiple locations)
- InventoryItem references Product via external_id
- Composite unique: (product_id, location_id)

**Product → ChargeItemDefinition**:
- Many-to-one relationship (optional)
- Product can reference a ChargeItemDefinition via slug
- ChargeItemDefinition can exist without Products

**ChargeItemDefinition → Price Components**:
- Embedded relationship (JSON array)
- Price components are stored as JSON, not separate entities
- Components include tax definitions

## Migration Considerations

### 1. Product Knowledge Mapping
- Source likely has a master product/item table
- Need to map to product_type (medication vs consumable vs nutritional_product)
- Coding systems need to be identified (HSN codes, manufacturer codes, etc.)
- Storage guidelines may need to be extracted or defaulted
- Definitional data (ingredients, dosage forms) may be in separate tables

### 2. Product Instance Mapping
- Source likely has batch/lot tracking
- Expiration dates may be in separate tables or same table
- Status mapping needed (active/inactive)
- Extensions field may need to capture source-specific metadata

### 3. Stock/Inventory Mapping
- Source likely has stock tables with quantities
- Need to identify location mapping
- Initial `net_content` will be the current stock from source
- May need to consider opening stock vs current stock

### 4. Charge Item Definition Mapping
- Source likely has pricing/item master tables
- Tax information may be:
  - Embedded in item prices
  - In separate tax tables
  - Calculated based on tax codes
- Need to identify:
  - Base prices
  - Tax rates (CGST, SGST, IGST, etc.)
  - Tax codes
  - Surcharges/discounts
- Price components need to be structured as MonetaryComponent objects

### 5. Tax Structure Mapping
- Indian GST structure typically has:
  - CGST (Central GST) - for intra-state
  - SGST (State GST) - for intra-state
  - IGST (Integrated GST) - for inter-state
- Tax rates: 0%, 5%, 12%, 18%, 28%
- Tax codes may be in separate tax master tables
- Need to map tax codes to Coding objects

### 6. Slug Generation
- ProductKnowledge slugs: Need to generate unique slugs
  - Format: `f-{facility_id}-{slug_value}` or `i-{slug_value}`
  - Slug value should be human-readable and unique
- ChargeItemDefinition slugs: Similar structure
- May need to derive from source item codes/names

### 7. Coding System Mapping
- Source may use:
  - HSN codes (Harmonized System of Nomenclature)
  - Manufacturer codes
  - Internal item codes
  - Tax codes
- Need to map to Coding structure:
  ```json
  {
    "system": "https://example.com/hsn",
    "version": null,
    "code": "3004",
    "display": "Medicaments"
  }
  ```

### 8. Status Mapping
- Source status values need mapping to target enums
- Common mappings:
  - Active → active
  - Inactive/Disabled → inactive
  - Deleted → entered_in_error or retired

### 9. Unit of Measurement
- Source may use various unit codes
- Target requires UCUM (Unified Code for Units of Measure) standard
- Need mapping table or conversion logic

### 10. Location Mapping
- Source locations need to map to FacilityLocation external_ids
- May need separate location migration or reference existing locations

## Questions to Resolve During Source Inspection

1. **Product Master Structure**:
   - Is there a single items/products table or separate tables for different types?
   - How are product types distinguished?
   - Where is product knowledge stored vs product instances?

2. **Stock Tracking**:
   - How is stock tracked in source? (quantity tables, ledger entries, etc.)
   - Are there multiple stock locations?
   - Is there opening stock vs current stock?

3. **Pricing Structure**:
   - Where are base prices stored?
   - How are taxes configured? (separate tax master, embedded in prices, etc.)
   - Are there surcharges/discounts in source?
   - How are tax codes structured?

4. **Batch/Expiration**:
   - Is batch tracking in the same table or separate?
   - How are expiration dates tracked?

5. **Relationships**:
   - How are items linked to pricing?
   - Are there item categories/groups?
   - How are locations structured?

6. **Identifiers**:
   - What are the primary keys/identifiers in source?
   - Are there alternate identifiers (HSN codes, etc.)?
   - How should slugs be generated?

## Next Steps

1. Inspect source database schema for:
   - Product/item master tables
   - Stock/inventory tables
   - Pricing tables
   - Tax master tables
   - Batch/lot tables
   - Location tables

2. Map source schema to target schema:
   - Identify source tables for each target entity
   - Map fields and transformations
   - Identify relationships

3. Create source_meta.yml with:
   - Source table descriptions
   - Column mappings
   - Relationship definitions
   - Business logic notes

4. Create source_map.yml with:
   - Final mapping decisions
   - Transformation logic
   - Calculated fields

5. Implement process.py with:
   - Data extraction queries
   - Transformation logic
   - Validation
   - Output generation

