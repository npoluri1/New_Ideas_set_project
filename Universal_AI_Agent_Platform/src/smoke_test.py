"""Quick smoke test hitting the live server."""
import requests, json

BASE = "http://localhost:8000"

# 1. Healthcare Triage
r = requests.post(f"{BASE}/api/v1/healthcare/triage", json={
    "age": 67, "gender": "M",
    "chief_complaint": "chest pain with shortness of breath",
    "symptoms": ["chest_pain", "shortness_of_breath"],
    "vital_signs": {"heart_rate": 112, "blood_pressure_systolic": 88, "oxygen_saturation": 89},
    "pain_scale": 9, "onset_hours": 0.5,
})
d = r.json()
esi = d.get("triage", d.get("result", {})).get("esi_level", "N/A")
print(f"1. Healthcare Triage:  {r.status_code} -> ESI Level {esi}")

# 2. Fraud Detection
r = requests.post(f"{BASE}/api/v1/banking/fraud/detect", json={
    "transaction": {
        "account_id": "ACC-001", "amount": 15000, "type": "wire",
        "counterparty_country": "PA", "device_id": "NEW-DEVICE",
        "is_international": True, "timestamp": "2026-07-20T02:30:00",
    },
    "known_devices": ["OLD-DEVICE"], "known_countries": ["US"],
    "avg_transaction_amount": 200,
    "recent_transactions": [
        {"amount": 9500, "counterparty": "A", "is_international": True},
        {"amount": 9800, "counterparty": "B", "is_international": True},
    ],
})
d = r.json()
fraud = d.get("result", {})
print(f"2. Fraud Detection:    {r.status_code} -> Score {fraud.get('fraud_score','N/A')}/100, Level: {fraud.get('risk_level','N/A')}")

# 3. Credit Scoring
r = requests.post(f"{BASE}/api/v1/banking/credit/score", json={
    "payment_history": "excellent", "total_credit_limit": 50000,
    "total_credit_used": 3000, "credit_history_years": 15,
    "num_active_accounts": 5, "account_types": ["revolving", "installment", "mortgage"],
})
d = r.json()
cs = d.get("result", {})
print(f"3. Credit Score:       {r.status_code} -> {cs.get('credit_score','N/A')} ({cs.get('rating','N/A')})")

# 4. KYC - Sanctions match
r = requests.post(f"{BASE}/api/v1/banking/kyc/verify", json={
    "full_name": "Viktor Petrov", "country_of_residence": "RU",
})
d = r.json()
kyc = d.get("result", {})
print(f"4. KYC (Sanctions):    {r.status_code} -> Decision: {kyc.get('decision','N/A')}, Risk: {kyc.get('risk_score','N/A')}")

# 5. AML Monitoring
r = requests.post(f"{BASE}/api/v1/banking/aml/monitor", json={
    "account_id": "A1",
    "transactions": [
        {"account_id": "A1", "amount": 9500, "type": "credit", "counterparty": f"S{i}", "timestamp": f"2026-07-{10+i:02d}T10:00:00"}
        for i in range(5)
    ],
    "account_type": "individual",
})
d = r.json()
aml = d.get("result", {})
print(f"5. AML Monitoring:     {r.status_code} -> Alerts: {aml.get('alerts_triggered','N/A')}, SAR: {aml.get('sar_filing_required','N/A')}")

# 6. Compliance Check
r = requests.post(f"{BASE}/api/v1/banking/compliance/check", json={
    "account_id": "A1", "jurisdiction": "IR",
})
d = r.json()
comp = d.get("result", {})
print(f"6. Compliance:         {r.status_code} -> Status: {comp.get('overall_status','N/A')}")

# 7. Health checks
for svc in ["healthcare", "banking"]:
    r = requests.get(f"{BASE}/api/v1/{svc}/health")
    print(f"7. {svc.capitalize()} health:  {r.status_code} -> {r.json().get('status', 'N/A')}")

print("\nAll 7 endpoints responding.")
