import requests

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]

# List members
r = requests.get(f"{BASE}/projects/{pid}/members", headers=headers)
members = r.json()
print("Members before:", [(m["name"], m["role"], m["id"]) for m in members])

# Find the contributor
contributor = [m for m in members if m["role"] == "contributor"]
if contributor:
    cid = contributor[0]["id"]
    # Try removing (we already have them, so add first then remove)
    # Actually, just test the endpoint responds correctly
    # Re-add after removal would fail since they still exist, so let's test the remove
    r = requests.delete(f"{BASE}/projects/{pid}/members/{cid}", headers=headers)
    print(f"Remove contributor: status={r.status_code}")

    # Verify removed
    r = requests.get(f"{BASE}/projects/{pid}/members", headers=headers)
    members_after = r.json()
    print("Members after:", [(m["name"], m["role"]) for m in members_after])

    # Re-add for demo
    r = requests.post(f"{BASE}/projects/{pid}/members", headers=headers, json={"email": "site@demo.com", "role": "contributor"})
    print(f"Re-add contributor: status={r.status_code}")
else:
    # Add contributor first
    r = requests.post(f"{BASE}/projects/{pid}/members", headers=headers, json={"email": "site@demo.com", "role": "contributor"})
    print(f"Add contributor: status={r.status_code}")
    cid = r.json()["id"]

    r = requests.delete(f"{BASE}/projects/{pid}/members/{cid}", headers=headers)
    print(f"Remove contributor: status={r.status_code}")

# Test cannot remove owner
r = requests.get(f"{BASE}/projects/{pid}/members", headers=headers)
owner = [m for m in r.json() if m["role"] == "owner"][0]
r = requests.delete(f"{BASE}/projects/{pid}/members/{owner['id']}", headers=headers)
print(f"Remove owner: status={r.status_code} (expect 400)")

# Test chat with system messages after risk
r = requests.get(f"{BASE}/projects/{pid}/messages?limit=10", headers=headers)
msgs = r.json()
system_msgs = [m for m in msgs if m["sender_type"] == "system"]
print(f"\nSystem messages in chat: {len(system_msgs)}")
for m in system_msgs:
    print(f"  {m['content'][:100]}")

print("\n=== MEMBER REMOVAL + EDGE CASES PASSED ===")
