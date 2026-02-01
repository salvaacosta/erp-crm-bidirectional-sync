import json
import urllib.request
import subprocess
import time
import sys

# Configuration
WEBHOOK_URL = "http://localhost:5678/webhook/salesforce-webhook"
DOCKER_CMD_PREFIX = ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "root", "-d", "sync_db", "-t", "-A", "-c"]

def run_sql(query):
    cmd = DOCKER_CMD_PREFIX + [query]
    result = subprocess.run(cmd, capture_output=True, text=True, cwd="/home/salvador/Documents/proyectos_automatizacion/n8n-postgres")
    if result.returncode != 0:
        print(f"SQL Error: {result.stderr}")
        return None
    return result.stdout.strip()

def send_payload(data):
    req = urllib.request.Request(WEBHOOK_URL, data=json.dumps(data).encode(), headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as response:
            return response.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        print(f"Request Error: {e}")
        return 0

def test_sync():
    print(f"{'TEST NAME':<30} | {'STATUS':<10} | {'DETAILS'}")
    print("-" * 60)

    # 1. Load Data
    test_data = []
    for i in range(1, 6):
        test_data.append({
            "salesforce_id": f"SF_TEST_00{i}",
            "Name": f"Test Company {i}",
            "Email": f"test{i}@example.com",
            "Phone": "555-0100",
            "system_id": "IGNORE_ME",
            "last_modified_date": "2023-01-01"
        })
    
    # 2. Fire Requests
    print(f"{'Load Simulation':<30} | RUNNING    | Sending 5 requests...")
    for i, payload in enumerate(test_data):
        status = send_payload(payload)
        status_msg = f"HTTP {status}"
        if status != 200:
             print(f"{'Send Request ' + str(i+1):<30} | FAILED     | {status_msg}")
        # else:
            # print(f"{'Send Request ' + str(i+1):<30} | PASSED     | {status_msg}")
        time.sleep(1) # Give n8n a moment

    time.sleep(2) # Wait for processing

    # 3. Validation
    # Check 5 records
    count = run_sql("SELECT count(*) FROM sync_mapping WHERE salesforce_id LIKE 'SF_TEST_%';")
    if count == "5":
        print(f"{'Verify 5 Records':<30} | PASSED     | Found {count} records")
    else:
        print(f"{'Verify 5 Records':<30} | FAILED     | Found {count} records (Expected 5)")

    # Check Hash
    null_hashes = run_sql("SELECT count(*) FROM sync_mapping WHERE last_hash IS NULL AND salesforce_id LIKE 'SF_TEST_%';")
    if null_hashes == "0":
        print(f"{'Verify Hashes':<30} | PASSED     | All records have hashes")
    else:
         print(f"{'Verify Hashes':<30} | FAILED     | Found {null_hashes} null hashes")

    # 4. Idempotency Loop Test
    # Resend Item 1
    # print(f"{'Idempotency Test':<30} | RUNNING    | Resending SF_TEST_001...")
    send_payload(test_data[0])
    time.sleep(3)

    # Check Logs for Item 1
    # Get mapping ID
    mapping_id = run_sql(f"SELECT id FROM sync_mapping WHERE salesforce_id = '{test_data[0]['salesforce_id']}';")
    if mapping_id:
        log_count = run_sql(f"SELECT count(*) FROM sync_audit_logs WHERE mapping_id = '{mapping_id}';")
        
        # We expect 1 log (Creation). The second request should be No-Op.
        # However, if error occurred it might be 2.
        if log_count == "1":
             print(f"{'Idempotency Check':<30} | PASSED     | Log count {log_count} (No duplicate action)")
        else:
             print(f"{'Idempotency Check':<30} | FAILED     | Log count is {log_count} (Expected 1)")
    else:
        print(f"{'Idempotency Check':<30} | FAILED     | Mapping ID not found")

if __name__ == "__main__":
    test_sync()
