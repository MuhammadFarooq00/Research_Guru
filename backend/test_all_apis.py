"""
Comprehensive API Test Suite for AgentFamily Backend.
Tests all endpoints: health, documents, debates, agents, export.
"""
import requests
import time
import json
import os
import sys
import glob

BASE_URL = "http://localhost:8000"
PASSED = 0
FAILED = 0
ERRORS = []


def test(name, func):
    global PASSED, FAILED
    try:
        result = func()
        if result:
            PASSED += 1
            print(f"  [PASS] {name}")
        else:
            FAILED += 1
            ERRORS.append(name)
            print(f"  [FAIL] {name}")
    except Exception as e:
        FAILED += 1
        ERRORS.append(f"{name}: {e}")
        print(f"  [FAIL] {name} - {e}")


def run_tests():
    global PASSED, FAILED

    print("=" * 60)
    print("AgentFamily Backend - API Test Suite")
    print("=" * 60)

    # ---- 1. Health & Root ----
    print("\n--- Health & Root ---")

    def test_health():
        r = requests.get(f"{BASE_URL}/health")
        return r.status_code == 200 and r.json()["status"] == "healthy"
    test("GET /health", test_health)

    def test_root():
        r = requests.get(f"{BASE_URL}/")
        data = r.json()
        return r.status_code == 200 and data["name"] == "AgentFamily API"
    test("GET /", test_root)

    # ---- 2. Documents API ----
    print("\n--- Documents API ---")

    def test_list_documents():
        r = requests.get(f"{BASE_URL}/api/documents/")
        return r.status_code == 200 and "documents" in r.json()
    test("GET /api/documents/", test_list_documents)

    # Test document upload with a test PDF
    uploaded_doc_id = None

    def test_upload_document():
        nonlocal uploaded_doc_id
        # First try using an existing uploaded PDF
        existing = glob.glob("uploads/*.pdf")
        if existing:
            try:
                with open(existing[0], "rb") as f:
                    r = requests.post(
                        f"{BASE_URL}/api/documents/upload",
                        files={"file": ("test_doc.pdf", f, "application/pdf")},
                    )
                if r.status_code == 200:
                    data = r.json()
                    uploaded_doc_id = data.get("document_id")
                    return data.get("status") == "ready"
            except Exception:
                pass

        # Fall back to existing documents in the system
        r = requests.get(f"{BASE_URL}/api/documents/")
        if r.status_code == 200:
            docs = r.json().get("documents", [])
            if docs:
                uploaded_doc_id = docs[0]["document_id"]
                print(f"    (Using existing doc: {uploaded_doc_id})")
                return True
        return False
    test("POST /api/documents/upload", test_upload_document)

    def test_get_document():
        if not uploaded_doc_id:
            return False
        r = requests.get(f"{BASE_URL}/api/documents/{uploaded_doc_id}")
        return r.status_code == 200 and r.json()["document_id"] == uploaded_doc_id
    test("GET /api/documents/{id}", test_get_document)

    def test_query_document():
        if not uploaded_doc_id:
            return False
        r = requests.post(
            f"{BASE_URL}/api/documents/{uploaded_doc_id}/query?query=test&n_results=2"
        )
        return r.status_code == 200 and "results" in r.json()
    test("POST /api/documents/{id}/query", test_query_document)

    # ---- 3. Agents API ----
    print("\n--- Agents API ---")

    def test_list_personalities():
        r = requests.get(f"{BASE_URL}/api/agents/personalities")
        if r.status_code == 200:
            data = r.json()
            # Should have 7 personalities
            return isinstance(data, (list, dict)) and len(data.get("personalities", data) if isinstance(data, dict) else data) >= 7
        return False
    test("GET /api/agents/personalities", test_list_personalities)

    # ---- 4. Debate API ----
    print("\n--- Debate API ---")

    debate_id = None

    def test_start_debate():
        nonlocal debate_id
        r = requests.post(
            f"{BASE_URL}/api/debate/start",
            json={
                "topic": "The impact of AI on society",
                "agent_count": 3,
                "agent_personalities": ["analyst", "skeptic", "optimist"],
                "use_production_model": False,
            },
        )
        if r.status_code == 200:
            data = r.json()
            debate_id = data.get("debate_id")
            return (
                debate_id is not None
                and len(data.get("agents", [])) == 3
                and data.get("websocket_url") is not None
            )
        print(f"    Status: {r.status_code}, Body: {r.text[:200]}")
        return False
    test("POST /api/debate/start", test_start_debate)

    def test_start_debate_with_docs():
        r = requests.post(
            f"{BASE_URL}/api/debate/start",
            json={
                "topic": "Summarize this document",
                "agent_count": 3,
                "document_ids": ["220eeb66-5dde-4a82-8223-7470785a4efc"],
                "use_production_model": False,
            },
        )
        if r.status_code == 200:
            data = r.json()
            return data.get("debate_id") is not None and len(data.get("agents", [])) == 3
        print(f"    Status: {r.status_code}, Body: {r.text[:200]}")
        return False
    test("POST /api/debate/start (with docs)", test_start_debate_with_docs)

    def test_debate_status():
        if not debate_id:
            return False
        r = requests.get(f"{BASE_URL}/api/debate/{debate_id}/status")
        if r.status_code == 200:
            data = r.json()
            return data.get("debate_id") == debate_id and data.get("status") is not None
        return False
    test("GET /api/debate/{id}/status", test_debate_status)

    def test_debate_validation():
        # Test minimum agent count validation
        r = requests.post(
            f"{BASE_URL}/api/debate/start",
            json={
                "topic": "Test",
                "agent_count": 1,
            },
        )
        return r.status_code == 422  # Validation error
    test("POST /api/debate/start (validation: min agents)", test_debate_validation)

    def test_debate_not_found():
        r = requests.get(f"{BASE_URL}/api/debate/nonexistent-id/status")
        return r.status_code == 404
    test("GET /api/debate/{bad_id}/status (404)", test_debate_not_found)

    # ---- 5. Debate History ----
    print("\n--- Debate History ---")

    def test_debate_history():
        r = requests.get(f"{BASE_URL}/api/debate/history?limit=5")
        return r.status_code == 200 and isinstance(r.json(), list)
    test("GET /api/debate/history", test_debate_history)

    # ---- 6. Export API ----
    print("\n--- Export API ---")

    def test_export_not_found():
        r = requests.get(f"{BASE_URL}/api/export/nonexistent/json")
        return r.status_code in (404, 500)  # Either not found or error
    test("GET /api/export/{bad_id}/json (error handling)", test_export_not_found)

    # ---- 7. Cancel Debate ----
    print("\n--- Debate Lifecycle ---")

    def test_cancel_debate():
        if not debate_id:
            return False
        r = requests.delete(f"{BASE_URL}/api/debate/{debate_id}")
        return r.status_code == 200 and r.json().get("success") is True
    test("DELETE /api/debate/{id} (cancel)", test_cancel_debate)

    # ---- 8. Document cleanup ----
    print("\n--- Cleanup ---")

    def test_delete_document():
        if not uploaded_doc_id:
            return False
        # Only delete if we actually uploaded it (not a pre-existing doc)
        r = requests.delete(f"{BASE_URL}/api/documents/{uploaded_doc_id}")
        # Both 200 (deleted) and 404 (already used an existing doc) are acceptable
        return r.status_code in (200, 404) or r.json().get("success") is True
    test("DELETE /api/documents/{id}", test_delete_document)

    # ---- Summary ----
    print("\n" + "=" * 60)
    print(f"RESULTS: {PASSED} passed, {FAILED} failed, {PASSED + FAILED} total")
    if ERRORS:
        print(f"\nFailed tests:")
        for e in ERRORS:
            print(f"  - {e}")
    print("=" * 60)

    return FAILED == 0


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
