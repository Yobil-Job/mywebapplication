"""
Phase 6 Step 7: Chat E2E Test
Tests: human chat, AI assistant, auto-conversation creation, history.
"""
import asyncio
import httpx

BASE_URL = "http://127.0.0.1:8000"


async def run_tests():
    results = []

    def log(test_num, name, passed, detail=""):
        status = "PASS" if passed else "FAIL"
        results.append((test_num, name, status, detail))
        print(f"  [{status}] {test_num}: {name}" + (f" - {detail}" if detail else ""))

    async with httpx.AsyncClient(base_url=BASE_URL, timeout=60.0) as c:

        # Login
        r = await c.post("/auth/login", json={"email": "owner@demo.com", "password": "pass123"})
        owner_h = {"Authorization": f"Bearer {r.json()['access_token']}"}

        r2 = await c.post("/auth/login", json={"email": "site@demo.com", "password": "pass123"})
        contrib_h = {"Authorization": f"Bearer {r2.json()['access_token']}"}

        r = await c.get("/projects", headers=owner_h)
        pid = r.json()[0]["id"]

        # ============================================
        # HUMAN CHAT
        # ============================================

        # 1. List messages (seeded: 6)
        r = await c.get(f"/projects/{pid}/messages", headers=owner_h)
        log(1, "GET /messages returns 200", r.status_code == 200)
        msgs = r.json()
        log(2, "GET /messages has 6 seeded messages", len(msgs) == 6)

        # 3. Messages are oldest first
        log(3, "Messages ordered oldest first", msgs[0]["created_at"] <= msgs[-1]["created_at"])

        # 4. Messages have sender_name
        log(4, "Messages have sender_name", bool(msgs[0].get("sender_name")))

        # 5. Owner and contributor both appear
        senders = {m["sender_id"] for m in msgs}
        log(5, "Both owner and contributor sent messages", len(senders) == 2)

        # 6. Send a new message (owner)
        r = await c.post(f"/projects/{pid}/messages", json={"content": "Test message from owner"}, headers=owner_h)
        log(6, "POST /messages (owner sends)", r.status_code == 201)
        new_msg = r.json()
        log(7, "New message has sender_name", bool(new_msg.get("sender_name")))
        log(8, "New message content correct", new_msg.get("content") == "Test message from owner")

        # 9. Send a message (contributor)
        r = await c.post(f"/projects/{pid}/messages", json={"content": "Test message from contributor"}, headers=contrib_h)
        log(9, "POST /messages (contributor sends)", r.status_code == 201)

        # 10. List now has 8
        r = await c.get(f"/projects/{pid}/messages", headers=owner_h)
        log(10, "GET /messages has 8 total", len(r.json()) == 8)

        # 11. Empty message rejected
        r = await c.post(f"/projects/{pid}/messages", json={"content": "  "}, headers=owner_h)
        log(11, "POST /messages (empty content - 422)", r.status_code == 422)

        # 12. No auth -> 403
        r = await c.get(f"/projects/{pid}/messages")
        log(12, "No auth -> 403", r.status_code == 403)

        # 13. Contributor can list messages
        r = await c.get(f"/projects/{pid}/messages", headers=contrib_h)
        log(13, "Contributor can list messages", r.status_code == 200)

        # ============================================
        # AI ASSISTANT
        # ============================================

        # 14. Get AI history (seeded: 6 messages = 3 Q&A pairs)
        r = await c.get(f"/projects/{pid}/ai-chat/history", headers=owner_h)
        log(14, "GET /ai-chat/history returns 200", r.status_code == 200)
        history = r.json()
        log(15, "Seeded AI conversation has 6 messages", len(history.get("messages", [])) == 6)
        log(16, "History has conversation_id", bool(history.get("conversation_id")))

        # 17. AI conversation alternates user/assistant
        roles = [m["role"] for m in history["messages"]]
        expected = ["user", "assistant", "user", "assistant", "user", "assistant"]
        log(17, "History alternates user/assistant", roles == expected)

        # 18. Send AI chat message
        r = await c.post(f"/projects/{pid}/ai-chat", json={"message": "What is the project budget?"}, headers=owner_h)
        log(18, "POST /ai-chat returns 200", r.status_code == 200)
        ai_resp = r.json()
        log(19, "AI response has conversation_id", bool(ai_resp.get("conversation_id")))
        log(20, "AI response has user_message", bool(ai_resp.get("user_message", {}).get("content")))
        log(21, "AI response has assistant_message", bool(ai_resp.get("assistant_message", {}).get("content")))
        log(22, "AI assistant message is not empty", len(ai_resp.get("assistant_message", {}).get("content", "")) > 10)

        # 23. History now has 8 messages (6 seeded + 2 new)
        r = await c.get(f"/projects/{pid}/ai-chat/history", headers=owner_h)
        new_history = r.json()
        log(23, "History now has 8 messages", len(new_history["messages"]) == 8)

        # 24. Send another AI message (conversation persists)
        r = await c.post(f"/projects/{pid}/ai-chat", json={"message": "What are the main risks?"}, headers=owner_h)
        log(24, "POST /ai-chat (second question)", r.status_code == 200)

        # 25. History now has 10 messages
        r = await c.get(f"/projects/{pid}/ai-chat/history", headers=owner_h)
        log(25, "History now has 10 messages", len(r.json()["messages"]) == 10)

        # 26. Empty AI message rejected
        r = await c.post(f"/projects/{pid}/ai-chat", json={"message": "  "}, headers=owner_h)
        log(26, "POST /ai-chat (empty - 422)", r.status_code == 422)

        # 27. No auth -> 403
        r = await c.get(f"/projects/{pid}/ai-chat/history")
        log(27, "No auth AI history -> 403", r.status_code == 403)

        # 28. Contributor can use AI chat
        r = await c.post(f"/projects/{pid}/ai-chat", json={"message": "Hello AI"}, headers=contrib_h)
        log(28, "Contributor can chat with AI", r.status_code == 200)

        # 29. New project has no AI history
        r = await c.post("/projects", json={"name": "New Test Project", "location": "Test"}, headers=owner_h)
        new_pid = r.json()["id"]
        r = await c.get(f"/projects/{new_pid}/ai-chat/history", headers=owner_h)
        log(29, "New project AI history is empty", r.status_code == 200 and len(r.json().get("messages", [])) == 0)

        # 30. AI chat on new project creates conversation
        r = await c.post(f"/projects/{new_pid}/ai-chat", json={"message": "Tell me about this project"}, headers=owner_h)
        log(30, "AI chat creates new conversation", r.status_code == 200)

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
    print("Running Phase 6 Chat E2E tests...")
    print("-" * 60)
    success = asyncio.run(run_tests())
    import sys
    sys.exit(0 if success else 1)
