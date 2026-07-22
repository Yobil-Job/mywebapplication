import requests, json, time

BASE = "http://localhost:8000"

# Login as owner
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Get project
r = requests.get(f"{BASE}/projects", headers=headers)
proj = r.json()[0]
pid = proj["id"]
print(f"Project: {proj['name']} ({pid[:12]})")

# Check documents
r = requests.get(f"{BASE}/projects/{pid}/documents", headers=headers)
docs = r.json()
print(f"\nDocuments ({len(docs)}):")
for d in docs:
    print(f"  {d['type']:12s} | status={d['extraction_status']:8s} | file={d['file_name']}")

# Delete old failed/errored docs so we can re-upload
for d in docs:
    if d["extraction_status"] in ("failed", "error"):
        print(f"  Deleting failed: {d['type']}")
        requests.delete(f"{BASE}/projects/{pid}/documents/{d['id']}", headers=headers)

# Upload new PDF to contract slot
pdf_path = r"C:\Users\Eyobw\OneDrive\Desktop\construction\test_project_contract.pdf"
print(f"\nUploading test PDF...")
with open(pdf_path, "rb") as f:
    files = {"file": ("project_contract.pdf", f, "application/pdf")}
    data = {"type": "contract"}
    r = requests.post(f"{BASE}/projects/{pid}/documents", headers=headers, files=files, data=data)
print(f"Upload: {r.status_code} {r.json() if r.status_code == 200 else r.text[:200]}")

# Run extraction
print(f"\nRunning AI extraction...")
r = requests.post(f"{BASE}/projects/{pid}/documents/extract", headers=headers)
print(f"Extract: {r.status_code} {r.text[:300]}")

# Wait for extraction
time.sleep(5)

# Check extraction status
r = requests.get(f"{BASE}/projects/{pid}/extraction", headers=headers)
print(f"\nExtraction record: {r.status_code}")
if r.status_code == 200:
    ext = r.json()
    print(f"  status={ext.get('status')} | phases={ext.get('phases_found')} | milestones={ext.get('milestones_found')}")
    print(f"  phases_data={json.dumps(ext.get('phases_data', []), indent=2)[:500]}")

# Check WBS phases from extraction data
r = requests.get(f"{BASE}/projects/{pid}/dashboard", headers=headers)
print(f"\nDashboard: {r.status_code}")
if r.status_code == 200:
    dash = r.json()
    print(f"  timeline_status={dash.get('timeline_status')} | health={dash.get('health_score')}")
    phases = dash.get("wbs_phases", [])
    print(f"  WBS Phases ({len(phases)}):")
    for p in phases:
        print(f"    {p.get('order', p.get('phase_order', '?')):2}. {p.get('name', '?')[:40]} | {p.get('duration_weeks', '?')}w | budget={p.get('budget', '?')}")

# Lock baseline
print(f"\nLocking baseline...")
r = requests.post(f"{BASE}/projects/{pid}/baseline", headers=headers)
print(f"Lock: {r.status_code} {r.text[:300]}")

# Verify project final state
r = requests.get(f"{BASE}/projects/{pid}", headers=headers)
proj = r.json()
print(f"\nFinal project state: {proj}")
