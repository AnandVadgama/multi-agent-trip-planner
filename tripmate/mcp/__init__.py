"""MCP client integrations and custom MCP servers."""

from tripmate.mcp.client import (
    aviation_mcp_call,
    extract_destination,
    forecast_mcp_search,
    get_all_tools,
    tavily_mcp_search,
    weather_mcp_search,
)

__all__ = [
    "aviation_mcp_call",
    "extract_destination",
    "forecast_mcp_search",
    "get_all_tools",
    "tavily_mcp_search",
    "weather_mcp_search",
]
