#!/usr/bin/env python3
"""
Launch server and test APIs independently
"""

import subprocess
import time
import sys
import requests
import json

def start_server():
    """Start the backend server in a separate process"""
    print("🚀 Starting backend server on localhost:8001...")
    
    # Use subprocess to start server detached
    try:
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "localhost", "--port", "8001"],
            cwd="d:\\Weiblocks\\complex_agentic_project\\backend",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
        )
        print(f"✅ Server process started (PID: {proc.pid})")
        time.sleep(4)  # Give server time to start
        return proc
    except Exception as e:
        print(f"❌ Failed to start server: {e}")
        return None

def test_api():
    """Run API tests"""
    print("\n" + "="*80)
    print("RUNNING API TESTS")
    print("="*80 + "\n")
    
    BASE_URL = "http://localhost:8001"
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Personalities
    try:
        r = requests.get(f"{BASE_URL}/api/agents/personalities", timeout=5)
        if r.status_code == 200:
            print("✅ PASS | GET /api/agents/personalities")
            print(f"   Response: {json.dumps(r.json(), indent=2)[:300]}")
            tests_passed += 1
        else:
            print(f"❌ FAIL | GET /api/agents/personalities -> HTTP {r.status_code}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ FAIL | GET /api/agents/personalities -> {e}")
        tests_failed += 1
    
    # Test 2: Rate limits
    try:
        r = requests.get(f"{BASE_URL}/api/agents/health/rate-limits", timeout=5)
        if r.status_code == 200:
            print("✅ PASS | GET /api/agents/health/rate-limits")
            print(f"   Response: {json.dumps(r.json(), indent=2)[:300]}")
            tests_passed += 1
        else:
            print(f"❌ FAIL | GET /api/agents/health/rate-limits -> HTTP {r.status_code}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ FAIL | GET /api/agents/health/rate-limits -> {e}")
        tests_failed += 1
    
    # Test 3: Start debate
    try:
        debate_data = {
            "topic": "Should AI be regulated?",
            "personalities": ["skeptic", "optimist"],
            "num_rounds": 1
        }
        r = requests.post(f"{BASE_URL}/api/debate/start", json=debate_data, timeout=10)
        if r.status_code in (200, 201):
            print("✅ PASS | POST /api/debate/start")
            print(f"   Response: {json.dumps(r.json(), indent=2)[:300]}")
            tests_passed += 1
        else:
            print(f"❌ FAIL | POST /api/debate/start -> HTTP {r.status_code}")
            print(f"   Error: {r.text[:200]}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ FAIL | POST /api/debate/start -> {e}")
        tests_failed += 1
    
    # Test 4: Docs
    try:
        r = requests.get(f"{BASE_URL}/docs", timeout=5)
        if r.status_code == 200:
            print("✅ PASS | GET /docs")
            tests_passed += 1
        else:
            print(f"❌ FAIL | GET /docs -> HTTP {r.status_code}")
            tests_failed += 1
    except Exception as e:
        print(f"❌ FAIL | GET /docs -> {e}")
        tests_failed += 1
    
    print("\n" + "="*80)
    print(f"RESULTS: {tests_passed} passed, {tests_failed} failed")
    print("="*80)
    
    return tests_failed == 0

if __name__ == "__main__":
    # Start server
    server_proc = start_server()
    
    # Run tests
    try:
        success = test_api()
        sys.exit(0 if success else 1)
    finally:
        # Cleanup
        if server_proc:
            try:
                import os
                os.killpg(os.getpgid(server_proc.pid), 9)
                print("\n✅ Server stopped")
            except:
                pass
