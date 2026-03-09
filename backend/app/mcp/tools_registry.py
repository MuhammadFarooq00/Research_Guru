from typing import Dict, List, Callable, Any, Optional
from dataclasses import dataclass, field
from langchain_core.tools import Tool
import json


@dataclass
class MCPToolDefinition:
    """Definition for an MCP tool."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    handler: Callable
    category: str = "general"
    enabled: bool = True


class ToolsRegistry:
    """
    Registry for managing MCP tools.
    Allows dynamic registration and discovery of tools.
    """

    def __init__(self):
        self._tools: Dict[str, MCPToolDefinition] = {}
        self._categories: Dict[str, List[str]] = {}

    def register(
        self,
        name: str,
        description: str,
        handler: Callable,
        input_schema: Optional[Dict[str, Any]] = None,
        category: str = "general",
    ) -> None:
        """Register a new tool."""
        if input_schema is None:
            input_schema = {
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": "The input for the tool",
                    }
                },
                "required": ["input"],
            }

        tool_def = MCPToolDefinition(
            name=name,
            description=description,
            input_schema=input_schema,
            handler=handler,
            category=category,
        )

        self._tools[name] = tool_def

        if category not in self._categories:
            self._categories[category] = []
        if name not in self._categories[category]:
            self._categories[category].append(name)

    def unregister(self, name: str) -> bool:
        """Unregister a tool."""
        if name in self._tools:
            tool = self._tools[name]
            if tool.category in self._categories:
                self._categories[tool.category].remove(name)
            del self._tools[name]
            return True
        return False

    def get_tool(self, name: str) -> Optional[MCPToolDefinition]:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self, category: Optional[str] = None) -> List[MCPToolDefinition]:
        """List all tools, optionally filtered by category."""
        if category:
            tool_names = self._categories.get(category, [])
            return [self._tools[name] for name in tool_names if name in self._tools]
        return list(self._tools.values())

    def list_categories(self) -> List[str]:
        """List all categories."""
        return list(self._categories.keys())

    def enable_tool(self, name: str) -> bool:
        """Enable a tool."""
        if name in self._tools:
            self._tools[name].enabled = True
            return True
        return False

    def disable_tool(self, name: str) -> bool:
        """Disable a tool."""
        if name in self._tools:
            self._tools[name].enabled = False
            return True
        return False

    async def execute(self, name: str, arguments: Dict[str, Any]) -> Any:
        """Execute a tool by name."""
        tool = self._tools.get(name)
        if not tool:
            raise ValueError(f"Tool not found: {name}")
        if not tool.enabled:
            raise ValueError(f"Tool is disabled: {name}")

        # Handle both sync and async handlers
        import asyncio

        result = tool.handler(**arguments)
        if asyncio.iscoroutine(result):
            result = await result

        return result

    def to_langchain_tools(self) -> List[Tool]:
        """Convert registered tools to LangChain tools."""
        langchain_tools = []

        for tool_def in self._tools.values():
            if not tool_def.enabled:
                continue

            # Create a wrapper function
            def create_wrapper(handler):
                def wrapper(input_str: str) -> str:
                    try:
                        result = handler(input=input_str)
                        return str(result)
                    except Exception as e:
                        return f"Error: {str(e)}"

                return wrapper

            lc_tool = Tool(
                name=tool_def.name,
                description=tool_def.description,
                func=create_wrapper(tool_def.handler),
            )
            langchain_tools.append(lc_tool)

        return langchain_tools

    def get_tool_schemas(self) -> List[Dict[str, Any]]:
        """Get MCP-compatible tool schemas."""
        schemas = []

        for tool_def in self._tools.values():
            if not tool_def.enabled:
                continue

            schemas.append({
                "name": tool_def.name,
                "description": tool_def.description,
                "inputSchema": tool_def.input_schema,
            })

        return schemas


# Global registry instance
tools_registry = ToolsRegistry()


def get_tools_registry() -> ToolsRegistry:
    return tools_registry
