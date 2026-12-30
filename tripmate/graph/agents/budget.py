"""Budget specialist agent."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tripmate.graph.state import TravelState
from tripmate.llm import get_llm


def budget_agent(state: TravelState) -> dict:
    """Analyze trip feasibility and cost categories against user constraints."""
    prompt = f"""Query: {state['user_query']}
Constraints: {state.get('trip_constraints', {})}
Flights: {str(state.get('flight_results', ''))[:1000]}
Hotels: {str(state.get('hotel_results', ''))[:1000]}
Weather: {str(state.get('weather_results', ''))[:600]}

Provide brief bullets for:
1. Estimated cost breakdown (label non-live prices as approximate)
2. Main cost drivers
3. 2-3 money-saving tips
4. Feasibility verdict"""

    response = get_llm().invoke(
        [
            SystemMessage(content="Practical travel budget analyst. Use crisp bullets."),
            HumanMessage(content=prompt),
        ]
    )

    return {
        "budget_results": response.content,
        "messages": [AIMessage(content="Budget assessment generated.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }
