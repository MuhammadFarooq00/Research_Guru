#!/usr/bin/env python3
"""
API Test Suite for AgentArena Backend
Tests all endpoints and reports issues
"""

import requests
import json
import asyncio
from typing import Dict, List

BASE_URL = "http://localhost:8001"

class APITester:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.results = []
        self.errors = []
    
    def test_endpoint(self, method: str, endpoint: str, data=None, expected_status=200) -> bool:
        """Test a single endpoint"""
        url = f"{self.base_url}{endpoint}"
        try:
            if method == "GET":
                response = requests.get(url, timeout=5)
            elif method == "POST":
                response = requests.post(url, json=data, timeout=5)
            else:
                return False
            
            success = response.status_code in (200, 201, expected_status)
            status_str = "✅ PASS" if success else f"❌ FAIL (HTTP {response.status_code})"
            
            result = {
                "endpoint": endpoint,
                "method": method,
                "status": response.status_code,
                "success": success,
                "response_sample": str(response.text)[:200] if response.text else "No response"
            }
            
            self.results.append(result)
            print(f"{status_str} | {method:4} {endpoint:40} -> HTTP {response.status_code}")
            
            if not success and response.text:
                print(f"     Response: {response.text[:100]}")
            
            return success
            
        except requests.exceptions.ConnectionError as e:
            print(f"❌ FAIL | {method:4} {endpoint:40} -> CONNECTION ERROR")
            self.errors.append({"endpoint": endpoint, "error": str(e)})
            return False
        except Exception as e:
            print(f"❌ FAIL | {method:4} {endpoint:40} -> {str(e)[:50]}")
            self.errors.append({"endpoint": endpoint, "error": str(e)})
            return False
    
    def run_all_tests(self):
        """Run comprehensive API tests"""
        print("\n" + "="*80)
        print("AGENTARENA API TEST SUITE")
        print("="*80 + "\n")
        
        # Test 1: Health Check
        print("📋 TEST GROUP 1: Health & Status Endpoints")
        print("-" * 80)
        self.test_endpoint("GET", "/docs", expected_status=200)
        self.test_endpoint("GET", "/openapi.json", expected_status=200)
        
        # Test 2: Agent Endpoints
        print("\n📋 TEST GROUP 2: Agent Personality Endpoints")
        print("-" * 80)
        self.test_endpoint("GET", "/api/agents/personalities", expected_status=200)
        self.test_endpoint("GET", "/api/agents/health/rate-limits", expected_status=200)
        
        # Test 3: Debate Creation
        print("\n📋 TEST GROUP 3: Debate Management Endpoints")
        print("-" * 80)
        
        # Start a debate
        debate_data = {
            "topic": "Should AI be regulated by government?",
            "personalities": ["skeptic", "optimist"],
            "num_rounds": 2,
            "model_preference": "gemini"
        }
        self.test_endpoint("POST", "/api/debate/start", data=debate_data, expected_status=200)
        
        # Get debate list
        self.test_endpoint("GET", "/api/debate/list", expected_status=200)
        
        # Test 4: Document Endpoints
        print("\n📋 TEST GROUP 4: Document & RAG Endpoints")
        print("-" * 80)
        self.test_endpoint("GET", "/api/documents", expected_status=200)
        
        # Test 5: Export Endpoints
        print("\n📋 TEST GROUP 5: Export Functionality Endpoints")
        print("-" * 80)
        # These will likely fail without a valid debate ID, which is expected
        self.test_endpoint("GET", "/api/export/list", expected_status=200)
        
        # Print Summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        passed = sum(1 for r in self.results if r["success"])
        failed = len(self.results) - passed
        
        print("\n" + "="*80)
        print("TEST SUMMARY")
        print("="*80)
        print(f"Total Tests: {len(self.results)}")
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        
        if self.errors:
            print(f"\n❌ CONNECTION ERRORS ({len(self.errors)}):")
            for error in self.errors:
                print(f"  - {error['endpoint']}: {error['error']}")
        
        if failed > 0:
            print(f"\n❌ FAILED TESTS:")
            for result in self.results:
                if not result["success"]:
                    print(f"  - {result['method']} {result['endpoint']}: HTTP {result['status']}")
                    if result.get('response_sample'):
                        print(f"    {result['response_sample'][:80]}")
        
        print("\n" + "="*80)
        
        # Save results to file
        with open("api_test_results.json", "w") as f:
            json.dump({
                "summary": {
                    "total": len(self.results),
                    "passed": passed,
                    "failed": failed,
                    "errors": len(self.errors)
                },
                "results": self.results,
                "errors": self.errors
            }, f, indent=2)
        
        print("✅ Results saved to api_test_results.json")

def main():
    tester = APITester(BASE_URL)
    
    # Quick connectivity check
    print(f"\n🔍 Checking connection to {BASE_URL}...")
    try:
        response = requests.get(f"{BASE_URL}/docs", timeout=2)
        print(f"✅ Server is responding (HTTP {response.status_code})\n")
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to server at {BASE_URL}")
        print("   Make sure backend is running: python -m uvicorn app.main:app --host localhost --port 8001")
        return
    except Exception as e:
        print(f"⚠️  Connection check failed: {e}\n")
    
    # Run tests
    tester.run_all_tests()

if __name__ == "__main__":
    main()
