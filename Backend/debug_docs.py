import httpx, asyncio

async def debug():
    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000") as c:
        # Login as test owner
        r = await c.post("/auth/login", json={"email": "testowner_e2e@test.com", "password": "testpass123"})
        if r.status_code != 200:
            r = await c.post("/auth/register", json={"name": "Test Owner", "email": "testowner_e2e@test.com", "password": "testpass123"})
            r = await c.post("/auth/login", json={"email": "testowner_e2e@test.com", "password": "testpass123"})
        token = r.json()["access_token"]
        h = {"Authorization": f"Bearer {token}"}

        # Create project
        r = await c.post("/projects", json={"name": "Debug Project", "location": "X", "budget": 1000, "duration_months": 1}, headers=h)
        pid = r.json()["id"]
        print(f"Created project: {pid}")

        # List docs BEFORE any upload
        r = await c.get(f"/projects/{pid}/documents", headers=h)
        docs = r.json()
        print(f"\nDocuments BEFORE upload ({len(docs)} total):")
        for d in docs:
            print(f"  type={d['type']}, id={d['id']}, fname={d['file_name']}")

        all_empty = all(d["id"] is None for d in docs)
        types_list = [d["type"] for d in docs]
        expected_types = ["contract", "schedule", "boq", "budget"]
        print(f"\nall_empty={all_empty}")
        print(f"types_list={types_list}")
        print(f"expected={expected_types}")
        print(f"types match={types_list == expected_types}")

asyncio.run(debug())
