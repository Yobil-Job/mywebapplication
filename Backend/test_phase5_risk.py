"""
Phase 5 Step 10: Risk E2E Test
Tests: dashboard risk data, risk endpoints, auto-trigger, cascading impact.
"""
import asyncio
import httpx
import json

BASE_URL = "http://127.0.0.1:8000"


async def run_tests():
    results = []

    def log(test_num, name, passed, detail=""):
        status = "PASS" if passed else "FAIL"
        results.append((test_num, name, status, detail))
        print(f"  [{status}] {test_num}: {name}" + (f" - {detail}" if detail else ""))

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as c:

        # Login
        r = await c.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        owner_h = {"Authorization": f"Bearer {r.json()['access_token']}"}

        r2 = await c.post("/auth/login", json={"email": "site@demo.com", "password": "pass123"})
        contrib_h = {"Authorization": f"Bearer {r2.json()['access_token']}"}

        r = await c.get("/projects", headers=owner_h)
        pid = r.json()[0]["id"]

        # ── 1. Dashboard shows real risk data ──
        r = await c.get(f"/projects/{pid}/dashboard", headers=owner_h)
        d = r.json()
        s = d["summary"]
        log(1, "Dashboard timeline_status is Delayed", s["timeline_status"] == "Delayed")
        log(2, "Dashboard timeline_color is red", s["timeline_color"] == "red")
        log(3, "Dashboard budget_status is Over", s["budget_status"] == "Over")
        log(4, "Dashboard budget_color is red", s["budget_color"] == "red")
        log(5, "Dashboard health_score is computed (< 100)", s["health_score"] is not None and s["health_score"] < 100)
        log(6, "Dashboard has risk_summary array", isinstance(d.get("risk_summary"), list) and len(d["risk_summary"]) > 0)
        log(7, "Dashboard has_reports is True", d["has_reports"] == True)

        # ── 2. List all risk assessments (2 seeded) ──
        r = await c.get(f"/projects/{pid}/risks", headers=owner_h)
        log(8, "GET /risks returns 200", r.status_code == 200)
        risks = r.json()
        log(9, "GET /risks has 2 seeded risks", len(risks) == 2)

        # ── 3. Get latest risk per phase (9 phases) ──
        r = await c.get(f"/projects/{pid}/risks/latest", headers=owner_h)
        latest = r.json()
        log(10, "GET /risks/latest returns 200", r.status_code == 200)
        log(11, "GET /risks/latest has 9 items (one per phase)", len(latest) == 9)

        # Check Site Prep = medium
        site_prep = next((x for x in latest if "Site Preparation" in x["wbs_phase_name"]), None)
        log(12, "Site Prep risk_level is medium", site_prep is not None and site_prep["risk_level"] == "medium")

        # Check Foundation = high with cascading
        foundation = next((x for x in latest if "Foundation" in x["wbs_phase_name"]), None)
        log(13, "Foundation risk_level is high", foundation is not None and foundation["risk_level"] == "high")
        log(14, "Foundation has cascading_impact", foundation is not None and foundation["cascading_impact"] is not None and len(foundation["cascading_impact"]) > 0)

        # Check no-risk phases have null
        structural = next((x for x in latest if "Superstructure" in x["wbs_phase_name"]), None)
        log(15, "Structural risk_level is null (no reports)", structural is not None and structural["risk_level"] is None)

        # ── 4. Trigger analysis for a specific report ──
        r = await c.get(f"/projects/{pid}/reports", headers=owner_h)
        reports = r.json()
        report_id = reports[0]["id"]

        r = await c.post(f"/projects/{pid}/reports/{report_id}/analyze", headers=owner_h)
        log(16, "POST /analyze returns 200", r.status_code == 200)
        analysis = r.json()
        log(17, "Analysis has risk_level", analysis.get("risk_level") in ("low", "medium", "high"))
        log(18, "Analysis has consistency_flag", analysis.get("consistency_flag") in ("consistent", "inconsistent"))
        log(19, "Analysis has recommended_action", bool(analysis.get("recommended_action")))

        # ── 5. Verify cascading on Foundation ──
        if foundation and foundation["cascading_impact"]:
            cascade = foundation["cascading_impact"]
            names = [c.get("phase_name", "") for c in cascade]
            log(20, "Cascading includes Superstructure", any("Superstructure" in n for n in names))
            log(21, "Cascading includes MEP", any("MEP" in n for n in names))
        else:
            log(20, "Cascading includes Superstructure", False, "No cascading data")
            log(21, "Cascading includes MEP", False, "No cascading data")

        # ── 6. Contributor can view risks ──
        r = await c.get(f"/projects/{pid}/risks", headers=contrib_h)
        log(22, "Contributor can GET /risks (200)", r.status_code == 200)

        r = await c.get(f"/projects/{pid}/risks/latest", headers=contrib_h)
        log(23, "Contributor can GET /risks/latest (200)", r.status_code == 200)

        # ── 7. No auth → 403 ──
        r = await c.get(f"/projects/{pid}/risks")
        log(24, "No auth -> 403", r.status_code == 403)

        # ── 8. Auto-trigger: submit new report → risk auto-created ──
        r = await c.get(f"/projects/{pid}/dashboard", headers=contrib_h)
        phases = r.json()["phase_breakdown"]
        phase_id = phases[2]["id"]  # Superstructure

        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": phase_id,
            "period_label": "Week 12",
            "completed_text": "Major progress on structural elements.",
            "not_completed_text": "Some minor items pending.",
            "reason_text": "",
            "reported_percent_complete": 80.0,
        }, headers=contrib_h)
        log(25, "POST /reports (auto-trigger test)", r.status_code in (200, 201))

        # Check that new risk was auto-created
        r = await c.get(f"/projects/{pid}/risks", headers=owner_h)
        all_risks = r.json()
        log(26, "Auto-trigger created new risk (3+ total)", len(all_risks) >= 3)

        # Check the new risk is for Superstructure
        super_risks = [rk for rk in all_risks if rk["wbs_phase_id"] == phase_id]
        log(27, "New risk is for Superstructure phase", len(super_risks) >= 1)

        if super_risks:
            sr = super_risks[0]
            log(28, "New risk has risk_level", sr["risk_level"] in ("low", "medium", "high"))
            log(29, "New risk has expected_percent", sr["expected_percent"] is not None)
            log(30, "New risk has variance", sr["variance"] is not None)

        # ── 9. Risk after analyze for different report ──
        r = await c.get(f"/projects/{pid}/reports", headers=owner_h)
        all_reports = r.json()
        # Find a Foundation report
        foundation_report = next((rp for rp in all_reports if "Foundation" in rp.get("wbs_phase_name", "")), None)
        if foundation_report:
            r = await c.post(f"/projects/{pid}/reports/{foundation_report['id']}/analyze", headers=owner_h)
            log(31, "Analyze Foundation report", r.status_code == 200)
        else:
            log(31, "Analyze Foundation report", False, "No foundation report found")

    # Summary
    print("\n" + "=" * 60)
    passed = sum(1 for _, _, s, _ in results if s == "PASS")
    failed = sum(1 for _, _, s, _ in results if s == "FAIL")
    print(f"RESULTS: {passed}/{len(results)} passed, {failed} failed")
    print("=" * 60)
    if failed > 0:
        print("\nFailed tests:")
        for num, name, status, detail in results:
            if status == "FAIL":
                print(f"  [{num}] {name}: {detail}")
    return failed == 0


if __name__ == "__main__":
    print("Running Phase 5 Step 10 E2E tests...")
    print("-" * 60)
    success = asyncio.run(run_tests())
    import sys
    sys.exit(0 if success else 1)
