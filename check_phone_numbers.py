from core.db_query import execute_query
from core.target_db import execute_target_query

# Check source data
print("=== Checking SOURCE data ===")
result = execute_query('''
    SELECT OP_NO, OP_NAME, PHONE, MOBILE 
    FROM SSMMHOS.OP_MASTER 
    WHERE OP_NO IS NOT NULL 
    AND (PHONE IS NOT NULL OR MOBILE IS NOT NULL)
    ORDER BY OP_NO 
    FETCH FIRST 20 ROWS ONLY
''')

print(f"Found {result['row_count']} records with phone numbers in source")
for i, row in enumerate(result['rows'][:10]):
    op_no = row.get('OP_NO') or row.get('op_no')
    name = row.get('OP_NAME') or row.get('op_name')
    phone = row.get('PHONE') or row.get('phone')
    mobile = row.get('MOBILE') or row.get('mobile')
    print(f"  {i+1}. OP_NO={op_no}, Name={name[:30] if name else 'N/A'}, PHONE={phone}, MOBILE={mobile}")

# Check target data
print("\n=== Checking TARGET data ===")
target_result = execute_target_query('''
    SELECT id, name, phone_number 
    FROM emr_patient 
    WHERE phone_number IS NOT NULL AND phone_number != ''
    ORDER BY id 
    LIMIT 10
''')

print(f"Found {target_result['row_count']} records with phone numbers in target")
for i, row in enumerate(target_result['rows']):
    print(f"  {i+1}. ID={row['id']}, Name={row['name'][:30]}, Phone={row['phone_number']}")

# Check if there are any records with empty phone numbers
empty_phone_result = execute_target_query('''
    SELECT COUNT(*) as cnt 
    FROM emr_patient 
    WHERE phone_number IS NULL OR phone_number = ''
''')
empty_count = empty_phone_result['rows'][0]['cnt'] if empty_phone_result['rows'] else 0
print(f"\nRecords with empty phone numbers in target: {empty_count}")

# Total records
total_result = execute_target_query('SELECT COUNT(*) as cnt FROM emr_patient')
total_count = total_result['rows'][0]['cnt'] if total_result['rows'] else 0
print(f"Total records in target: {total_count}")
