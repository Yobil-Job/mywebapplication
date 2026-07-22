import requests

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]
print("pid=" + pid)

r = requests.get(f"{BASE}/projects/{pid}/extraction", headers=headers)
print("Extraction: " + str(r.status_code))
if r.status_code == 200:
    ext = r.json()
    print("  status=" + str(ext.get("status")))
    print("  phases_found=" + str(ext.get("phases_found")))
    print("  milestones_found=" + str(ext.get("milestones_found")))

r = requests.get(f"{BASE}/projects/{pid}/baseline", headers=headers)
print("Baseline: " + str(r.status_code) + " " + r.text[:300])

r = requests.get(f"{BASE}/projects/{pid}/dashboard", headers=headers)
print("Dashboard: " + str(r.status_code))
if r.status_code == 200:
    d = r.json()
    for k in d:
        v = d[k]
        if isinstance(v, list):
            print(f"  {k}: list({len(v)})")
        elif isinstance(v, dict):
            print(f"  {k}: dict({list(v.keys())[:5]})")
        else:
            print(f"  {k}: {v}")
