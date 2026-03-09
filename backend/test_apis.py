#!/usr/bin/env python3
"""
Comprehensive API testing script for AgentFamily
Tests all endpoints and identifies errors
"""

import asyncio
import aiohttp
import json
from typing import Dict, List, Any

BASE_URL = "http://localhost:8000"

class APITester:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url
        self.session = None
        self.results = {
            "passed": [],
            "failed": [],
            "errors": []
        }

    async def init_session(self):
        self.session = aiohttp.ClientSession()

    async def close_session(self):
        if self.session:
            await self.session.close()

    async def test_endpoint(self, method: str, endpoint: str, **kwargs) -> tuple[bool, Any]:
        """Test an endpoint and return (success, response_data)"""
        url = f"{self.base_url}{endpoint}"
        try:
            async with self.session.request(method, url, timeout=aiohttp.ClientTimeout(total=30), **kwargs) as resp:
                data = await resp.json() if resp.status < 500 else await resp.text()
                success = 200 <= resp.status < 300
                return success, data
        except Exception as e:
            return False, str(e)

    async def log_result(self, test_name: str, success: bool, response: Any, method: str = "GET", endpoint: str = ""):
        """Log test result"""
        if success:
            self.results["passed"].append({
                "test": test_name,
                "method": method,
                "endpoint": endpoint,
                "response": str(response)[:100] if isinstance(response, str) else "OK"
            })
            print(f"✅ {test_name}")
        else:
            self.results["failed"].append({
                "test": test_name,
                "method": method,
                "endpoint": endpoint,
                "error": response
            })
            print(f"❌ {test_name}: {response}")

    async def run_all_tests(self):
        """Run all API tests"""
        print("\n" + "="*60)
        print("AgentFamily API Testing Suite")
        print("="*60 + "\n")

        # 1. Health & Basic Endpoints
        print("\n📋 1. BASIC ENDPOINTS")
        print("-" * 60)
        success, response = await self.test_endpoint("GET", "/docs")
        await self.log_result("API Documentation (Swagger)", success, response, "GET", "/docs")

        # 2. Agent Endpoints
        print("\n🤖 2. AGENT ENDPOINTS")
        print("-" * 60)
        
        success, response = await self.test_endpoint("GET", "/api/agents/personalities")
        await self.log_result("List Personalities", success, response, "GET", "/api/agents/personalities")
        
        personalities = response if success and isinstance(response, list) else []
        if personalities:
            personality_id = personalities[0].get("id")
            success2, response2 = await self.test_endpoint("GET", f"/api/agents/personalities/{personality_id}")
            await self.log_result(f"Get Personality ({personality_id})", success2, response2, "GET", f"/api/agents/personalities/{personality_id}")

        success, response = await self.test_endpoint("GET", "/api/agents/health/rate-limits")
        await self.log_result("Rate Limit Status", success, response, "GET", "/api/agents/health/rate-limits")

        # 3. Debate Endpoints
        print("\n🎭 3. DEBATE ENDPOINTS")
        print("-" * 60)

        # Start a debate
        debate_data = {
            "topic": "Is artificial intelligence beneficial to society?",
            "agent_count": 3,
            "agent_personalities": [],
            "use_production_model": False
        }
        success, debate_response = await self.test_endpoint(
            "POST", 
            "/api/debate/start",
            json=debate_data
        )
        await self.log_result("Start Debate", success, debate_response, "POST", "/api/debate/start")

        debate_id = None
        if success and isinstance(debate_response, dict):
            debate_id = debate_response.get("debate_id")

        if debate_id:
            print(f"   Debate ID: {debate_id}\n")

            # Get debate status
            success, response = await self.test_endpoint("GET", f"/api/debate/{debate_id}")
            await self.log_result(f"Get Debate Status ({debate_id})", success, response, "GET", f"/api/debate/{debate_id}")

            # Start round
            success, response = await self.test_endpoint("POST", f"/api/debate/{debate_id}/round")
            await self.log_result(f"Start Round", success, response, "POST", f"/api/debate/{debate_id}/round")

            # Wait a bit for round to process
            await asyncio.sleep(2)

            # Get round status
            success, response = await self.test_endpoint("GET", f"/api/debate/{debate_id}/round/1")
            await self.log_result(f"Get Round 1 Status", success, response, "GET", f"/api/debate/{debate_id}/round/1")

            # End debate
            success, response = await self.test_endpoint("POST", f"/api/debate/{debate_id}/end")
            await self.log_result(f"End Debate", success, response, "POST", f"/api/debate/{debate_id}/end")

        # 4. Document Endpoints
        print("\n📄 4. DOCUMENT ENDPOINTS")
        print("-" * 60)

        success, response = await self.test_endpoint("GET", "/api/documents")
        await self.log_result("List Documents", success, response, "GET", "/api/documents")

        # 5. Export Endpoints
        print("\n💾 5. EXPORT ENDPOINTS")
        print("-" * 60)

        if debate_id:
            success, response = await self.test_endpoint(
                "POST",
                f"/api/export/debate/{debate_id}/markdown"
            )
            await self.log_result(f"Export as Markdown", success, response, "POST", f"/api/export/debate/{debate_id}/markdown")

            success, response = await self.test_endpoint(
                "POST",
                f"/api/export/debate/{debate_id}/json"
            )
            await self.log_result(f"Export as JSON", success, response, "POST", f"/api/export/debate/{debate_id}/json")

        # Summary
        print("\n" + "="*60)
        print("TEST SUMMARY")
        print("="*60)
        print(f"✅ Passed: {len(self.results['passed'])}")
        print(f"❌ Failed: {len(self.results['failed'])}")
        print(f"⚠️  Errors: {len(self.results['errors'])}")

        if self.results['failed']:
            print("\n🔴 FAILED TESTS:")
            for test in self.results['failed']:
                print(f"  - {test['test']}: {test['error']}")

        return len(self.results['failed']) == 0


async def main():
    tester = APITester()
    await tester.init_session()
    
    try:
        all_passed = await tester.run_all_tests()
        exit_code = 0 if all_passed else 1
    finally:
        await tester.close_session()
    
    return exit_code


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
