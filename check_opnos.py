from core.db_query import execute_query

result = execute_query('SELECT OP_NO FROM SSMMHOS.OP_MASTER WHERE OP_NO IS NOT NULL ORDER BY OP_NO FETCH FIRST 100 ROWS ONLY')
print('First 100 OP_NOs:')
for i, row in enumerate(result['rows'][:100]):
    op_no_key = 'OP_NO' if 'OP_NO' in row else 'op_no'
    op_no = row[op_no_key]
    patient_id = int(float(op_no)) * 100
    print(f"{i}: OP_NO={op_no}, ID={patient_id}")
    if patient_id == 11500:
        print(f"  ^^^ This is the duplicate ID!")
