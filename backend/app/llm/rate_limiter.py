import asyncio
import time
from typing import Optional
from datetime import datetime, timedelta


class RateLimiter:
    """
    Rate limiter for API providers to avoid quota exceeded errors.
    Tracks requests per minute and enforces delays.
    """

    def __init__(self, provider: str, requests_per_minute: int = 15):
        self.provider = provider
        self.requests_per_minute = requests_per_minute
        self.requests: list[float] = []  # Timestamps of recent requests
        self.min_interval = 60.0 / requests_per_minute  # Seconds between requests

    async def wait_if_needed(self):
        """Wait if necessary to respect rate limit."""
        now = time.time()
        
        # Remove old requests outside the 60-second window
        self.requests = [req_time for req_time in self.requests if now - req_time < 60.0]
        
        # If we've hit the limit, wait
        if len(self.requests) >= self.requests_per_minute:
            # Wait until the oldest request is outside the window
            oldest_request = self.requests[0]
            wait_time = 60.0 - (now - oldest_request) + 0.1  # Small buffer
            if wait_time > 0:
                print(f"[{self.provider}] Rate limit: waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)
                now = time.time()
                self.requests = [req_time for req_time in self.requests if now - req_time < 60.0]
        
        # Also enforce minimum interval between requests
        if self.requests:
            last_request = self.requests[-1]
            time_since_last = now - last_request
            if time_since_last < self.min_interval:
                sleep_time = self.min_interval - time_since_last
                await asyncio.sleep(sleep_time)
                now = time.time()
        
        # Record this request
        self.requests.append(time.time())

    def get_status(self) -> dict:
        """Get current rate limit status."""
        now = time.time()
        recent = [req for req in self.requests if now - req < 60.0]
        return {
            "provider": self.provider,
            "requests_in_last_minute": len(recent),
            "limit_per_minute": self.requests_per_minute,
            "available_requests": self.requests_per_minute - len(recent),
        }


# Global rate limiters for each provider
_rate_limiters = {
    "gemini": RateLimiter("gemini", requests_per_minute=15),  # Gemini free tier limit
    "openai": RateLimiter("openai", requests_per_minute=60),  # RPM varies by tier
    "groq": RateLimiter("groq", requests_per_minute=30),      # Conservative estimate
}


async def enforce_rate_limit(provider: str):
    """Enforce rate limit for a specific provider."""
    if provider in _rate_limiters:
        await _rate_limiters[provider].wait_if_needed()


def get_rate_limiter(provider: str) -> RateLimiter:
    """Get the rate limiter for a provider."""
    return _rate_limiters.get(provider)


def get_all_rate_limit_status() -> dict:
    """Get status of all rate limiters."""
    return {
        provider: limiter.get_status()
        for provider, limiter in _rate_limiters.items()
    }
