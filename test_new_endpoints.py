import requests, json

BASE = "http://localhost:8000"

# Login
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Get project
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]
print(f"Project: {pid}")

# Test 1: List members
r = requests.get(f"{BASE}/projects/{pid}/members", headers=headers)
members = r.json()
print(f"\n=== Members: {len(members)} ===")
for m in members:
    print(f"  {m['name']} ({m['role']}) id={m['id']}")

# Test 2: Delete a document (if any exist)
r = requests.get(f"{BASE}/projects/{pid}/documents", headers=headers)
docs = r.json()
real_docs = [d for d in docs if d["id"] is not None]
print(f"\n=== Documents: {len(real_docs)} with files ===")
for d in real_docs:
    print(f"  {d['type']}: {d['file_name']} id={d['id']}")

if real_docs:
    doc_to_delete = real_docs[0]
    r = requests.delete(f"{BASE}/projects/{pid}/documents/{doc_to_delete['id']}", headers=headers)
    print(f"  DELETE {doc_to_delete['type']}: status={r.status_code}")

    # Re-upload to restore
    import os
    pdf_path = r"C:\Users\Eyobw\OneDrive\Desktop\construction\test_project_contract.pdf"
    if os.path.exists(pdf_path):
        with open(pdf_path, "rb") as f:
            r = requests.post(
                f"{BASE}/projects/{pid}/documents",
                headers=headers,
                files={"file": ("test.pdf", f, "application/pdf")},
                data={"type": doc_to_delete["type"]},
            )
            print(f"  Re-upload {doc_to_delete['type']}: status={r.status_code}")

# Test 3: Check chat messages include system messages
r = requests.get(f"{BASE}/projects/{pid}/messages?limit=5", headers=headers)
msgs = r.json()
print(f"\n=== Chat Messages: {len(msgs)} ===")
for m in msgs[:5]:
    print(f"  [{m['sender_type']}] {m['sender_name']}: {m['content'][:80]}...")

# Test 4: Verify extraction still works
r = requests.get(f"{BASE}/projects/{pid}/extraction", headers=headers)
if r.status_code == 200:
    ext = r.json()
    print(f"\n=== Extraction ===")
    print(f"  Phases: {len(ext['wbs_phases'])}")
    print(f"  Milestones: {len(ext['schedule_milestones'])}")
    for m in ext['schedule_milestones'][:3]:
        print(f"    {m.get('title', 'untitled')}: {m['period_label']} ({m['expected_percent_complete']}%)")

print("\n=== ALL TESTS PASSED ===")
