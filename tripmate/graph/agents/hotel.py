"""Hotel specialist agent."""

import asyncio

from langchain_core.messages import AIMessage

from tripmate.graph.state import TravelState
from tripmate.mcp.client import tavily_mcp_search


def hotel_agent(state: TravelState) -> dict:
    """Search for hotel recommendations via Tavily MCP."""
    query = f"Best hotels for {state['user_query']}"

    try:
        hotel_results = asyncio.run(tavily_mcp_search(query))
    except Exception as exc:
        print(
            f"HOTEL AGENT MCP ERROR: {type(exc).__name__}: {exc}",
            flush=True,
        )
        hotel_results = (
            "Live hotel search is temporarily unavailable. "
            "Provide general accommodation and neighborhood "
            "guidance based on the destination and clearly "
            "label it as non-live advice."
        )

    return {
        "hotel_results": hotel_results,
        "messages": [AIMessage(content="Hotel information processed.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }
