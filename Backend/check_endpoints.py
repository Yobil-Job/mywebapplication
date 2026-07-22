"""
Endpoint health check.
Run: python check_endpoints.py
Tests every endpoint returns the expected status code.
"""
import httpx

BASE = "http://127.0.0.1:8000"


def check():
    results = []

    with httpx.Client(base_url=BASE, timeout=30) as client:
        # -- Unauthenticated endpoints --
        tests = [
            ("GET",  "/health",    None, 200),
            ("GET",  "/",          None, 200),
        ]

        for method, path, body, expected in tests:
            try:
                r = client.get(path) if method == "GET" else client.post(path, json=body)
                status = "PASS" if r.status_code == expected else "FAIL"
                results.append((f"{method} {path}", r.status_code, expected, status))
            except Exception:
                results.append((f"{method} {path}", "ERR", expected, "FAIL"))

        # -- Register a test user --
        try:
            r = client.post("/auth/register", json={
                "name": "Check User", "email": "check_endpoint@test.com",
                "password": "pass123", "role": "owner",
            })
            reg_status = "PASS" if r.status_code in (201, 400) else "FAIL"
            results.append(("POST /auth/register", r.status_code, "201|400", reg_status))
        except Exception:
            results.append(("POST /auth/register", "ERR", "201|400", "FAIL"))

        # -- Login --
        login = client.post("/auth/login", json={
            "email": "owner@demo.com", "password": "pass123",
        })
        if login.status_code != 200:
            print("FATAL: Cannot login as owner. Run seed_demo.py first.")
            return
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        results.append(("POST /auth/login", 200, 200, "PASS"))

        # -- Get project ID --
        projects_resp = client.get("/projects", headers=headers)
        if projects_resp.status_code != 200 or not projects_resp.json():
            print("FATAL: No projects found. Run seed_demo.py first.")
            return
        pid = projects_resp.json()[0]["id"]

        # -- Authenticated GET endpoints --
        auth_tests = [
            ("GET", f"/auth/me"),
            ("GET", f"/projects"),
            ("GET", f"/projects/{pid}"),
            ("GET", f"/projects/{pid}/members"),
            ("GET", f"/projects/{pid}/documents"),
            ("GET", f"/projects/{pid}/extraction"),
            ("GET", f"/projects/{pid}/baseline"),
            ("GET", f"/projects/{pid}/dashboard"),
            ("GET", f"/projects/{pid}/reports"),
            ("GET", f"/projects/{pid}/risks"),
            ("GET", f"/projects/{pid}/risks/latest"),
            ("GET", f"/projects/{pid}/messages?limit=10"),
            ("GET", f"/projects/{pid}/ai-chat/history"),
            ("GET", f"/summary"),
        ]

        for method, path in auth_tests:
            try:
                r = client.get(path, headers=headers)
                status = "PASS" if r.status_code == 200 else "FAIL"
                results.append((f"{method} {path}", r.status_code, 200, status))
            except Exception:
                results.append((f"{method} {path}", "ERR", 200, "FAIL"))

        # -- POST endpoints (write operations) --
        post_tests = [
            ("POST", f"/projects/{pid}/messages",
             {"content": "Endpoint check test message"}, 201),
            ("POST", f"/projects/{pid}/reports",
             {
                 "wbs_phase_id": "nonexistent",
                 "period_label": "Check",
                 "completed_text": "Test.",
                 "not_completed_text": "None.",
                 "reason_text": "",
                 "reported_percent_complete": 50.0,
             }, 400),
        ]

        for method, path, body, expected in post_tests:
            try:
                r = client.post(path, json=body, headers=headers)
                status = "PASS" if r.status_code == expected else "FAIL"
                results.append((f"{method} {path}", r.status_code, expected, status))
            except Exception:
                results.append((f"{method} {path}", "ERR", expected, "FAIL"))

    # -- Print results --
    passed = sum(1 for _, _, _, s in results if s == "PASS")
    total = len(results)
    print(f"\n{'=' * 60}")
    print(f"  ENDPOINT HEALTH CHECK: {passed}/{total} passed")
    print(f"{'=' * 60}")
    for name, got, expected, status in results:
        icon = "[OK]" if status == "PASS" else "[FAIL]"
        print(f"  {icon} {name:<55} got={got} expected={expected}")
    print(f"{'=' * 60}")
    if passed == total:
        print("  ALL ENDPOINTS HEALTHY")
    else:
        print(f"  {total - passed} ENDPOINTS FAILED")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    check()
