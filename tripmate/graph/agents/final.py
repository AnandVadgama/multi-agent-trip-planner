"""Final response synthesis agent."""

from langchain_core.messages import HumanMessage, SystemMessage

from tripmate.graph.state import TravelState
from tripmate.llm import get_llm


def final_agent(state: TravelState) -> dict:
    """Produce the final polished travel plan incorporating human review."""
    if state.get("approved", False):
        review_instruction = "Approved. Polish without changing key decisions."
    else:
        feedback = state.get("human_feedback", "") or "Improve clarity and practicality."
        review_instruction = f"Revise using this feedback: {feedback}"

    final_prompt = f"""Review: {review_instruction}
Query: {state['user_query']}
Constraints: {state.get('trip_constraints', {})}
Flights: {str(state.get('flight_results', ''))[:1000]}
Hotels: {str(state.get('hotel_results', ''))[:1200]}
Weather: {str(state.get('weather_results', ''))[:600]}
Budget: {str(state.get('budget_results', ''))[:1000]}
Draft: {str(state.get('itinerary', ''))[:2500]}

Format with these sections:
1. Trip Summary
2. Flight Information
3. Hotel Suggestions
4. Weather Information
5. Day-by-Day Itinerary
6. Estimated Budget
7. Final Recommendations

Note when live flight prices are unavailable, include weather advice, and apply any revision feedback."""

    response = get_llm().invoke(
        [
            SystemMessage(content="AI travel assistant. Deliver a crisp, practical final plan."),
            HumanMessage(content=final_prompt),
        ]
    )

    return {
        "final_response": response.content,
        "messages": [response],
        "llm_calls": state.get("llm_calls", 0) + 1,
    }
