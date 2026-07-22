import requests, json

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]

# Dashboard phase structure
r = requests.get(f"{BASE}/projects/{pid}/dashboard", headers=headers)
d = r.json()
pb = d.get("phase_breakdown", [])
if pb:
    print("Phase keys:", list(pb[0].keys()))
    print("First phase:", json.dumps(pb[0], indent=2, default=str)[:500])

bb = d.get("budget_breakdown", [])
if bb:
    print("\nBudget keys:", list(bb[0].keys()))
    print("First budget:", json.dumps(bb[0], indent=2, default=str)[:300])

rs = d.get("risk_summary", [])
if rs:
    print("\nRisk keys:", list(rs[0].keys()))
    print("First risk:", json.dumps(rs[0], indent=2, default=str)[:300])

# Check if milestones exist anywhere
r = requests.get(f"{BASE}/projects/{pid}/extraction", headers=headers)
ext = r.json()
print("\nExtraction wbs_phases[0] keys:", list(ext["wbs_phases"][0].keys()))
print("All milestones:", ext.get("milestones", []))

# Check risks
r = requests.get(f"{BASE}/projects/{pid}/risks", headers=headers)
print("\nRisks: " + str(r.status_code) + " count=" + str(len(r.json())))
for risk in r.json()[:3]:
    print("  " + json.dumps(risk, default=str)[:200])
