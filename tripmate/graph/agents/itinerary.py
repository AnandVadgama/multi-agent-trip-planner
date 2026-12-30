"""Itinerary specialist agent."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tripmate.graph.state import TravelState
from tripmate.llm import get_llm


def itinerary_agent(state: TravelState) -> dict:
    """Synthesize specialist outputs into a draft itinerary for human review."""
    prompt = f"""Query: {state['user_query']}
Constraints: {state.get('trip_constraints', {})}
Flights: {str(state.get('flight_results', ''))[:1000]}
Hotels: {str(state.get('hotel_results', ''))[:1200]}
Weather: {str(state.get('weather_results', ''))[:600]}
Budget: {str(state.get('budget_results', ''))[:1000]}

Draft a practical, budget-aware day-by-day itinerary (morning/afternoon/evening bullets per day) ready for human review."""

    response = get_llm().invoke(
        [
            SystemMessage(content="Travel itinerary planner. Write a clean, scannable draft."),
            HumanMessage(content=prompt),
        ]
    )

    approval_request = (
        "Please review the generated draft itinerary. Approve it to create the "
        "final polished plan, or provide feedback for revision."
    )

    return {
        "itinerary": response.content,
        "approval_request": approval_request,
        "messages": [AIMessage(content="Draft itinerary created for human review.")],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }
