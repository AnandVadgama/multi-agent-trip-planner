"""Flight specialist agent."""

import asyncio

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tripmate.graph.state import TravelState
from tripmate.llm import get_llm
from tripmate.mcp.client import aviation_mcp_call

FLIGHT_AGENT_PROMPT = """Query: {query}
Airports: {airport_data}
Airlines: {airline_data}

Give brief bullet points for:
1. Departure & arrival airports
2. Key airlines
3. Typical duration
4. Estimated fare range & peak-season note
5. One booking tip"""


def flight_agent(state: TravelState) -> dict:
    """Gather airport/airline context via MCP and generate flight guidance."""
    print("\nINSIDE FLIGHT AGENT\n")
    query = state["user_query"]

    try:
        airports = asyncio.run(aviation_mcp_call("list_airports"))
        airlines = asyncio.run(aviation_mcp_call("list_airlines"))

        print("\nAIRPORTS:", airports)
        print("\nAIRLINES:", airlines)

        prompt = FLIGHT_AGENT_PROMPT.format(
            query=query,
            airport_data=str(airports)[:1200],
            airline_data=str(airlines)[:1200],
        )

        response = get_llm().invoke(
            [
                SystemMessage(content="Flight travel specialist. Reply with crisp bullets."),
                HumanMessage(content=prompt),
            ]
        )
        flight_data = response.content
    except Exception as exc:
        flight_data = f"Flight information unavailable: {exc}"

    return {
        "flight_results": flight_data,
        "messages": [AIMessage(content="Flight recommendations generated")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }
