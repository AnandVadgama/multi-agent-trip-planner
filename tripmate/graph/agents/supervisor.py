"""Supervisor and input guardrail agents."""

from langchain_core.messages import AIMessage

from tripmate.graph.state import (
    AGENT_ORDER,
    KNOWN_AGENTS,
    TravelState,
    empty_constraints,
)
from tripmate.llm import json_from_llm, llm_text


def supervisor_agent(state: TravelState) -> dict:
    """Validate the request via input guardrail and select specialist agents."""
    query = state["user_query"]
    llm_calls = state.get("llm_calls", 0)

    prompt = f"""Classify this request and route it.
Allow travel planning/info (destinations, flights, hotels, weather, budgets, visas, transport, sightseeing, food, packing, itineraries). Block unrelated or harmful requests.

Agents:
- flight_agent: flights, airports, airlines, airfare
- hotel_agent: hotels, stays, neighborhoods
- weather_agent: weather, climate, forecast, packing
- budget_agent: costs, affordability, budget
- itinerary_agent: integrated plan (always include when allowed)

Return strict JSON only:
{{"allowed":true,"reason":"","selected_agents":["flight_agent","hotel_agent","weather_agent","budget_agent","itinerary_agent"],"trip_constraints":{{"destination":"","origin":"","duration":"","budget":"","travel_style":"","special_preferences":[]}},"reasoning":""}}

Request: {query}"""

    try:
        raw = llm_text(
            "Travel supervisor and input guardrail. Output strict JSON only.",
            prompt,
        )
        parsed = json_from_llm(raw)
        llm_calls += 1

        allowed = bool(parsed.get("allowed", True))
        guardrail_reason = str(parsed.get("reason", "")).strip()

        if not allowed:
            reason = guardrail_reason or (
                "Yatra Saathi can only help with travel-planning requests. "
                "Please ask about a destination, flight, hotel, weather, budget, "
                "or itinerary."
            )
            return {
                "guardrail_allowed": False,
                "guardrail_reason": reason,
                "selected_agents": [],
                "trip_constraints": empty_constraints(),
                "supervisor_reasoning": reason,
                "final_response": reason,
                "messages": [AIMessage(content=f"Guardrail blocked request: {reason}")],
                "llm_calls": llm_calls,
            }

        requested_agents = parsed.get("selected_agents", [])
        selected_agents = [
            name
            for name in AGENT_ORDER
            if name in requested_agents and name in KNOWN_AGENTS
        ]

        if "itinerary_agent" not in selected_agents:
            selected_agents.append("itinerary_agent")

        constraints = empty_constraints()
        parsed_constraints = parsed.get("trip_constraints", {})
        if isinstance(parsed_constraints, dict):
            constraints.update(parsed_constraints)

        reasoning = str(parsed.get("reasoning", "")).strip()
    except Exception as exc:
        print(f"Supervisor fallback used: {exc}")
        guardrail_reason = "Guardrail validation fallback allowed the request."
        selected_agents = AGENT_ORDER.copy()
        constraints = empty_constraints()
        reasoning = (
            "Supervisor parsing failed, so the original full travel workflow "
            "was selected as a safe fallback."
        )

    return {
        "guardrail_allowed": True,
        "guardrail_reason": guardrail_reason,
        "selected_agents": selected_agents,
        "trip_constraints": constraints,
        "supervisor_reasoning": reasoning,
        "messages": [AIMessage(content="Supervisor created the agent plan.")],
        "llm_calls": llm_calls,
    }


def guardrail_blocked_agent(state: TravelState) -> dict:
    """Return a clean blocked response when the input guardrail rejects a query."""
    reason = (
        state.get("final_response")
        or state.get("guardrail_reason")
        or "This request was blocked by the travel input guardrail."
    )
    return {
        "final_response": reason,
        "messages": [AIMessage(content=reason)],
    }
