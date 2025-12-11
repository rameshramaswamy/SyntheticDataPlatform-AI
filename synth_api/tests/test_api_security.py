import requests
import asyncio
import jwt # pip install python-jose
from datetime import datetime, timedelta

# Config
API_URL = "http://localhost:8080"
SECRET = "dev_secret_key_change_in_prod"

def create_token(user: str, tier: str):
    payload = {
        "sub": user,
        "tier": tier,
        "exp": datetime.utcnow() + timedelta(minutes=30)
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")

def run_security_test():
    print("🛡️  Starting Security & Compliance Test...")

    # Scenario 1: Free User trying to use Mistral-Large (Should Fail)
    print("\n[Test 1] Free User requesting Enterprise Model...")
    token = create_token("john_doe", "free")
    headers = {"Authorization": f"Bearer {token}"}
    
    payload = {
        "topic": "Medical Records",
        "schema_name": "medical_v1",
        "count": 10,
        "model_selection": "mistral-large", # <--- Restricted
        "intent": "research"
    }
    
    res = requests.post(f"{API_URL}/jobs/submit", json=payload, headers=headers)
    if res.status_code == 403:
        print("✅ SUCCESS: Blocked Free User from Enterprise Model.")
        print(f"   Reason: {res.json()['detail']}")
    else:
        print(f"❌ FAIL: Unexpected Status {res.status_code}")

    # Scenario 2: Enterprise User doing Commercial work with Community License (Should Fail)
    print("\n[Test 2] Enterprise User doing Commercial work with Llama-3 (Community License)...")
    token_ent = create_token("corp_user", "enterprise")
    headers_ent = {"Authorization": f"Bearer {token_ent}"}
    
    payload_bad_license = {
        "topic": "Stock Data",
        "schema_name": "finance_v1",
        "count": 10,
        "model_selection": "llama-3-8b", # Community License
        "intent": "commercial"           # <--- Conflict
    }
    
    res = requests.post(f"{API_URL}/jobs/submit", json=payload_bad_license, headers=headers_ent)
    if res.status_code == 403:
        print("✅ SUCCESS: Blocked Commercial use of Community Model.")
        print(f"   Reason: {res.json()['detail']}")
    else:
        print(f"❌ FAIL: Unexpected Status {res.status_code}")

    # Scenario 3: Valid Request
    print("\n[Test 3] Valid Enterprise Request (Apache-2.0 + Commercial)...")
    payload_ok = {
        "topic": "Stock Data",
        "schema_name": "banking_customer_v1",
        "count": 10,
        "model_selection": "mistral-large",
        "intent": "commercial"
    }
    
    res = requests.post(f"{API_URL}/jobs/submit", json=payload_ok, headers=headers_ent)
    if res.status_code == 200:
        print(f"✅ SUCCESS: Job Accepted. ID: {res.json()['job_id']}")
    else:
        print(f"❌ FAIL: {res.text}")

if __name__ == "__main__":
    # Ensure server is running: python synth_api/src/main.py
    try:
        run_security_test()
    except Exception as e:
        print(f"Check if server is running on port 8080! Error: {e}")