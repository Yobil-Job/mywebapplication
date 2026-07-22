import requests, json

BASE = "http://localhost:8000"
r = requests.post(f"{BASE}/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
token = r.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}
r = requests.get(f"{BASE}/projects", headers=headers)
pid = r.json()[0]["id"]

# Full extraction record
r = requests.get(f"{BASE}/projects/{pid}/extraction", headers=headers)
ext = r.json()
print("EXTRACTION STATUS:", ext.get("status"))
print("Phases found:", len(ext.get("wbs_phases", [])))
print("Milestones found:", len(ext.get("milestones", [])))
print("\nWBS Phases:")
for p in ext.get("wbs_phases", []):
    print(f"  {p['order_index']:2}. {p['name']:45s} | {p['planned_duration_weeks']:2d}w | ${p['planned_budget']:>12,.0f} | start_offset={p['planned_start_offset_weeks']}w")

print("\nMilestones:")
for m in ext.get("milestones", []):
    print(f"  {m.get('name', 'N/A'):45s} | target={m.get('target_date', 'N/A')} | pct={m.get('expected_progress_pct', 'N/A')}")

print("\nProject info:")
info = ext.get("extracted_project_info", {})
for k, v in info.items():
    print(f"  {k}: {v}")

# Lock baseline
print("\n\nLocking baseline...")
r = requests.post(f"{BASE}/projects/{pid}/baseline", headers=headers)
print("Lock: " + str(r.status_code))
print("  " + r.text[:500])

# Get dashboard to verify
r = requests.get(f"{BASE}/projects/{pid}/dashboard", headers=headers)
if r.status_code == 200:
    d = r.json()
    s = d.get("summary", {})
    print("\nDASHBOARD AFTER LOCK:")
    print(f"  health={s.get('health_score')} | timeline={s.get('timeline_status')} | budget={s.get('budget_status')}")
    print(f"  phases={len(d.get('phase_breakdown', []))}")
    for p in d.get("phase_breakdown", []):
        print(f"    {p.get('order', p.get('phase_order', '?')):2}. {p.get('name', '?')[:40]} | status={p.get('status', '?')} | risk={p.get('risk_level', '?')}")
