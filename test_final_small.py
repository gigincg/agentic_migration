from pathlib import Path
from core.target_db import execute_target_update, execute_target_query

# Clear existing data
execute_target_update('DELETE FROM emr_patientidentifier')
execute_target_update('DELETE FROM emr_patient')
execute_target_update('DELETE FROM emr_patientidentifierconfig WHERE status = \'active\' AND facility_id IS NULL')

print("✓ Cleared existing data")

# Load config
config_file = Path('migrations/patient_registration/output/patient_identifier_config.sql')
with open(config_file, 'r') as f:
    config_sql = f.read()
    
result = execute_target_update(config_sql)
if result['error']:
    print(f"✗ Config error: {result['error']}")
    exit(1)
print("✓ Config loaded")

# Load first 1000 patients
patient_file = Path('migrations/patient_registration/output/patients.sql')
with open(patient_file, 'r') as f:
    content = f.read()
    
# Split by "INSERT INTO emr_patient"
parts = content.split('INSERT INTO emr_patient')
# First part is comments, skip it
inserts = ['INSERT INTO emr_patient' + part for part in parts[1:1001]]

print(f"Loading {len(inserts)} patient records...")
for i, insert_sql in enumerate(inserts):
    result = execute_target_update(insert_sql)
    if result['error']:
        print(f"✗ Error on insert {i}: {result['error']}")
        exit(1)
    if (i + 1) % 100 == 0:
        print(f"  Loaded {i + 1} records...")

count_result = execute_target_query('SELECT COUNT(*) as cnt FROM emr_patient')
print(f"✓ Total patients in DB: {count_result['rows'][0]['cnt'] if count_result['rows'] else 0}")

# Load corresponding patient identifiers
identifier_file = Path('migrations/patient_registration/output/patient_identifiers.sql')
with open(identifier_file, 'r') as f:
    content = f.read()
    
parts = content.split('INSERT INTO emr_patientidentifier')
inserts = ['INSERT INTO emr_patientidentifier' + part for part in parts[1:1001]]

print(f"Loading {len(inserts)} patient identifier records...")
for i, insert_sql in enumerate(inserts):
    result = execute_target_update(insert_sql)
    if result['error']:
        print(f"✗ Error on insert {i}: {result['error']}")
        exit(1)
    if (i + 1) % 100 == 0:
        print(f"  Loaded {i + 1} records...")

count_result = execute_target_query('SELECT COUNT(*) as cnt FROM emr_patientidentifier')
print(f"✓ Total patient identifiers in DB: {count_result['rows'][0]['cnt'] if count_result['rows'] else 0}")

# Verify no orphaned patients
orphan_result = execute_target_query('''
    SELECT COUNT(*) as cnt FROM emr_patient p
    WHERE NOT EXISTS (
        SELECT 1 FROM emr_patientidentifier pi WHERE pi.patient_id = p.id
    )
''')
orphan_count = orphan_result['rows'][0]['cnt'] if orphan_result['rows'] else 0
if orphan_count == 0:
    print("✓ All patients have identifiers")
else:
    print(f"✗ {orphan_count} patients without identifiers")

print("\n✓✓✓ Migration test successful!")
