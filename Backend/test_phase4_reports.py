"""
Phase 4 Steps 4-7: Report E2E Test (with seeded reports)
Tests: create report, list, detail, media upload, dashboard with reports.
"""
import asyncio
import httpx
import os
import tempfile

BASE_URL = "http://127.0.0.1:8000"
SEED_REPORT_COUNT = 4


async def run_tests():
    results = []

    def log(test_num, name, passed, detail=""):
        status = "PASS" if passed else "FAIL"
        results.append((test_num, name, status, detail))
        print(f"  [{status}] {test_num}: {name}" + (f" - {detail}" if detail else ""))

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as c:

        r = await c.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        owner_h = {"Authorization": f"Bearer {r.json()['access_token']}"}

        r2 = await c.post("/auth/login", json={"email": "site@demo.com", "password": "pass123"})
        contrib_h = {"Authorization": f"Bearer {r2.json()['access_token']}"}

        r = await c.get("/projects", headers=owner_h)
        pid = r.json()[0]["id"]

        r = await c.get(f"/projects/{pid}/dashboard", headers=owner_h)
        phases = r.json()["phase_breakdown"]
        phase_id = phases[0]["id"]
        phase_name = phases[0]["name"]

        # ============================================
        # 1. Dashboard shows has_reports=True (seed data)
        # ============================================
        r = await c.get(f"/projects/{pid}/dashboard", headers=owner_h)
        d = r.json()
        log(1, "Dashboard has_reports=True (seed data)", d["has_reports"] == True)
        log(2, "Dashboard health_score is computed", d["summary"]["health_score"] is not None)

        # ============================================
        # 3. List reports (seed has 4)
        # ============================================
        r = await c.get(f"/projects/{pid}/reports", headers=owner_h)
        log(3, "GET /reports (4 seeded reports)", r.status_code == 200 and len(r.json()) == SEED_REPORT_COUNT)

        # ============================================
        # 4. Create report (POST /reports)
        # ============================================
        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": phase_id,
            "period_label": "July 2026",
            "completed_text": "Excavation of zone A completed. Foundation prep underway.",
            "not_completed_text": "Zone B excavation delayed due to soil conditions.",
            "reason_text": "Unexpected rock formation encountered at 3m depth.",
            "reported_percent_complete": 35.0,
        }, headers=owner_h)
        log(4, "POST /reports (create)", r.status_code in (200, 201))
        report = r.json() if r.status_code in (200, 201) else {}
        report_id = report.get("id")

        # ============================================
        # 5-8. Verify report fields
        # ============================================
        log(5, "Report has correct wbs_phase_name", report.get("wbs_phase_name") == phase_name)
        log(6, "Report has submitted_by_name", bool(report.get("submitted_by_name")))
        log(7, "Report period_label is July 2026", report.get("period_label") == "July 2026")
        log(8, "Report percent is 35.0", report.get("reported_percent_complete") == 35.0)

        # ============================================
        # 9. Create returns ReportDetail (media list)
        # ============================================
        log(9, "Create returns ReportDetail with media list", isinstance(report.get("media"), list) and len(report["media"]) == 0)

        # ============================================
        # 10. List reports (seed + 1 new = 5)
        # ============================================
        r = await c.get(f"/projects/{pid}/reports", headers=owner_h)
        all_reports = r.json()
        log(10, "GET /reports (5 reports: 4 seed + 1 new)", r.status_code == 200 and len(all_reports) == SEED_REPORT_COUNT + 1)

        # ============================================
        # 11-12. Get report detail
        # ============================================
        r = await c.get(f"/projects/{pid}/reports/{report_id}", headers=owner_h)
        log(11, "GET /reports/{id} (detail)", r.status_code == 200 and r.json()["id"] == report_id)
        log(12, "Detail has media list", isinstance(r.json().get("media"), list))

        # ============================================
        # 13. Get nonexistent report
        # ============================================
        r = await c.get(f"/projects/{pid}/reports/nonexistent", headers=owner_h)
        log(13, "GET /reports/{id} (nonexistent - 404)", r.status_code == 404)

        # ============================================
        # 14-16. Upload media to report
        # ============================================
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp.write(b"\xff\xd8\xff\xe0" + b"\x00" * 100)
            tmp_path = tmp.name

        try:
            with open(tmp_path, "rb") as f:
                r = await c.post(
                    f"/projects/{pid}/reports/{report_id}/media",
                    files={"file": ("site_photo.jpg", f, "image/jpeg")},
                    headers=owner_h,
                )
            log(14, "POST /reports/{id}/media (upload image)", r.status_code in (200, 201))
            media = r.json() if r.status_code in (200, 201) else {}
            log(15, "Media has correct media_type", media.get("media_type") == "image")
            log(16, "Media has file_url", bool(media.get("file_url")))
        finally:
            os.unlink(tmp_path)

        # ============================================
        # 17. Upload second media
        # ============================================
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
            tmp.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
            tmp_path = tmp.name

        try:
            with open(tmp_path, "rb") as f:
                r = await c.post(
                    f"/projects/{pid}/reports/{report_id}/media",
                    files={"file": ("progress.png", f, "image/png")},
                    headers=owner_h,
                )
            log(17, "POST /reports/{id}/media (second image)", r.status_code in (200, 201))
        finally:
            os.unlink(tmp_path)

        # ============================================
        # 18. Report detail now shows 2 media
        # ============================================
        r = await c.get(f"/projects/{pid}/reports/{report_id}", headers=owner_h)
        detail = r.json()
        log(18, "Detail shows 2 media items", len(detail.get("media", [])) == 2)

        # ============================================
        # 19-20. List shows media_count and thumbnails for our report
        # ============================================
        r = await c.get(f"/projects/{pid}/reports", headers=owner_h)
        our_report_in_list = next((rpt for rpt in r.json() if rpt["id"] == report_id), None)
        log(19, "List shows media_count=2 for our report", our_report_in_list is not None and our_report_in_list.get("media_count") == 2)
        log(20, "List shows 2 thumbnails", our_report_in_list is not None and len(our_report_in_list.get("media_thumbnails", [])) == 2)

        # ============================================
        # 21. Upload invalid media type (should fail 400)
        # ============================================
        with tempfile.NamedTemporaryFile(suffix=".exe", delete=False) as tmp:
            tmp.write(b"MZ" + b"\x00" * 100)
            tmp_path = tmp.name

        try:
            with open(tmp_path, "rb") as f:
                r = await c.post(
                    f"/projects/{pid}/reports/{report_id}/media",
                    files={"file": ("malware.exe", f, "application/octet-stream")},
                    headers=owner_h,
                )
            log(21, "POST /media (invalid type - 400)", r.status_code == 400)
        finally:
            os.unlink(tmp_path)

        # ============================================
        # 22. Upload media to nonexistent report
        # ============================================
        with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
            tmp.write(b"\xff\xd8\xff\xe0" + b"\x00" * 100)
            tmp_path = tmp.name

        try:
            with open(tmp_path, "rb") as f:
                r = await c.post(
                    f"/projects/{pid}/reports/nonexistent/media",
                    files={"file": ("photo.jpg", f, "image/jpeg")},
                    headers=owner_h,
                )
            log(22, "POST /media (nonexistent report - 404)", r.status_code == 404)
        finally:
            os.unlink(tmp_path)

        # ============================================
        # 23. Create second report for different phase
        # ============================================
        phase2_id = phases[1]["id"]
        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": phase2_id,
            "period_label": "July 2026",
            "completed_text": "Foundation piling started.",
            "reported_percent_complete": 10.0,
        }, headers=owner_h)
        log(23, "POST /reports (second report)", r.status_code in (200, 201))

        # ============================================
        # 24. List reports (seed 4 + 2 new = 6)
        # ============================================
        r = await c.get(f"/projects/{pid}/reports", headers=owner_h)
        reports = r.json()
        log(24, "GET /reports (6 total: 4 seed + 2 new)", len(reports) == SEED_REPORT_COUNT + 2)
        log(24, "  Newest report is our second", reports[0]["wbs_phase_id"] == phase2_id)

        # ============================================
        # 25. Validation: percent out of range
        # ============================================
        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": phase_id,
            "period_label": "August 2026",
            "reported_percent_complete": 150,
        }, headers=owner_h)
        log(25, "POST /reports (150% - validation error)", r.status_code == 422)

        # ============================================
        # 26. Validation: empty period
        # ============================================
        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": phase_id,
            "period_label": "  ",
            "reported_percent_complete": 50,
        }, headers=owner_h)
        log(26, "POST /reports (empty period - validation error)", r.status_code == 422)

        # ============================================
        # 27. Invalid phase ID
        # ============================================
        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": "nonexistent-phase",
            "period_label": "July 2026",
            "reported_percent_complete": 50,
        }, headers=owner_h)
        log(27, "POST /reports (invalid phase - 400)", r.status_code == 400)

        # ============================================
        # 28-29. Dashboard after reports
        # ============================================
        r = await c.get(f"/projects/{pid}/dashboard", headers=owner_h)
        d = r.json()
        log(28, "Dashboard has_reports=True", d["has_reports"] == True)
        log(29, "Dashboard health_score is computed", d["summary"]["health_score"] is not None)

        # ============================================
        # 30. No auth -> 403
        # ============================================
        r = await c.get(f"/projects/{pid}/reports")
        log(30, "No auth -> 403", r.status_code == 403)

        # ============================================
        # 31. Contributor can list reports
        # ============================================
        r = await c.get(f"/projects/{pid}/reports", headers=contrib_h)
        log(31, "Contributor can list reports (200)", r.status_code == 200 and len(r.json()) >= SEED_REPORT_COUNT)

        # ============================================
        # 32. Contributor can view report detail
        # ============================================
        r = await c.get(f"/projects/{pid}/reports/{report_id}", headers=contrib_h)
        log(32, "Contributor can view report detail (200)", r.status_code == 200)

        # ============================================
        # 33. Owner can also submit reports
        # ============================================
        r = await c.post(f"/projects/{pid}/reports", json={
            "wbs_phase_id": phases[2]["id"],
            "period_label": "Week 10",
            "completed_text": "Slab poured.",
            "reported_percent_complete": 80.0,
        }, headers=owner_h)
        log(33, "Owner can submit report (201)", r.status_code in (200, 201))

        # ============================================
        # 34. Invalid JSON body
        # ============================================
        r = await c.post(f"/projects/{pid}/reports", json={}, headers=owner_h)
        log(34, "Empty body -> 422", r.status_code == 422)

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
    print("Running Phase 4 E2E tests (with seeded reports)...")
    print("-" * 60)
    success = asyncio.run(run_tests())
    import sys
    sys.exit(0 if success else 1)
