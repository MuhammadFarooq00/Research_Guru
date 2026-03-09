from .web_search import web_search_tool, news_search_tool
from .wikipedia import wikipedia_tool
from .calculator import calculator_tool, percentage_tool, percentage_change_tool
from .arxiv import arxiv_tool
from .code_executor import code_executor_tool, data_analysis_tool
from .rag_retriever import create_rag_tool, placeholder_rag_tool

__all__ = [
    "web_search_tool",
    "news_search_tool",
    "wikipedia_tool",
    "calculator_tool",
    "percentage_tool",
    "percentage_change_tool",
    "arxiv_tool",
    "code_executor_tool",
    "data_analysis_tool",
    "create_rag_tool",
    "placeholder_rag_tool",
]

# Default tools for agents
DEFAULT_TOOLS = [
    web_search_tool,
    wikipedia_tool,
    calculator_tool,
    arxiv_tool,
]
