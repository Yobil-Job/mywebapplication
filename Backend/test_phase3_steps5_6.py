"""
Phase 3 Steps 5-6: Full E2E Dashboard Test
Tests: seeded dashboard, no-baseline project, contributor access, no-auth, date scenarios.
"""
import asyncio
import httpx
import json
from datetime import date, timedelta

BASE_URL = "http://127.0.0.1:8000"


async def run_tests():
    results = []

    def log(test_num, name, passed, detail=""):
        status = "PASS" if passed else "FAIL"
        results.append((test_num, name, status, detail))
        print(f"  [{status}] {test_num}: {name}" + (f" - {detail}" if detail else ""))

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as c:

        # ── Login owner ──
        r = await c.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        owner_token = r.json()["access_token"]
        owner_h = {"Authorization": f"Bearer {owner_token}"}

        # ── Login contributor ──
        r = await c.post("/auth/login", json={"email": "site@demo.com", "password": "pass123"})
        contrib_token = r.json()["access_token"]
        contrib_h = {"Authorization": f"Bearer {contrib_token}"}

        # ── Get seeded project ID ──
        r = await c.get("/projects", headers=owner_h)
        seeded_project = [p for p in r.json() if p["name"] == "Skyline Tower Complex"][0]
        pid = seeded_project["id"]

        # ============================================
        # STEP 5: Full E2E Manual Test
        # ============================================

        # --- 1. Get dashboard (with baseline locked) ---
        r = await c.get(f"/projects/{pid}/dashboard", headers=owner_h)
        log(1, "GET /dashboard (seeded project - 200)", r.status_code == 200)
        d = r.json() if r.status_code == 200 else {}

        # --- 2. Verify response structure ---
        has_all_keys = all(k in d for k in [
            "project_id", "project_name", "has_baseline", "has_reports",
            "project_info", "summary", "phase_breakdown", "budget_breakdown",
            "total_planned_budget", "computed_at",
        ])
        log(2, "Response structure has all required keys", has_all_keys)

        # --- 3. Verify project_info ---
        pi = d.get("project_info", {})
        log(3, "project_info fields present",
            all(k in pi for k in ["contractor_name", "start_date", "end_date", "total_budget"]))

        # --- 4. Verify has_baseline is true ---
        log(4, "has_baseline is True", d.get("has_baseline") == True)

        # --- 5. Verify has_reports is true (seeded reports exist) ---
        log(5, "has_reports is True (Phase 4 seeded reports)", d.get("has_reports") == True)

        # --- 6. Verify summary structure ---
        s = d.get("summary", {})
        log(6, "summary has all fields",
            all(k in s for k in ["health_score", "timeline_status", "timeline_color",
                                  "budget_status", "budget_color", "current_phase", "total_phases"]))

        # --- 7. health_score is computed (reports exist) ---
        log(7, "health_score is computed (reports exist)", s.get("health_score") is not None)

        # --- 8. timeline_status reflects risk data (high risk present) ---
        log(8, "timeline_status is Delayed (high risk seeded)", s.get("timeline_status") == "Delayed")
        log(9, "timeline_color is red", s.get("timeline_color") == "red")

        # --- 10. budget_status reflects risk data ---
        log(10, "budget_status is Over (high risk present)", s.get("budget_status") == "Over")
        log(11, "budget_color is red", s.get("budget_color") == "red")

        # --- 12. current_phase exists ---
        cp = s.get("current_phase")
        log(12, "current_phase is not None", cp is not None)

        # --- 13. current_phase has phase_x_of_y ---
        if cp:
            log(13, "phase_x_of_y format", "Phase" in cp.get("phase_x_of_y", "") and "of" in cp.get("phase_x_of_y", ""))
        else:
            log(13, "phase_x_of_y format", False, "current_phase is None")

        # --- 14. total_phases matches phase_breakdown length ---
        phases = d.get("phase_breakdown", [])
        log(14, "total_phases matches phase_breakdown count",
            s.get("total_phases") == len(phases) and len(phases) > 0)

        # --- 15. Each phase has required fields ---
        phase_fields = {"id", "name", "order_index", "planned_duration_weeks",
                        "planned_budget", "planned_start_offset_weeks",
                        "planned_start_date", "planned_end_date",
                        "expected_percent", "is_current", "milestones"}
        all_have_fields = all(phase_fields <= set(p.keys()) for p in phases)
        log(15, "All phases have required fields", all_have_fields)

        # --- 16. Exactly one phase is current ---
        current_count = sum(1 for p in phases if p["is_current"])
        log(16, "Exactly one phase is current", current_count == 1)

        # --- 17. Current phase matches summary.current_phase ---
        current_phase_obj = next((p for p in phases if p["is_current"]), None)
        if current_phase_obj and cp:
            log(17, "Current phase matches summary",
                current_phase_obj["name"] == cp["name"] and current_phase_obj["order_index"] == cp["order_index"])
        else:
            log(17, "Current phase matches summary", False)

        # --- 18. expected_percent logic ---
        today = date.today()
        percent_ok = True
        for p in phases:
            if p["planned_start_date"] and p["planned_end_date"]:
                ps = date.fromisoformat(p["planned_start_date"])
                pe = date.fromisoformat(p["planned_end_date"])
                ep = p["expected_percent"]
                if today < ps and ep != 0.0:
                    percent_ok = False
                elif today > pe and ep != 100.0:
                    percent_ok = False
                elif ps <= today <= pe and not (0.0 < ep < 100.0):
                    percent_ok = False
        log(18, "expected_percent logic correct for all phases", percent_ok)

        # --- 19. Budget breakdown ---
        bb = d.get("budget_breakdown", [])
        log(19, "budget_breakdown has same count as phases", len(bb) == len(phases))

        # --- 20. Budget breakdown fields ---
        bb_fields = {"phase_name", "planned_budget", "budget_percent"}
        all_bb_have_fields = all(bb_fields <= set(b.keys()) for b in bb)
        log(20, "All budget items have required fields", all_bb_have_fields)

        # --- 21. Budget percentages sum to ~100 ---
        if bb:
            budget_sum = round(sum(b["budget_percent"] for b in bb), 1)
            log(21, f"Budget percentages sum to ~100 ({budget_sum}%)", 99.0 <= budget_sum <= 101.0)
        else:
            log(21, "Budget percentages sum to ~100", False, "empty budget_breakdown")

        # --- 22. total_planned_budget matches ---
        if bb:
            budget_sum = sum(b["planned_budget"] for b in bb)
            log(22, "total_planned_budget matches sum of phases",
                abs(budget_sum - d["total_planned_budget"]) < 0.01)
        else:
            log(22, "total_planned_budget matches", False)

        # --- 23. computed_at is valid ISO ---
        log(23, "computed_at is present", bool(d.get("computed_at")))

        # ============================================
        # Dashboard for project WITHOUT baseline
        # ============================================

        # --- 24. Create new project (no baseline) ---
        r = await c.post("/projects", json={
            "name": "No Baseline Project",
            "location": "Abu Dhabi",
            "budget": 5000000,
            "duration_months": 6,
        }, headers=owner_h)
        new_pid = r.json()["id"] if r.status_code in (200, 201) else None
        log(24, "POST /projects (no-baseline project created)", new_pid is not None)

        # --- 25. Dashboard for no-baseline project ---
        r = await c.get(f"/projects/{new_pid}/dashboard", headers=owner_h)
        nd = r.json() if r.status_code == 200 else {}
        log(25, "GET /dashboard (no-baseline project - 200)", r.status_code == 200)

        # --- 26. No-baseline: has_baseline is false ---
        log(26, "No-baseline: has_baseline is False", nd.get("has_baseline") == False)

        # --- 27. No-baseline: phase_breakdown is empty ---
        log(27, "No-baseline: phase_breakdown is empty", nd.get("phase_breakdown") == [])

        # --- 28. No-baseline: summary.current_phase is None ---
        log(28, "No-baseline: current_phase is None",
            nd.get("summary", {}).get("current_phase") is None)

        # --- 29. No-baseline: total_phases is 0 ---
        log(29, "No-baseline: total_phases is 0", nd.get("summary", {}).get("total_phases") == 0)

        # ============================================
        # Contributor can view dashboard
        # ============================================

        # --- 30. Contributor gets 200 ---
        r = await c.get(f"/projects/{pid}/dashboard", headers=contrib_h)
        cd = r.json() if r.status_code == 200 else {}
        log(30, "Contributor can view dashboard (200)", r.status_code == 200)

        # --- 31. Contributor sees same data as owner ---
        log(31, "Contributor sees same project_name",
            cd.get("project_name") == d.get("project_name"))

        # ============================================
        # No auth -> 403
        # ============================================

        r = await c.get(f"/projects/{pid}/dashboard")
        log(32, "No auth -> 403", r.status_code == 403)

        # ============================================
        # Nonexistent project -> 404
        # ============================================
        r = await c.get("/projects/nonexistent/dashboard", headers=owner_h)
        log(33, "Nonexistent project -> 404", r.status_code == 404)

    # ============================================
    # Summary
    # ============================================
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
    print("Running Phase 3 Steps 5-6 E2E tests...")
    print("-" * 60)
    success = asyncio.run(run_tests())
    import sys
    sys.exit(0 if success else 1)
