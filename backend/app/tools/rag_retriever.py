from langchain_core.tools import Tool
from typing import Optional, Callable


def create_rag_tool(
    retriever_func: Callable[[str], str],
    collection_name: str = "documents",
) -> Tool:
    """
    Create a RAG retrieval tool that uses the provided retriever function.

    Args:
        retriever_func: A function that takes a query and returns relevant document chunks
        collection_name: Name of the document collection for the description
    """

    def search_documents(query: str) -> str:
        """Search uploaded documents for relevant information."""
        try:
            result = retriever_func(query)
            if not result:
                return "No relevant information found in the uploaded documents."
            return result
        except Exception as e:
            return f"Document search error: {str(e)}"

    return Tool(
        name="search_documents",
        description="""IMPORTANT: Search through uploaded documents for relevant information.
USE THIS TOOL FIRST before web_search or wikipedia when documents have been uploaded.
The user has uploaded documents that contain information directly relevant to this debate topic.
Input should be a search query - try broad terms first (e.g., "main topics", "key points", "summary"), then specific terms.
This tool searches the actual content of uploaded PDFs and documents.""",
        func=search_documents,
    )


# Placeholder tool when no documents are uploaded
def no_documents_available(query: str) -> str:
    return "No documents have been uploaded for this debate. Use web_search or wikipedia instead."


placeholder_rag_tool = Tool(
    name="search_documents",
    description="Search uploaded documents. Currently no documents are available.",
    func=no_documents_available,
)
