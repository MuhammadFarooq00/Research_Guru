from typing import Dict, List, Any, Optional
import json
import asyncio

from app.mcp.tools_registry import ToolsRegistry, get_tools_registry
from app.tools import (
    web_search_tool,
    wikipedia_tool,
    calculator_tool,
    arxiv_tool,
    code_executor_tool,
)


class MCPServer:
    """
    Model Context Protocol (MCP) server implementation.
    Provides a standard interface for tool discovery and execution.
    """

    def __init__(self, registry: Optional[ToolsRegistry] = None):
        self.registry = registry or get_tools_registry()
        self._initialize_default_tools()

    def _initialize_default_tools(self):
        """Register default tools in the registry."""
        # Web Search
        self.registry.register(
            name="web_search",
            description="Search the web for information using DuckDuckGo. Returns titles, URLs, and snippets.",
            handler=lambda input: web_search_tool.func(input),
            input_schema={
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "The search query",
                    }
                },
                "required": ["input"],
            },
            category="search",
        )

        # Wikipedia
        self.registry.register(
            name="wikipedia",
            description="Search Wikipedia for encyclopedic information.",
            handler=lambda input: wikipedia_tool.func(input),
            input_schema={
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "The topic to search for",
                    }
                },
                "required": ["input"],
            },
            category="search",
        )

        # arXiv
        self.registry.register(
            name="arxiv_search",
            description="Search arXiv for academic papers and research.",
            handler=lambda input: arxiv_tool.func(input),
            input_schema={
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "The research topic to search for",
                    }
                },
                "required": ["input"],
            },
            category="search",
        )

        # Calculator
        self.registry.register(
            name="calculator",
            description="Perform mathematical calculations. Supports arithmetic, trigonometry, logarithms.",
            handler=lambda input: calculator_tool.func(input),
            input_schema={
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "Mathematical expression to evaluate",
                    }
                },
                "required": ["input"],
            },
            category="compute",
        )

        # Python Executor
        self.registry.register(
            name="python_executor",
            description="Execute Python code in a safe sandbox. No file I/O or network access.",
            handler=lambda input: code_executor_tool.func(input),
            input_schema={
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "Python code to execute",
                    }
                },
                "required": ["input"],
            },
            category="compute",
        )

    # MCP Protocol Methods

    async def initialize(self) -> Dict[str, Any]:
        """
        Handle MCP initialize request.
        Returns server capabilities.
        """
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "tools": {
                    "listChanged": True,
                },
            },
            "serverInfo": {
                "name": "AgentFamily MCP Server",
                "version": "1.0.0",
            },
        }

    async def list_tools(self) -> Dict[str, Any]:
        """
        Handle MCP tools/list request.
        Returns available tools with their schemas.
        """
        tools = self.registry.get_tool_schemas()
        return {"tools": tools}

    async def call_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle MCP tools/call request.
        Executes the specified tool and returns results.
        """
        try:
            result = await self.registry.execute(name, arguments)

            return {
                "content": [
                    {
                        "type": "text",
                        "text": str(result),
                    }
                ],
                "isError": False,
            }

        except ValueError as e:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Tool error: {str(e)}",
                    }
                ],
                "isError": True,
            }

        except Exception as e:
            return {
                "content": [
                    {
                        "type": "text",
                        "text": f"Unexpected error: {str(e)}",
                    }
                ],
                "isError": True,
            }

    async def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle an incoming MCP request.
        Routes to appropriate handler based on method.
        """
        method = request.get("method", "")
        params = request.get("params", {})
        request_id = request.get("id")

        handlers = {
            "initialize": self.initialize,
            "tools/list": self.list_tools,
            "tools/call": lambda: self.call_tool(
                params.get("name", ""),
                params.get("arguments", {}),
            ),
        }

        handler = handlers.get(method)
        if not handler:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Method not found: {method}",
                },
            }

        try:
            result = await handler()
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": result,
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32603,
                    "message": str(e),
                },
            }

    def get_langchain_tools(self) -> List:
        """Get tools as LangChain-compatible tools."""
        return self.registry.to_langchain_tools()


# Global MCP server instance
mcp_server = MCPServer()


def get_mcp_server() -> MCPServer:
    return mcp_server
