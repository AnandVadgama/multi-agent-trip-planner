"""Structural and unit tests for Yatra Saathi modules."""

import unittest

from tripmate.api.schemas import ApprovalRequest, TravelRequest
from tripmate.config import BASE_DIR, STATIC_DIR, TEMPLATES_DIR, WEATHER_SERVER_PATH
from tripmate.graph.routing import route_after_agent, route_from_supervisor
from tripmate.graph.workflow import build_graph, serialize_result
from tripmate.llm import json_from_llm


class TestProjectStructure(unittest.TestCase):
    def test_paths_exist(self):
        self.assertTrue(BASE_DIR.is_dir())
        self.assertTrue(STATIC_DIR.is_dir())
        self.assertTrue(TEMPLATES_DIR.is_dir())
        self.assertTrue(WEATHER_SERVER_PATH.is_file())

    def test_schemas(self):
        req = TravelRequest(message="Plan a 3-day trip to Tokyo")
        self.assertEqual(req.message, "Plan a 3-day trip to Tokyo")
        self.assertIsNone(req.thread_id)

        approval = ApprovalRequest(thread_id="t1", approved=True)
        self.assertTrue(approval.approved)
        self.assertEqual(approval.feedback, "")

    def test_json_from_llm(self):
        parsed = json_from_llm('prefix {"allowed": true, "reason": "ok"} suffix')
        self.assertEqual(parsed, {"allowed": True, "reason": "ok"})

        with self.assertRaises(ValueError):
            json_from_llm("no json here")

    def test_routing(self):
        self.assertEqual(
            route_from_supervisor({"guardrail_allowed": False}),
            "guardrail_blocked",
        )
        self.assertEqual(
            route_from_supervisor(
                {
                    "guardrail_allowed": True,
                    "selected_agents": ["weather_agent", "itinerary_agent"],
                }
            ),
            "weather_agent",
        )
        next_from_flight = route_after_agent("flight_agent")
        self.assertEqual(
            next_from_flight(
                {"selected_agents": ["flight_agent", "budget_agent", "itinerary_agent"]}
            ),
            "budget_agent",
        )
        self.assertEqual(
            next_from_flight({"selected_agents": ["flight_agent"]}),
            "itinerary_agent",
        )

    def test_build_graph_nodes(self):
        graph = build_graph()
        expected_nodes = {
            "supervisor",
            "guardrail_blocked",
            "flight_agent",
            "hotel_agent",
            "weather_agent",
            "budget_agent",
            "itinerary_agent",
            "human_approval",
            "final_agent",
        }
        self.assertTrue(expected_nodes.issubset(set(graph.nodes.keys())))

    def test_serialize_result(self):
        serialized = serialize_result(
            {"final_response": "Final plan", "llm_calls": 3},
            thread_id="user_123",
        )
        self.assertEqual(serialized["thread_id"], "user_123")
        self.assertEqual(serialized["answer"], "Final plan")
        self.assertFalse(serialized["requires_approval"])
        self.assertEqual(serialized["llm_calls"], 3)


if __name__ == "__main__":
    unittest.main()
