from langchain_core.tools import Tool
import httpx
import asyncio
import xml.etree.ElementTree as ET
from typing import List, Dict


ARXIV_API_URL = "http://export.arxiv.org/api/query"


def search_arxiv(query: str, max_results: int = 5) -> str:
    """
    Search arXiv for academic papers.
    Returns titles, authors, summaries, and links.
    """
    try:
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }

        with httpx.Client(timeout=15.0) as client:
            response = client.get(ARXIV_API_URL, params=params)
            response.raise_for_status()

        # Parse XML response
        root = ET.fromstring(response.text)

        # Define namespace
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }

        entries = root.findall("atom:entry", ns)

        if not entries:
            return f"No arXiv papers found for: {query}"

        results = []
        for i, entry in enumerate(entries, 1):
            title = entry.find("atom:title", ns)
            title_text = title.text.strip().replace("\n", " ") if title is not None else "No title"

            summary = entry.find("atom:summary", ns)
            summary_text = summary.text.strip()[:300] + "..." if summary is not None else "No summary"

            # Get authors
            authors = entry.findall("atom:author/atom:name", ns)
            author_names = [a.text for a in authors[:3]]  # Limit to first 3 authors
            if len(authors) > 3:
                author_names.append(f"et al. ({len(authors)} total)")

            # Get link
            links = entry.findall("atom:link", ns)
            pdf_link = ""
            abs_link = ""
            for link in links:
                if link.get("title") == "pdf":
                    pdf_link = link.get("href", "")
                elif link.get("type") == "text/html":
                    abs_link = link.get("href", "")

            # Get publication date
            published = entry.find("atom:published", ns)
            pub_date = published.text[:10] if published is not None else "Unknown"

            results.append(
                f"{i}. **{title_text}**\n"
                f"   Authors: {', '.join(author_names)}\n"
                f"   Published: {pub_date}\n"
                f"   Summary: {summary_text}\n"
                f"   Link: {abs_link or pdf_link}\n"
            )

        return "\n".join(results)

    except Exception as e:
        return f"arXiv search error: {str(e)}"


async def async_search_arxiv(query: str, max_results: int = 5) -> str:
    """Async version of arXiv search."""
    try:
        params = {
            "search_query": f"all:{query}",
            "start": 0,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(ARXIV_API_URL, params=params)
            response.raise_for_status()

        # Parse XML response
        root = ET.fromstring(response.text)
        ns = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }

        entries = root.findall("atom:entry", ns)

        if not entries:
            return f"No arXiv papers found for: {query}"

        results = []
        for i, entry in enumerate(entries, 1):
            title = entry.find("atom:title", ns)
            title_text = title.text.strip().replace("\n", " ") if title is not None else "No title"

            summary = entry.find("atom:summary", ns)
            summary_text = summary.text.strip()[:300] + "..." if summary is not None else "No summary"

            authors = entry.findall("atom:author/atom:name", ns)
            author_names = [a.text for a in authors[:3]]

            links = entry.findall("atom:link", ns)
            link_url = ""
            for link in links:
                if link.get("type") == "text/html":
                    link_url = link.get("href", "")
                    break

            results.append(
                f"{i}. **{title_text}**\n"
                f"   Authors: {', '.join(author_names)}\n"
                f"   Summary: {summary_text}\n"
                f"   Link: {link_url}\n"
            )

        return "\n".join(results)

    except Exception as e:
        return f"arXiv search error: {str(e)}"


arxiv_tool = Tool(
    name="arxiv_search",
    description="Search arXiv for academic papers and research. Use this for scientific research, technical papers, and academic sources. Input should be a search query about a scientific or technical topic.",
    func=search_arxiv,
    coroutine=async_search_arxiv,
)
