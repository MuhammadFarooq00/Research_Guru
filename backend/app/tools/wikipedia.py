from langchain_core.tools import Tool
import httpx
import asyncio


WIKIPEDIA_API_URL = "https://en.wikipedia.org/api/rest_v1"
WIKIPEDIA_SEARCH_URL = "https://en.wikipedia.org/w/api.php"

# Shared async client for the entire process — avoids creating a new client per call
_async_client: httpx.AsyncClient | None = None


def _get_async_client() -> httpx.AsyncClient:
    global _async_client
    if _async_client is None or _async_client.is_closed:
        _async_client = httpx.AsyncClient(timeout=12.0)
    return _async_client


def search_wikipedia(query: str) -> str:
    """
    Search Wikipedia and return a summary of the most relevant article.
    Synchronous version with a single client (no per-call overhead).
    """
    try:
        search_params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": 3,
        }

        with httpx.Client(timeout=12.0) as client:
            search_response = client.get(WIKIPEDIA_SEARCH_URL, params=search_params)
            search_data = search_response.json()

            search_results = search_data.get("query", {}).get("search", [])
            if not search_results:
                return f"No Wikipedia articles found for: {query}"

            title = search_results[0]["title"]
            summary_url = f"{WIKIPEDIA_API_URL}/page/summary/{title.replace(' ', '_')}"
            summary_response = client.get(summary_url)
            summary_data = summary_response.json()

        extract = summary_data.get("extract", "No summary available.")
        page_url = summary_data.get("content_urls", {}).get("desktop", {}).get("page", "")

        result = f"**{title}**\n\n{extract[:1500]}"
        if page_url:
            result += f"\n\nSource: {page_url}"

        if len(search_results) > 1:
            result += "\n\n**Related articles:**\n"
            for article in search_results[1:]:
                result += f"- {article['title']}\n"

        return result

    except httpx.TimeoutException:
        return f"Wikipedia lookup timed out for '{query}'. Try a more specific query."
    except Exception as e:
        return f"Wikipedia search error ({type(e).__name__}). Try web_search tool instead."


async def async_search_wikipedia(query: str) -> str:
    """Async version of Wikipedia search — reuses shared client, has timeout guard."""
    try:
        search_params = {
            "action": "query",
            "list": "search",
            "srsearch": query,
            "format": "json",
            "srlimit": 3,
        }

        client = _get_async_client()

        async def _do_search():
            search_response = await client.get(WIKIPEDIA_SEARCH_URL, params=search_params)
            search_data = search_response.json()

            search_results = search_data.get("query", {}).get("search", [])
            if not search_results:
                return f"No Wikipedia articles found for: {query}"

            title = search_results[0]["title"]
            summary_url = f"{WIKIPEDIA_API_URL}/page/summary/{title.replace(' ', '_')}"
            summary_response = await client.get(summary_url)
            summary_data = summary_response.json()

            extract = summary_data.get("extract", "No summary available.")
            page_url = summary_data.get("content_urls", {}).get("desktop", {}).get("page", "")

            result = f"**{title}**\n\n{extract[:1500]}"
            if page_url:
                result += f"\n\nSource: {page_url}"

            return result

        return await asyncio.wait_for(_do_search(), timeout=15.0)

    except asyncio.TimeoutError:
        return f"Wikipedia lookup timed out for '{query}'. Try a shorter query or use web_search."
    except Exception as e:
        return f"Wikipedia search error ({type(e).__name__}). Try web_search tool instead."


wikipedia_tool = Tool(
    name="wikipedia",
    description=(
        "Search Wikipedia for encyclopedic information. Use this for background, definitions, "
        "history, and general knowledge. Also use this as a fallback if web_search fails. "
        "Input should be a topic or search query."
    ),
    func=search_wikipedia,
    coroutine=async_search_wikipedia,
)
