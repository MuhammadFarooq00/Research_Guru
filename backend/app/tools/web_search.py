from langchain_core.tools import Tool
import asyncio
import time

# Try the new ddgs package first, fall back to duckduckgo_search
try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS


def _ddg_search_text(query: str, max_results: int = 5) -> list:
    """Raw DDGS text search with retry and backoff."""
    last_err = None
    for attempt in range(3):
        try:
            if attempt > 0:
                time.sleep(2 ** attempt)  # 2s, 4s backoff
            ddgs = DDGS()
            results = list(ddgs.text(query, max_results=max_results))
            return results
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"Web search failed after 3 attempts: {last_err}")


def _ddg_search_news(query: str, max_results: int = 5) -> list:
    """Raw DDGS news search with retry and backoff."""
    last_err = None
    for attempt in range(3):
        try:
            if attempt > 0:
                time.sleep(2 ** attempt)
            ddgs = DDGS()
            results = list(ddgs.news(query, max_results=max_results))
            return results
        except Exception as e:
            last_err = e
            continue
    raise RuntimeError(f"News search failed after 3 attempts: {last_err}")


def search_web(query: str, max_results: int = 5) -> str:
    """
    Search the web using DuckDuckGo.
    Returns formatted search results with titles, URLs, and snippets.
    """
    try:
        results = _ddg_search_text(query, max_results=max_results)

        if not results:
            return f"No search results found for '{query}'. Try rephrasing or using different keywords."

        formatted_results = []
        for i, result in enumerate(results, 1):
            formatted_results.append(
                f"{i}. **{result.get('title', 'No title')}**\n"
                f"   URL: {result.get('href', 'No URL')}\n"
                f"   {result.get('body', 'No description')}\n"
            )

        return "\n".join(formatted_results)

    except Exception as e:
        # Return a clear error that lets the agent try a different tool
        return f"Web search temporarily unavailable (error: {type(e).__name__}). Please try wikipedia tool or rephrase your search query."


async def async_search_web(query: str, max_results: int = 5) -> str:
    """Async wrapper for web search — runs in thread pool with timeout guard."""
    loop = asyncio.get_event_loop()
    try:
        result = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: search_web(query, max_results)),
            timeout=20.0,  # Hard 20s timeout per search
        )
        return result
    except asyncio.TimeoutError:
        return f"Web search timed out for query '{query}'. Try a shorter query or use wikipedia tool."
    except Exception as e:
        return f"Web search error ({type(e).__name__}). Try wikipedia tool instead."


def search_news(query: str, max_results: int = 5) -> str:
    """
    Search for recent news using DuckDuckGo.
    """
    try:
        results = _ddg_search_news(query, max_results=max_results)

        if not results:
            return f"No news results found for '{query}'. Try web_search instead."

        formatted_results = []
        for i, result in enumerate(results, 1):
            formatted_results.append(
                f"{i}. **{result.get('title', 'No title')}**\n"
                f"   Source: {result.get('source', 'Unknown')}\n"
                f"   URL: {result.get('url', 'No URL')}\n"
                f"   Date: {result.get('date', 'Unknown date')}\n"
                f"   {result.get('body', 'No description')}\n"
            )

        return "\n".join(formatted_results)

    except Exception as e:
        return f"News search temporarily unavailable ({type(e).__name__}). Try web_search tool instead."


async def async_search_news(query: str, max_results: int = 5) -> str:
    """Async wrapper for news search with timeout guard."""
    loop = asyncio.get_event_loop()
    try:
        result = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: search_news(query, max_results)),
            timeout=20.0,
        )
        return result
    except asyncio.TimeoutError:
        return f"News search timed out for query '{query}'. Try web_search tool instead."
    except Exception as e:
        return f"News search error ({type(e).__name__}). Try web_search tool instead."


# Create LangChain tools
web_search_tool = Tool(
    name="web_search",
    description="""Search the web for information on any topic. Returns up-to-date results from the internet.
IMPORTANT: For current/live/recent information (today's prices, latest news, current events in 2026), ALWAYS include "2026" or "latest" or "today" in your search query.
Examples: "Bitcoin price 2026", "latest AI news 2026", "US economy 2026 outlook".
If this tool returns an error, use wikipedia tool or try a different shorter search query.
Input should be a descriptive search query string.""",
    func=search_web,
    coroutine=async_search_web,
)

news_search_tool = Tool(
    name="news_search",
    description="""Search for RECENT news articles. Use this for breaking news, current events, and recent developments.
This returns the most recent news articles - better than web_search for time-sensitive queries.
If this tool returns an error, fall back to web_search with 'latest' in the query.
Input should be a news search query string.""",
    func=search_news,
    coroutine=async_search_news,
)
