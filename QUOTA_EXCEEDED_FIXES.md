# Quota Exceeded / Rate Limit Issues - FIXES APPLIED

## Problems Identified

1. **Multiple LLM Instance Creation** ✅ FIXED
   - Each agent was creating its own LLM instance, causing duplicate requests
   - Now using singleton `ModelRouter` pattern

2. **No Rate Limiting** ✅ FIXED
   - Gemini free tier: 15 requests/minute limit
   - OpenAI has tier-specific limits
   - No throttling was in place

3. **High Retry Counts** ✅ FIXED
   - Gemini provider was retrying indefinitely on errors
   - Now set to `max_retries=0` for Gemini free tier

4. **Exposed API Keys** ⚠️ ACTION REQUIRED
   - Your OpenAI and Google API keys are visible in `.env`
   - **Immediately rotate these keys** in your API dashboard

---

## Solutions Applied

### 1. Rate Limiter Module
Created: `backend/app/llm/rate_limiter.py`
- Tracks requests per minute for each provider
- Enforces delays between requests
- Prevents quota exhaustion
- Provides status endpoint

### 2. Model Router Updates
Modified: `backend/app/llm/router.py`
- Added `enforce_rate_limit()` calls before API requests
- Prevents concurrent request overload

### 3. Base Agent Optimization
Modified: `backend/app/agents/base_agent.py`
- Removed cached LLM instances
- Uses router's provider on-demand
- Avoids duplicate instance creation

### 4. Gemini Provider Configuration
Modified: `backend/app/llm/providers/gemini.py`
- Disabled retries: `max_retries=0`
- Added timeout: `timeout=30`
- Limits requests to free tier quota

### 5. Health Check Endpoint
Added to: `backend/app/api/routes/agents.py`
```
GET /api/agents/health/rate-limits
```
Shows current rate limit status for all providers

---

## How to Use

### Check Rate Limits
```bash
curl http://localhost:8000/api/agents/health/rate-limits
```

Response example:
```json
{
  "gemini": {
    "provider": "gemini",
    "requests_in_last_minute": 3,
    "limit_per_minute": 15,
    "available_requests": 12
  },
  "openai": {
    "provider": "openai",
    "requests_in_last_minute": 1,
    "limit_per_minute": 60,
    "available_requests": 59
  }
}
```

### What These Rate Limits Mean
- **Gemini**: 15 requests/minute (free tier)
- **OpenAI**: 60 requests/minute (varies by tier)
- **Groq**: 30 requests/minute (conservative estimate)

If you exceed these, the system will automatically wait before making new requests.

---

## Configuration by Provider

### Using Gemini (Default - Free Tier)
Good for: Testing, light usage
- Limit: 15 requests/min, 1.5M tokens/day
- Set in `.env`: `DEFAULT_MODEL=gemini`

### Using OpenAI (Production)
Good for: Higher throughput, better responses
- Limit: Depends on your tier (varies from 20 RPM to 10,000+ RPM)
- Set in `.env`: `DEFAULT_MODEL=openai` or `PRODUCTION_MODEL=openai`
- Ensure you have a paid API key with sufficient balance

### Using Groq (Alternative)
Good for: Fast inference, good for debates
- Limit: ~30 requests/min (conservative)
- Set in `.env`: `DEFAULT_MODEL=groq`

---

## SECURITY ACTION REQUIRED ⚠️

Your API keys were visible in the `.env` file displayed in console. **You must rotate them immediately:**

### Google (Gemini)
1. Go to https://console.cloud.google.com/apis/credentials
2. Delete the compromised API key
3. Create a new one
4. Update `.env` with new key

### OpenAI
1. Go to https://platform.openai.com/api-keys
2. Delete the compromised API key (the one visible in `.env`)
3. Create a new API key
4. Update `.env` with new key

### Groq
1. Go to https://console.groq.com/keys
2. Rotate your API key
3. Update `.env`

---

## Recommendations for Optimal Performance

### 1. Use Different Providers for Different Tasks
```python
# Initialize debates with Gemini (free, fast)
# Run production debates with OpenAI (better quality)
use_production_model=True  # Uses OpenAI for final rounds
```

### 2. Monitor Rate Limits Before Starting Debate
```bash
# Check status before heavy usage
curl http://localhost:8000/api/agents/health/rate-limits
```

### 3. Stagger Requests in Multi-Agent Debates
- With 4 agents, you'll need multiple API calls
- System now automatically throttles to prevent quota issues
- Each round takes ~4-6 seconds per agent

### 4. Consider Caching Responses
If debate topics repeat, cache responses to avoid re-calling APIs

### 5. Upgrade Your Gemini Quota
Google offers:
- Free: 15 req/min, 1.5M tokens/day
- Paid: Higher limits available

---

## Testing Your Fixes

```bash
# 1. Start a debate
POST http://localhost:8000/api/debate/start
{
  "topic": "Is AI beneficial to society?",
  "agent_count": 2,
  "use_production_model": false
}

# 2. Check rate limits
GET http://localhost:8000/api/agents/health/rate-limits

# 3. Start first round (will respect rate limits)
POST http://localhost:8000/api/debate/{debate_id}/round
```

The system will now:
- ✅ Wait between requests if needed
- ✅ Not create duplicate API instances  
- ✅ Respect free tier quotas
- ✅ Provide visibility into quota usage

---

## If You Still Get Quota Errors

1. **Check rate limit status**: Use health endpoint above
2. **Wait longer**: Extend interval between debates
3. **Use different account**: Rotate to fresh API key
4. **Upgrade tier**: Pay for higher limits if needed
5. **Check provider logs**: Verify actual error in API dashboard

---

## Files Modified
- ✅ `backend/app/llm/rate_limiter.py` (NEW)
- ✅ `backend/app/llm/router.py`
- ✅ `backend/app/llm/providers/gemini.py`
- ✅ `backend/app/agents/base_agent.py`
- ✅ `backend/app/api/routes/agents.py`
- ✅ `backend/requirements.txt` (pypdf fix)
