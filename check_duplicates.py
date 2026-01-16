from core.db_query import execute_query

result = execute_query('SELECT OP_NO, COUNT(*) as cnt FROM SSMMHOS.OP_MASTER GROUP BY OP_NO HAVING COUNT(*) > 1 ORDER BY cnt DESC')
print('Duplicate OP_NOs:', result['row_count'], 'duplicates')
if result['rows']:
    print('First few:', result['rows'][:5])
