import httpx, asyncio, json

async def test_dashboard():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as c:
        # Login as seeded owner
        r = await c.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        # Get seeded project ID
        r = await c.get("/projects", headers=h)
        pid = r.json()[0]["id"]
        print(f"Project: {r.json()[0]['name']} (id={pid})")

        # Get dashboard
        r = await c.get(f"/projects/{pid}/dashboard", headers=h)
        print(f"\nGET /projects/{pid}/dashboard -> {r.status_code}")

        if r.status_code == 200:
            d = r.json()
            print(f"  project_name: {d['project_name']}")
            print(f"  has_baseline: {d['has_baseline']}")
            print(f"  has_reports: {d['has_reports']}")
            print(f"  total_planned_budget: {d['total_planned_budget']}")
            print(f"  summary: {json.dumps(d['summary'], indent=4)}")
            print(f"  phase_breakdown ({len(d['phase_breakdown'])} phases):")
            for p in d["phase_breakdown"]:
                current = " <-- CURRENT" if p["is_current"] else ""
                print(f"    [{p['order_index']}] {p['name']}: {p['expected_percent']}% expected, {len(p['milestones'])} milestones{current}")
            print(f"  budget_breakdown ({len(d['budget_breakdown'])} items):")
            for b in d["budget_breakdown"]:
                print(f"    {b['phase_name']}: {b['planned_budget']} ({b['budget_percent']}%)")

            # Validate structure
            checks = [
                ("has_baseline is True", d["has_baseline"] == True),
                ("has_reports is False", d["has_reports"] == False),
                ("health_score is None", d["summary"]["health_score"] is None),
                ("timeline_status is On Track", d["summary"]["timeline_status"] == "On Track"),
                ("budget_status is Normal", d["summary"]["budget_status"] == "Normal"),
                ("9 phases", len(d["phase_breakdown"]) == 9),
                ("9 budget items", len(d["budget_breakdown"]) == 9),
                ("current_phase exists", d["summary"]["current_phase"] is not None),
                ("phase_x_of_y format", "Phase" in d["summary"]["current_phase"]["phase_x_of_y"]),
                ("budget sums to total", abs(sum(b["planned_budget"] for b in d["budget_breakdown"]) - d["total_planned_budget"]) < 0.01),
            ]
            print(f"\nValidation:")
            all_pass = True
            for name, result in checks:
                status = "PASS" if result else "FAIL"
                if not result:
                    all_pass = False
                print(f"  [{status}] {name}")
            print(f"\nAll checks: {'PASS' if all_pass else 'FAIL'}")
        else:
            print(f"  Error: {r.json()}")

        # Test unauthenticated (should 403)
        r2 = await c.get(f"/projects/{pid}/dashboard")
        print(f"\nUnauthenticated: {r2.status_code} (expected 403)")

        # Test nonexistent project
        r3 = await c.get("/projects/nonexistent-id/dashboard", headers=h)
        print(f"Nonexistent project: {r3.status_code} (expected 404)")

asyncio.run(test_dashboard())
