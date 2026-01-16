from pathlib import Path
from core.target_db import execute_target_update

# Clear existing data
execute_target_update('DELETE FROM emr_patientidentifier')
execute_target_update('DELETE FROM emr_patient')
execute_target_update('DELETE FROM emr_patientidentifierconfig WHERE status = \'active\' AND facility_id IS NULL')

print("Cleared existing data")

# Load config
config_file = Path('migrations/patient_registration/output/patient_identifier_config.sql')
with open(config_file, 'r') as f:
    config_sql = f.read()
    
result = execute_target_update(config_sql)
print(f"Config loaded: {result}")

# Load first 100 patients
patient_file = Path('migrations/patient_registration/output/patients.sql')
with open(patient_file, 'r') as f:
    lines = f.readlines()
    
# Find first 100 INSERT statements
inserts = []
current_insert = []
for line in lines:
    if line.startswith('INSERT INTO emr_patient'):
        if current_insert:
            inserts.append(''.join(current_insert))
        current_insert = [line]
    elif current_insert:
        current_insert.append(line)
        if line.strip() == ');':
            inserts.append(''.join(current_insert))
            current_insert = []
            if len(inserts) >= 100:
                break

print(f"Loading {len(inserts)} patient records...")
for i, insert_sql in enumerate(inserts[:100]):
    result = execute_target_update(insert_sql)
    if result['error']:
        print(f"Error on insert {i}: {result['error']}")
        break
    if (i + 1) % 10 == 0:
        print(f"  Loaded {i + 1} records...")

from core.target_db import execute_target_query
count_result = execute_target_query('SELECT COUNT(*) as cnt FROM emr_patient')
print(f"Total patients in DB: {count_result['rows'][0]['cnt'] if count_result['rows'] else 0}")
