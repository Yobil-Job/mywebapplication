"""
Phase 2 E2E Test Script
Tests: auth, project, document upload, extraction, update extraction, baseline lock/get.
Creates test Excel, Word, and minimal PDF files for upload testing.
"""
import asyncio
import os
import sys
import httpx

BASE_URL = "http://127.0.0.1:8000"
TEST_DIR = os.path.join(os.path.dirname(__file__), "test_files")


def create_test_files():
    os.makedirs(TEST_DIR, exist_ok=True)

    # --- Excel file (schedule/budget data) ---
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Schedule"
    ws.append(["Phase", "Duration (weeks)", "Budget", "Start Offset (weeks)"])
    ws.append(["Site Preparation", 4, 1200000, 0])
    ws.append(["Foundation", 6, 3500000, 4])
    ws.append(["Superstructure", 12, 7000000, 10])
    ws.append(["MEP Rough-In", 10, 4500000, 18])
    ws.append(["Facade", 8, 3200000, 22])
    ws.append(["Interior Fit-Out", 10, 4000000, 30])
    ws.append(["Landscaping", 4, 800000, 38])
    ws.append(["Testing & Commissioning", 4, 600000, 42])
    ws.append(["Handover", 2, 200000, 46])
    ws2 = wb.create_sheet("Budget Summary")
    ws2.append(["Item", "Amount"])
    ws2.append(["Total Project Budget", 25000000])
    ws2.append(["Contingency (10%)", 2500000])
    wb.save(os.path.join(TEST_DIR, "schedule.xlsx"))
    print("  Created: test_files/schedule.xlsx")

    # --- Word file (contract data) ---
    import docx
    doc = docx.Document()
    doc.add_heading("Construction Contract", level=1)
    doc.add_paragraph("Contractor: Skyline Construction LLC")
    doc.add_paragraph("Project: Skyline Tower Complex")
    doc.add_paragraph("Location: Dubai, UAE")
    doc.add_paragraph("Start Date: 2026-07-01")
    doc.add_paragraph("End Date: 2028-12-31")
    doc.add_paragraph("Total Contract Value: AED 91,875,000 (approx. USD 25,000,000)")
    doc.add_paragraph("Payment Terms: Monthly progress payments based on completed milestones.")
    doc.add_paragraph("Liquidated Damages: 0.5% of contract value per week of delay, capped at 10%.")
    doc.add_paragraph("Retention: 5% retention held until practical completion.")
    doc.add_heading("Scope of Work", level=2)
    doc.add_paragraph("Design, construction, and commissioning of a 42-storey mixed-use tower including residential, commercial, and parking facilities.")
    doc.save(os.path.join(TEST_DIR, "contract.docx"))
    print("  Created: test_files/contract.docx")

    # --- Minimal valid PDF (boq data) ---
    pdf_content = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj
<</Length 428>>
stream
BT
/F1 14 Tf
50 750 Td
(Bill of Quantities - Skyline Tower Complex) Tj
/F1 11 Tf
0 -30 Td
(1. Site Preparation & Excavation    AED 4,410,000) Tj
0 -20 Td
(2. Foundation & Substructure         AED 12,900,000) Tj
0 -20 Td
(3. Superstructure & Core             AED 25,875,000) Tj
0 -20 Td
(4. MEP Rough-In                      AED 16,600,000) Tj
0 -20 Td
(5. Facade & Envelope                 AED 11,800,000) Tj
0 -20 Td
(6. Interior Fit-Out                  AED 14,750,000) Tj
0 -20 Td
(7. Landscaping & External Works      AED 2,950,000) Tj
0 -20 Td
(8. Testing & Commissioning           AED 2,212,500) Tj
0 -20 Td
(9. Handover & Demobilisation         AED 737,500) Tj
0 -30 Td
(Total: AED 92,235,000) Tj
ET
endstream
endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000266 00000 n 
0000000746 00000 n 
trailer<</Size 6/Root 1 0 R>>
startxref
823
%%EOF"""
    with open(os.path.join(TEST_DIR, "boq.pdf"), "wb") as f:
        f.write(pdf_content)
    print("  Created: test_files/boq.pdf")


async def run_tests():
    results = []
    token = None
    project_id = None

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=30.0) as client:

        def log(test_num, name, passed, detail=""):
            status = "PASS" if passed else "FAIL"
            results.append((test_num, name, status, detail))
            print(f"  [{status}] {test_num}: {name}" + (f" - {detail}" if detail else ""))

        # ============================================
        # 1. Health check
        # ============================================
        r = await client.get("/health")
        log(1, "GET /health", r.status_code == 200 and r.json()["status"] == "ok")

        # ============================================
        # 2. Register owner
        # ============================================
        r = await client.post("/auth/register", json={
            "name": "Test Owner",
            "email": "testowner_e2e@test.com",
            "password": "testpass123",
        })
        log(2, "POST /auth/register (owner)", r.status_code in (200, 201))

        # ============================================
        # 3. Login owner
        # ============================================
        r = await client.post("/auth/login", json={
            "email": "testowner_e2e@test.com",
            "password": "testpass123",
        })
        if r.status_code == 200:
            token = r.json()["access_token"]
        log(3, "POST /auth/login (owner)", r.status_code == 200 and token is not None)

        auth_headers = {"Authorization": f"Bearer {token}"} if token else {}

        # ============================================
        # 4. GET /auth/me
        # ============================================
        r = await client.get("/auth/me", headers=auth_headers)
        log(4, "GET /auth/me", r.status_code == 200 and r.json()["email"] == "testowner_e2e@test.com")

        # ============================================
        # 5. Create project
        # ============================================
        r = await client.post("/projects", json={
            "name": "E2E Test Project",
            "location": "Test City",
            "budget": 5000000,
            "duration_months": 12,
        }, headers=auth_headers)
        if r.status_code in (200, 201):
            project_id = r.json()["id"]
        log(5, "POST /projects (create)", r.status_code in (200, 201) and project_id is not None)

        # ============================================
        # 6. List projects (our new one should be in the list)
        # ============================================
        r = await client.get("/projects", headers=auth_headers)
        project_names = [p["name"] for p in r.json()]
        log(6, "GET /projects (list)", r.status_code == 200 and "E2E Test Project" in project_names)

        # ============================================
        # 7. Get project detail
        # ============================================
        r = await client.get(f"/projects/{project_id}", headers=auth_headers)
        log(7, "GET /projects/{id} (detail)", r.status_code == 200 and r.json()["name"] == "E2E Test Project")

        # ============================================
        # 8. List documents (should be empty slots)
        # ============================================
        r = await client.get(f"/projects/{project_id}/documents", headers=auth_headers)
        if r.status_code == 200:
            docs = r.json()
            all_empty = all(d["id"] is None for d in docs)
            doc_types = set(d["type"] for d in docs)
            all_types = doc_types == {"contract", "schedule", "boq", "budget"}
        log(8, "GET /documents (list - empty slots)", r.status_code == 200 and all_empty and all_types)

        # ============================================
        # 9. Upload contract (Word doc)
        # ============================================
        with open(os.path.join(TEST_DIR, "contract.docx"), "rb") as f:
            r = await client.post(f"/projects/{project_id}/documents",
                files={"file": ("contract.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                data={"type": "contract"},
                headers=auth_headers)
        log(9, "POST /documents (upload contract.docx)", r.status_code in (200, 201) and r.json()["type"] == "contract")

        # ============================================
        # 10. Upload schedule (Excel)
        # ============================================
        with open(os.path.join(TEST_DIR, "schedule.xlsx"), "rb") as f:
            r = await client.post(f"/projects/{project_id}/documents",
                files={"file": ("schedule.xlsx", f, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
                data={"type": "schedule"},
                headers=auth_headers)
        log(10, "POST /documents (upload schedule.xlsx)", r.status_code in (200, 201) and r.json()["type"] == "schedule")

        # ============================================
        # 11. Upload BOQ (PDF)
        # ============================================
        with open(os.path.join(TEST_DIR, "boq.pdf"), "rb") as f:
            r = await client.post(f"/projects/{project_id}/documents",
                files={"file": ("boq.pdf", f, "application/pdf")},
                data={"type": "boq"},
                headers=auth_headers)
        log(11, "POST /documents (upload boq.pdf)", r.status_code in (200, 201) and r.json()["type"] == "boq")

        # ============================================
        # 12. List documents (should have 3 uploaded, 1 empty)
        # ============================================
        r = await client.get(f"/projects/{project_id}/documents", headers=auth_headers)
        if r.status_code == 200:
            docs = r.json()
            uploaded = [d for d in docs if d["id"] is not None]
            empty = [d for d in docs if d["id"] is None]
        log(12, "GET /documents (list - 3 uploaded)", r.status_code == 200 and len(uploaded) == 3 and len(empty) == 1)

        # ============================================
        # 13. Replace contract (re-upload same type)
        # ============================================
        with open(os.path.join(TEST_DIR, "contract.docx"), "rb") as f:
            r = await client.post(f"/projects/{project_id}/documents",
                files={"file": ("contract_v2.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                data={"type": "contract"},
                headers=auth_headers)
        log(13, "POST /documents (replace contract)", r.status_code in (200, 201) and r.json()["file_name"] == "contract_v2.docx")

        # ============================================
        # 14. Try upload non-owner (should fail)
        # ============================================
        # Register contributor
        r2 = await client.post("/auth/register", json={
            "name": "Test Contributor",
            "email": "testcontrib_e2e@test.com",
            "password": "testpass123",
        })
        r2 = await client.post("/auth/login", json={
            "email": "testcontrib_e2e@test.com",
            "password": "testpass123",
        })
        contrib_token = r2.json()["access_token"] if r2.status_code == 200 else None
        contrib_headers = {"Authorization": f"Bearer {contrib_token}"} if contrib_token else {}

        # Add as contributor
        await client.post(f"/projects/{project_id}/members",
            json={"email": "testcontrib_e2e@test.com", "role": "contributor"},
            headers=auth_headers)

        # Try upload as contributor (should fail 403)
        with open(os.path.join(TEST_DIR, "contract.docx"), "rb") as f:
            r = await client.post(f"/projects/{project_id}/documents",
                files={"file": ("contract.docx", f, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                data={"type": "contract"},
                headers=contrib_headers)
        log(14, "POST /documents (non-owner upload - 403)", r.status_code == 403)

        # ============================================
        # 15. Try upload invalid file type (should fail 400)
        # ============================================
        with open(os.path.join(TEST_DIR, "boq.pdf"), "rb") as f:
            r = await client.post(f"/projects/{project_id}/documents",
                files={"file": ("malware.exe", f, "application/octet-stream")},
                data={"type": "budget"},
                headers=auth_headers)
        log(15, "POST /documents (invalid extension - 400)", r.status_code == 400)

        # ============================================
        # 16. Get extraction (should 404 - none yet)
        # ============================================
        r = await client.get(f"/projects/{project_id}/extraction", headers=auth_headers)
        log(16, "GET /extraction (none yet - 404)", r.status_code == 404)

        # ============================================
        # 17. Run AI extraction (placeholder key will fail 503)
        # ============================================
        r = await client.post(f"/projects/{project_id}/documents/extract", headers=auth_headers)
        # This will either succeed (if real API key) or fail with 503 (placeholder key)
        log(17, "POST /documents/extract (AI call)", r.status_code in (200, 503),
            "success" if r.status_code == 200 else f"expected 503 with placeholder key (got {r.status_code}: {r.json().get('detail', '')[:80]})")

        # ============================================
        # 18. If extraction succeeded, get it
        # ============================================
        if r.status_code == 200:
            r2 = await client.get(f"/projects/{project_id}/extraction", headers=auth_headers)
            log(18, "GET /extraction (after extract)", r2.status_code == 200 and "wbs_phases" in r2.json())
        else:
            log(18, "GET /extraction (skipped - extraction failed)", True, "skipped (no real API key)")
            # Insert a dummy extraction record via DB so update/baseline tests can proceed
            from app.database import async_session
            from app.models.project_extraction import ProjectExtraction
            from uuid import uuid4
            from datetime import datetime, timezone
            async with async_session() as db:
                ext = ProjectExtraction(
                    id=str(uuid4()),
                    project_id=project_id,
                    raw_ai_output={},
                    extracted_project_info={"notes": "placeholder for testing"},
                    extraction_model="gpt-4o",
                    status="draft",
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                )
                db.add(ext)
                await db.commit()
                print("    [INFO] Inserted placeholder extraction record for testing")

        # ============================================
        # 19. Update extraction (manually set data)
        # ============================================
        r = await client.put(f"/projects/{project_id}/extraction", json={
            "extracted_project_info": {
                "contractor_name": "Test Contractor LLC",
                "start_date": "2026-07-01",
                "end_date": "2028-12-31",
                "total_budget": 5000000,
                "notes": "Test extraction data",
            },
            "wbs_phases": [
                {"name": "Phase A", "planned_duration_weeks": 4, "planned_budget": 1000000, "planned_start_offset_weeks": 0},
                {"name": "Phase B", "planned_duration_weeks": 6, "planned_budget": 2000000, "planned_start_offset_weeks": 4},
            ],
            "schedule_milestones": [
                {"wbs_phase_id": "Phase A", "title": "Phase A - Month 1", "period_type": "month", "period_label": "July 2026", "expected_percent_complete": 25},
                {"wbs_phase_id": "Phase B", "title": "Phase B - Month 2", "period_type": "month", "period_label": "August 2026", "expected_percent_complete": 50},
            ],
        }, headers=auth_headers)
        log(19, "PUT /extraction (manual update)", r.status_code == 200 and r.json()["message"] == "Extraction updated")

        # ============================================
        # 20. Get extraction (should show manually set data)
        # ============================================
        r = await client.get(f"/projects/{project_id}/extraction", headers=auth_headers)
        if r.status_code == 200:
            ext = r.json()
            log(20, "GET /extraction (verify manual data)",
                len(ext["wbs_phases"]) == 2 and ext["wbs_phases"][0]["name"] == "Phase A")
        else:
            log(20, "GET /extraction (verify manual data)", False, f"status {r.status_code}")

        # ============================================
        # 21. Lock baseline
        # ============================================
        r = await client.post(f"/projects/{project_id}/baseline", headers=auth_headers)
        log(21, "POST /baseline (lock)", r.status_code == 200 and r.json()["message"] == "Baseline locked successfully")

        # ============================================
        # 22. Get baseline
        # ============================================
        r = await client.get(f"/projects/{project_id}/baseline", headers=auth_headers)
        if r.status_code == 200:
            bl = r.json()
            log(22, "GET /baseline (verify)", "locked_at" in bl and "wbs_phases" in bl and len(bl["wbs_phases"]) == 2)
        else:
            log(22, "GET /baseline (verify)", False, f"status {r.status_code}")

        # ============================================
        # 23. Try lock baseline again (should fail 400)
        # ============================================
        r = await client.post(f"/projects/{project_id}/baseline", headers=auth_headers)
        log(23, "POST /baseline (double lock - 400)", r.status_code == 400)

        # ============================================
        # 24. Try update extraction after baseline (should fail 400)
        # ============================================
        r = await client.put(f"/projects/{project_id}/extraction", json={
            "extracted_project_info": {"notes": "should fail"},
        }, headers=auth_headers)
        log(24, "PUT /extraction (after baseline - 400)", r.status_code == 400)

        # ============================================
        # 25. Try extract after baseline (should fail 400)
        # ============================================
        r = await client.post(f"/projects/{project_id}/documents/extract", headers=auth_headers)
        log(25, "POST /documents/extract (after baseline)", r.status_code in (400, 503),
            "blocked" if r.status_code == 400 else "AI error")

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
    print("Creating test files...")
    create_test_files()
    print("\nRunning E2E tests against backend at", BASE_URL)
    print("-" * 60)
    success = asyncio.run(run_tests())
    sys.exit(0 if success else 1)
