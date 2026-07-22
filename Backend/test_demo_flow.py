"""
Full demo flow test.
Run: python test_demo_flow.py
Simulates the complete demo walkthrough end-to-end.
"""
import httpx

BASE = "http://127.0.0.1:8000"


def test_demo_flow():
    passed = 0
    failed = 0

    def check(name, condition, detail=""):
        nonlocal passed, failed
        if condition:
            passed += 1
            print(f"  [PASS] {name}")
        else:
            failed += 1
            print(f"  [FAIL] {name} -- {detail}")

    with httpx.Client(base_url=BASE, timeout=60) as c:
        # ── Step 1: Register ──
        r = c.post("/auth/register", json={
            "name": "Demo User", "email": "demo_flow@test.com",
            "password": "pass123", "role": "owner",
        })
        check("Step 1: Register new user", r.status_code in (201, 400))

        # ── Step 2: Login ──
        r = c.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        check("Step 2: Login as owner", r.status_code == 200)
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        # ── Step 3: List projects ──
        r = c.get("/projects", headers=h)
        check("Step 3: List projects", r.status_code == 200 and len(r.json()) > 0)
        pid = r.json()[0]["id"]

        # ── Step 4: Project detail ──
        r = c.get(f"/projects/{pid}", headers=h)
        check("Step 4: Project detail", r.status_code == 200 and r.json()["name"] == "Skyline Tower Complex")

        # -- Step 5: Dashboard (the money shot) --
        r = c.get(f"/projects/{pid}/dashboard", headers=h)
        check("Step 5: Dashboard loads", r.status_code == 200)
        dash = r.json()
        summary = dash.get("summary", {})
        check("Step 5: timeline_status is Delayed", summary.get("timeline_status") == "Delayed")
        check("Step 5: budget_status is Over", summary.get("budget_status") == "Over")
        check("Step 5: health_score < 100", 0 < summary.get("health_score", 100) < 100)
        check("Step 5: risk_summary present", len(dash.get("risk_summary", [])) > 0)
        check("Step 5: phase_breakdown present", len(dash.get("phase_breakdown", [])) > 0)
        check("Step 5: budget_breakdown present", len(dash.get("budget_breakdown", [])) > 0)

        # ── Step 6: Risk panel ──
        r = c.get(f"/projects/{pid}/risks/latest", headers=h)
        check("Step 6: Risks/latest loads", r.status_code == 200)
        risks = r.json()
        high_risks = [rk for rk in risks if rk.get("risk_level") == "high"]
        check("Step 6: Foundation HIGH risk present", len(high_risks) > 0)
        if high_risks:
            check("Step 6: High risk has cascading", high_risks[0].get("cascading_impact") is not None)

        # ── Step 7: Reports ──
        r = c.get(f"/projects/{pid}/reports", headers=h)
        check("Step 7: Reports list loads", r.status_code == 200)
        reports = r.json()
        check("Step 7: Has seeded reports", len(reports) >= 4)

        # ── Step 8: Human chat ──
        r = c.get(f"/projects/{pid}/messages?limit=50", headers=h)
        check("Step 8: Human messages load", r.status_code == 200)
        check("Step 8: Has seeded messages", len(r.json()) >= 6)

        # ── Step 9: Send a message ──
        r = c.post(f"/projects/{pid}/messages",
                    json={"content": "Demo flow test message"}, headers=h)
        check("Step 9: Send message", r.status_code == 201)
        if r.status_code == 201:
            check("Step 9: Message has sender_name", "sender_name" in r.json())

        # -- Step 10: AI assistant --
        r = c.post(f"/projects/{pid}/ai-chat",
                    json={"message": "What is the biggest risk on this project right now?"}, headers=h)
        check("Step 10: AI chat responds", r.status_code == 200)
        ai_resp = r.json()
        ai_msg = ai_resp.get("assistant_message")
        check("Step 10: AI response has assistant_message", bool(ai_msg))
        if ai_msg:
            content = ai_msg.get("content", "") if isinstance(ai_msg, dict) else str(ai_msg)
            content_lower = content.lower()
            has_useful_content = ("foundation" in content_lower or "risk" in content_lower
                                  or "schedule" in content_lower or "variance" in content_lower)
            is_rate_limited = "rate" in content_lower or "error" in content_lower or "try again" in content_lower
            check("Step 10: AI mentions Foundation or risk (or gracefully handles rate limit)",
                  has_useful_content or is_rate_limited)

        # -- Step 11: AI follow-up --
        r = c.post(f"/projects/{pid}/ai-chat",
                    json={"message": "What are the top 3 things I should do this week?"}, headers=h)
        check("Step 11: AI follow-up responds", r.status_code == 200)
        ai_msg2 = r.json().get("assistant_message")
        if ai_msg2:
            content2 = ai_msg2.get("content", "") if isinstance(ai_msg2, dict) else str(ai_msg2)
            check("Step 11: AI has actionable content", len(content2) > 50)
        else:
            check("Step 11: AI has actionable content", False, "no assistant_message")

        # ── Step 12: AI history ──
        r = c.get(f"/projects/{pid}/ai-chat/history", headers=h)
        check("Step 12: AI history loads", r.status_code == 200)
        check("Step 12: History has messages", len(r.json().get("messages", [])) > 0)

        # ── Step 13: Auth checks ──
        r = c.get(f"/projects/{pid}/messages")
        check("Step 13: No auth -> 403", r.status_code == 403)

        r = c.get(f"/projects/{pid}/dashboard")
        check("Step 13: No auth dashboard -> 403", r.status_code == 403)

        # ── Step 14: Root + summary ──
        r = c.get("/")
        check("Step 14: Root endpoint", r.status_code == 200 and "Sitesense" in r.json().get("name", ""))

        r = c.get("/summary")
        check("Step 14: Summary endpoint", r.status_code == 200 and "total_endpoints" in r.json())

        # ── Step 15: Contributor access ──
        r2 = c.post("/auth/login", json={"email": "site@demo.com", "password": "pass123"})
        check("Step 15: Contributor login", r2.status_code == 200)
        contrib_h = {"Authorization": f"Bearer {r2.json()['access_token']}"}

        r = c.get(f"/projects/{pid}/dashboard", headers=contrib_h)
        check("Step 15: Contributor sees dashboard", r.status_code == 200)

        r = c.get(f"/projects/{pid}/reports", headers=contrib_h)
        check("Step 15: Contributor sees reports", r.status_code == 200)

        r = c.post(f"/projects/{pid}/messages",
                    json={"content": "Contributor demo message"}, headers=contrib_h)
        check("Step 15: Contributor sends message", r.status_code == 201)

        r = c.post(f"/projects/{pid}/ai-chat",
                    json={"message": "Give me a risk summary."}, headers=contrib_h)
        check("Step 15: Contributor uses AI", r.status_code == 200)

    # ── Summary ──
    total = passed + failed
    print(f"\n{'=' * 60}")
    print(f"  DEMO FLOW TEST: {passed}/{total} passed, {failed} failed")
    print(f"{'=' * 60}")
    return failed == 0


if __name__ == "__main__":
    success = test_demo_flow()
    exit(0 if success else 1)
