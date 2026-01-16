from core.db_query import execute_query

def get_count(result):
    if not result['rows']:
        return 0
    row = result['rows'][0]
    return row.get('cnt') or row.get('CNT') or row.get('count') or row.get('COUNT') or 0

print("=== Phone Number Statistics in SOURCE ===")

# Total records
total_result = execute_query('SELECT COUNT(*) as cnt FROM SSMMHOS.OP_MASTER WHERE OP_NO IS NOT NULL')
total = get_count(total_result)
print(f"Total patients: {total:,}")

# Records with PHONE
phone_result = execute_query('SELECT COUNT(*) as cnt FROM SSMMHOS.OP_MASTER WHERE OP_NO IS NOT NULL AND PHONE IS NOT NULL')
phone_count = get_count(phone_result)
print(f"Records with PHONE: {phone_count:,} ({phone_count/total*100:.1f}%)")

# Records with MOBILE
mobile_result = execute_query('SELECT COUNT(*) as cnt FROM SSMMHOS.OP_MASTER WHERE OP_NO IS NOT NULL AND MOBILE IS NOT NULL')
mobile_count = get_count(mobile_result)
print(f"Records with MOBILE: {mobile_count:,} ({mobile_count/total*100:.1f}%)")

# Records with either PHONE or MOBILE
either_result = execute_query('SELECT COUNT(*) as cnt FROM SSMMHOS.OP_MASTER WHERE OP_NO IS NOT NULL AND (PHONE IS NOT NULL OR MOBILE IS NOT NULL)')
either_count = get_count(either_result)
print(f"Records with PHONE or MOBILE: {either_count:,} ({either_count/total*100:.1f}%)")

# Records with neither
neither_count = total - either_count
print(f"Records with NO phone: {neither_count:,} ({neither_count/total*100:.1f}%)")

print("\n=== Sample records WITHOUT phone numbers ===")
no_phone_result = execute_query('''
    SELECT OP_NO, OP_NAME, PHONE, MOBILE 
    FROM SSMMHOS.OP_MASTER 
    WHERE OP_NO IS NOT NULL 
    AND PHONE IS NULL 
    AND MOBILE IS NULL 
    ORDER BY OP_NO 
    FETCH FIRST 10 ROWS ONLY
''')

for i, row in enumerate(no_phone_result['rows'][:10]):
    op_no = row.get('OP_NO') or row.get('op_no')
    name = row.get('OP_NAME') or row.get('op_name')
    print(f"  {i+1}. OP_NO={op_no}, Name={name[:40] if name else 'N/A'}")
