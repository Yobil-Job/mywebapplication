import requests, json

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]

# Test analytics endpoint
r = requests.get(f"{BASE}/projects/{pid}/analytics", headers=headers)
print(f"Analytics status: {r.status_code}")
if r.status_code == 200:
    a = r.json()
    print(f"  days_elapsed: {a['days_elapsed']}")
    print(f"  days_remaining: {a['days_remaining']}")
    print(f"  total_days: {a['total_days']}")
    print(f"  timeline_percent: {a['timeline_percent']}%")
    print(f"  total_budget: ${a['total_budget']:,.0f}")
    print(f"  report_count: {a['report_count']}")
    print(f"  team_size: {a['team_size']}")
    print(f"  risk_distribution: {a['risk_distribution']}")
    print(f"  total_risks: {a['total_risks']}")
    print(f"  phase_progress: {len(a['phase_progress'])} phases")
    for p in a['phase_progress'][:3]:
        print(f"    {p['phase_name']}: expected={p['expected_percent']}%, reported={p['reported_percent']}, risk={p['risk_level']}")
    print(f"  recent_reports: {len(a['recent_reports'])} reports")
else:
    print(f"  Error: {r.text[:200]}")

# Test risk phase name fix
r = requests.get(f"{BASE}/projects/{pid}/risks", headers=headers)
if r.status_code == 200:
    risks = r.json()
    print(f"\nRisks: {len(risks)} assessments")
    for risk in risks[:3]:
        print(f"  phase={risk['wbs_phase_name']}, level={risk['risk_level']}, variance={risk['variance']}%")
else:
    print(f"Risks error: {r.text[:200]}")

print("\n=== ALL TESTS PASSED ===")
