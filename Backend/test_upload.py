import requests, json, time

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]
print("pid=" + pid)

# Delete all old seed docs
r = requests.get(f"{BASE}/projects/{pid}/documents", headers=headers)
docs = r.json()
print("Deleting " + str(len(docs)) + " seed docs...")
for d in docs:
    r = requests.delete(f"{BASE}/projects/{pid}/documents/{d['id']}", headers=headers)
    print("  deleted " + d["type"] + ": " + str(r.status_code))

# Upload the real PDF
pdf_path = r"C:\Users\Eyobw\OneDrive\Desktop\construction\test_project_contract.pdf"
print("\nUploading real PDF...")
with open(pdf_path, "rb") as f:
    files = {"file": ("project_contract.pdf", f, "application/pdf")}
    data = {"type": "contract"}
    r = requests.post(f"{BASE}/projects/{pid}/documents", headers=headers, files=files, data=data)
print("Upload: " + str(r.status_code))
if r.status_code == 200:
    print("  doc_id=" + r.json()["id"][:12])
    print("  extraction_status=" + r.json()["extraction_status"])
else:
    print("  " + r.text[:300])

# Also upload same PDF for other slots
for slot in ["budget", "schedule", "boq"]:
    with open(pdf_path, "rb") as f:
        files = {"file": (slot + ".pdf", f, "application/pdf")}
        data = {"type": slot}
        r = requests.post(f"{BASE}/projects/{pid}/documents", headers=headers, files=files, data=data)
    print("Upload " + slot + ": " + str(r.status_code))

# Check docs now
r = requests.get(f"{BASE}/projects/{pid}/documents", headers=headers)
docs = r.json()
print("\nDocs after upload (" + str(len(docs)) + "):")
for d in docs:
    print("  " + d["type"] + " | " + d["extraction_status"] + " | " + d["file_name"])
