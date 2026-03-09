# Quick Reference: Quota Exceeded Fixes

## What Was Wrong
❌ Multiple LLM instances being created  
❌ No rate limiting between API calls  
❌ Gemini free tier hammered with retries  
❌ API keys exposed in console output  

## What's Fixed Now
✅ Singleton LLM router - one instance per provider  
✅ Automatic request throttling built in  
✅ Gemini retries disabled (max_retries=0)  
✅ Rate limiting before every API call  

## Check Your Setup

### Monitor Rate Limits
```bash
curl http://localhost:8000/api/agents/health/rate-limits
```

### Test a Debate with Rate Limiting
```bash
# Start debate
curl -X POST http://localhost:8000/api/debate/start \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "AI Safety",
    "agent_count": 2,
    "use_production_model": false
  }'

# Check limits after a few requests
curl http://localhost:8000/api/agents/health/rate-limits
```

## Rate Limits by Provider

| Provider | Limit | Notes |
|----------|-------|-------|
| **Gemini** | 15 req/min | Free tier, 1.5M tokens/day total |
| **OpenAI** | 20-10k req/min | Depends on tier, can be upgraded |
| **Groq** | ~30 req/min | Fast inference, good for debates |

## If Still Getting Errors

**Step 1:** Check rate limits
```bash
curl http://localhost:8000/api/agents/health/rate-limits
```

**Step 2:** Wait longer between debates (at least 5 minutes apart)

**Step 3:** Rotate your API keys (SECURITY)
- Google: https://console.cloud.google.com/apis/credentials
- OpenAI: https://platform.openai.com/api-keys
- Update `.env` with new keys

**Step 4:** Use production model for better responses
```json
{
  "topic": "Your topic",
  "use_production_model": true
}
```

## Environment Variable Guide

```env
# Use free Gemini (default)
DEFAULT_MODEL=gemini

# Use OpenAI for production debates
PRODUCTION_MODEL=openai

# Use Groq as fallback
# (auto-selected if default unavailable)
```

## System Behavior

The rate limiter now:
1. Tracks requests in last 60 seconds
2. Enforces minimum 4 second gap between requests
3. Pauses if daily/monthly limits approaching
4. Provides status via health endpoint
5. Logs throttling in server output

You should see messages like:
```
[gemini] Rate limit: waiting 3.2s
```

This is GOOD - it means the system is protecting your quota!

---

**Last Updated:** 2026-02-04  
**Backend:** Running on http://localhost:8000  
**Check API Docs:** http://localhost:8000/docs
