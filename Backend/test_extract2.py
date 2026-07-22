import requests, json, time

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]

# Run extraction
print("Running extraction...")
r = requests.post(f"{BASE}/projects/{pid}/documents/extract", headers=headers, timeout=60)
print("Extract: " + str(r.status_code))
print("  " + r.text[:500])

# Wait
print("Waiting 8s...")
time.sleep(8)

# Check extraction status
r = requests.get(f"{BASE}/projects/{pid}/extraction", headers=headers)
print("\nExtraction record: " + str(r.status_code))
if r.status_code == 200:
    ext = r.json()
    print("  status=" + str(ext.get("status")))
    print("  phases_found=" + str(ext.get("phases_found")))
    print("  milestones_found=" + str(ext.get("milestones_found")))
    pd = ext.get("phases_data", [])
    print("  phases_data count=" + str(len(pd) if pd else 0))
    if pd:
        for p in pd[:3]:
            print("    " + json.dumps(p)[:150])

# Check doc statuses
r = requests.get(f"{BASE}/projects/{pid}/documents", headers=headers)
docs = r.json()
print("\nDoc statuses:")
for d in docs:
    print("  " + d["type"] + " | " + d["extraction_status"])

# Check dashboard
r = requests.get(f"{BASE}/projects/{pid}/dashboard", headers=headers)
if r.status_code == 200:
    dash = r.json()
    print("\nDashboard summary:")
    s = dash.get("summary", {})
    print("  health=" + str(s.get("health_score")))
    print("  timeline=" + str(s.get("timeline_status")))
    print("  budget=" + str(s.get("budget_status")))
    print("  phases=" + str(len(dash.get("phase_breakdown", []))))
