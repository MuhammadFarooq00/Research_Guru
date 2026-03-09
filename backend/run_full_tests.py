#!/usr/bin/env python3
import asyncio
import aiohttp
import json
import time
import subprocess
import sys
import os
from pathlib import Path

BASE_URL = "http://localhost:8000"
API_PREFIX = f"{BASE_URL}/api"

class APITester:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.results = []
        self.debate_id = None
        
    async def test_endpoint(self, method, endpoint, data=None, name=""):
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{API_PREFIX}{endpoint}"
                
                if method == "GET":
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        result = await resp.json()
                        status = "✅ PASS" if resp.status == 200 else f"❌ FAIL ({resp.status})"
                        self.results.append(f"{status} | {name} | {url}")
                        if resp.status == 200:
                            self.passed += 1
                        else:
                            self.failed += 1
                        return result if resp.status == 200 else None
                        
                elif method == "POST":
                    async with session.post(url, json=data, timeout=aiohttp.ClientTimeout(total=30)) as resp:
                        result = await resp.json()
                        status = "✅ PASS" if resp.status in [200, 201] else f"❌ FAIL ({resp.status})"
                        self.results.append(f"{status} | {name} | {url}")
                        if resp.status in [200, 201]:
                            self.passed += 1
                        else:
                            self.failed += 1
                        return result if resp.status in [200, 201] else None
                        
        except Exception as e:
            self.failed += 1
            self.results.append(f"❌ ERROR | {name} | {str(e)}")
            return None
    
    async def run_tests(self):
        print("\n" + "="*60)
        print("TESTING AgentArena Backend APIs")
        print("="*60 + "\n")
        
        # Test 1: Get Personalities
        print("[1/7] Testing GET /api/agents/personalities...")
        personalities = await self.test_endpoint("GET", "/agents/personalities", name="Get Personalities")
        if personalities:
            print(f"    Found {len(personalities) if isinstance(personalities, list) else 1} personalities")
        
        # Test 2: Start Debate
        print("[2/7] Testing POST /api/debate/start...")
        start_debate = await self.test_endpoint(
            "POST",
            "/debate/start",
            data={
                "topic": "Is AI beneficial to society?",
                "agent_ids": ["agent_1", "agent_2"]
            },
            name="Start Debate"
        )
        if start_debate and isinstance(start_debate, dict):
            self.debate_id = start_debate.get("debate_id")
            print(f"    Debate ID: {self.debate_id}")
        
        # Test 3: Get Debate Status
        if self.debate_id:
            print(f"[3/7] Testing GET /api/debate/{self.debate_id}...")
            await self.test_endpoint("GET", f"/debate/{self.debate_id}", name="Get Debate Status")
        else:
            print("[3/7] Skipping - No debate ID")
        
        # Test 4: Get Rate Limits
        print("[4/7] Testing GET /api/agents/health/rate-limits...")
        await self.test_endpoint("GET", "/agents/health/rate-limits", name="Get Rate Limits")
        
        # Test 5: Get Documents
        print("[5/7] Testing GET /api/documents...")
        await self.test_endpoint("GET", "/documents", name="Get Documents")
        
        # Test 6: Start Debate Round (if we have debate ID)
        if self.debate_id:
            print(f"[6/7] Testing POST /api/debate/{self.debate_id}/round...")
            await self.test_endpoint(
                "POST",
                f"/debate/{self.debate_id}/round",
                data={"max_turns": 2},
                name="Start Round"
            )
        else:
            print("[6/7] Skipping - No debate ID")
        
        # Test 7: Health Check
        print("[7/7] Testing GET /api/agents/health/rate-limits...")
        await self.test_endpoint("GET", "/agents/health/rate-limits", name="Health Check")
        
        # Print Results
        print("\n" + "="*60)
        print("TEST RESULTS")
        print("="*60)
        for result in self.results:
            print(result)
        
        print("\n" + "-"*60)
        print(f"Total: {self.passed} PASSED | {self.failed} FAILED")
        print("-"*60 + "\n")
        
        return self.failed == 0

async def main():
    # Check if server is running
    print("Waiting for server to start...")
    max_retries = 30
    for i in range(max_retries):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{BASE_URL}/docs", timeout=aiohttp.ClientTimeout(total=5)) as resp:
                    if resp.status in [200, 404]:  # docs might not exist but 404 means server is up
                        print("✅ Server is running!\n")
                        break
        except:
            if i < max_retries - 1:
                print(f"   Waiting... ({i+1}/{max_retries})")
                await asyncio.sleep(2)
            else:
                print("❌ Server did not start. Make sure uvicorn is running.")
                sys.exit(1)
    
    tester = APITester()
    success = await tester.run_tests()
    
    if success:
        print("✅ ALL TESTS PASSED!")
        sys.exit(0)
    else:
        print("❌ SOME TESTS FAILED - See details above")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
