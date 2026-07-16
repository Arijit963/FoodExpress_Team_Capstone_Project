"""
test_delivery_manager.py
=========================
Unit tests for Module 4 (Delivery Assignment & Route Optimization).

Required by Day 3 of the project timeline: "each member unit-tests
their own module standalone."

Run with:  python -m unittest test_delivery_manager.py -v
"""

import os
import shutil
import tempfile
import unittest

from delivery_manager import (
    assign_nearest_agent,
    build_zone_index,
    agents_in_zone,
    AgentRatingBST,
    build_rating_bst,
    DeliveryManager,
)


# A small hand-built graph and agent set, independent of the sample
# JSON files, so these tests don't depend on / mutate real data files.
SAMPLE_GRAPH = {
    "Z1": ["Z2", "Z5"],
    "Z2": ["Z1", "Z3", "Z4"],
    "Z3": ["Z2", "Z4", "Z7"],
    "Z4": ["Z2", "Z3", "Z6"],
    "Z5": ["Z1", "Z6"],
    "Z6": ["Z4", "Z5"],
    "Z7": ["Z3"],
}

SAMPLE_AGENTS = {
    "A11": {"name": "Priya Singh", "zone_id": "Z1", "rating": 4.5, "is_available": True},
    "A19": {"name": "Rohit Kumar", "zone_id": "Z3", "rating": 4.8, "is_available": True},
    "A22": {"name": "Karan Mehta", "zone_id": "Z2", "rating": 4.2, "is_available": False},
    "A05": {"name": "Sneha Roy", "zone_id": "Z5", "rating": 4.0, "is_available": False},
    "A30": {"name": "Aman Gupta", "zone_id": "Z6", "rating": 4.6, "is_available": True},
    "A14": {"name": "Divya Nair", "zone_id": "Z4", "rating": 3.9, "is_available": True},
    "A08": {"name": "Vikram Rao", "zone_id": "Z7", "rating": 4.9, "is_available": False},
}


class TestZoneIndex(unittest.TestCase):
    def test_groups_agents_by_zone(self):
        idx = build_zone_index(SAMPLE_AGENTS)
        self.assertEqual(sorted(idx["Z3"]), ["A19"])
        self.assertEqual(sorted(idx["Z1"]), ["A11"])

    def test_missing_zone_returns_empty_list(self):
        idx = build_zone_index(SAMPLE_AGENTS)
        self.assertEqual(agents_in_zone(idx, "Z999"), [])


class TestBFSAssignment(unittest.TestCase):
    def setUp(self):
        self.zone_index = build_zone_index(SAMPLE_AGENTS)

    def test_same_zone_match_zero_hops(self):
        # A19 is available and already sitting in Z3 -> 0 hops.
        agent_id, agent, hops = assign_nearest_agent(
            SAMPLE_GRAPH, SAMPLE_AGENTS, self.zone_index, "Z3"
        )
        self.assertEqual(agent_id, "A19")
        self.assertEqual(hops, 0)

    def test_multi_hop_when_local_agent_unavailable(self):
        # Z5's own agent (A05) is unavailable. Neighbors are Z1, Z6 -
        # both have available agents one hop away.
        agent_id, agent, hops = assign_nearest_agent(
            SAMPLE_GRAPH, SAMPLE_AGENTS, self.zone_index, "Z5"
        )
        self.assertIn(agent_id, ("A11", "A30"))  # either is a valid 1-hop match
        self.assertEqual(hops, 1)

    def test_no_available_agent_returns_none(self):
        all_busy = {k: {**v, "is_available": False} for k, v in SAMPLE_AGENTS.items()}
        idx = build_zone_index(all_busy)
        agent_id, agent, hops = assign_nearest_agent(SAMPLE_GRAPH, all_busy, idx, "Z3")
        self.assertIsNone(agent_id)
        self.assertEqual(hops, -1)

    def test_bfs_never_returns_farther_agent_than_nearest(self):
        # Z7's own agent (A08) is unavailable. Its only neighbor is Z3,
        # which has A19 available -> must return A19 at hop 1, not
        # anything farther away.
        agent_id, agent, hops = assign_nearest_agent(
            SAMPLE_GRAPH, SAMPLE_AGENTS, self.zone_index, "Z7"
        )
        self.assertEqual(agent_id, "A19")
        self.assertEqual(hops, 1)


class TestAgentRatingBST(unittest.TestCase):
    def test_top_available_agents_sorted_descending(self):
        bst = build_rating_bst(SAMPLE_AGENTS)
        top = bst.top_available_agents(SAMPLE_AGENTS, n=3)
        ratings = [info["rating"] for _, info in top]
        self.assertEqual(ratings, sorted(ratings, reverse=True))
        # A08 (4.9) is unavailable, so the highest AVAILABLE rating is A19 (4.8).
        self.assertEqual(top[0][0], "A19")

    def test_duplicate_ratings_are_bucketed_not_lost(self):
        bst = AgentRatingBST()
        bst.insert(4.5, "X1")
        bst.insert(4.5, "X2")
        agents = {
            "X1": {"rating": 4.5, "is_available": True},
            "X2": {"rating": 4.5, "is_available": True},
        }
        results = bst.top_available_agents(agents, n=5)
        self.assertEqual(len(results), 2)

    def test_unavailable_agents_are_skipped(self):
        bst = build_rating_bst(SAMPLE_AGENTS)
        top = bst.top_available_agents(SAMPLE_AGENTS, n=10)
        returned_ids = [agent_id for agent_id, _ in top]
        self.assertNotIn("A08", returned_ids)  # unavailable, rating 4.9
        self.assertNotIn("A22", returned_ids)  # unavailable, rating 4.2


class TestDeliveryManagerIntegration(unittest.TestCase):
    """Exercises DeliveryManager end-to-end against temp copies of the JSON files."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        here = os.path.dirname(os.path.abspath(__file__))
        self.agents_path = os.path.join(self.tmpdir, "agents.json")
        self.graph_path = os.path.join(self.tmpdir, "zones_graph.json")
        shutil.copy(os.path.join(here, "agents.json"), self.agents_path)
        shutil.copy(os.path.join(here, "zones_graph.json"), self.graph_path)

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def test_assign_marks_agent_unavailable_and_persists(self):
        dm = DeliveryManager(self.agents_path, self.graph_path)
        agent_id = dm.assign_delivery_for_order("OD2031", "Z3")
        self.assertEqual(agent_id, "A19")
        self.assertFalse(dm.agents["A19"]["is_available"])

        # Reload from disk to confirm the change was actually persisted.
        dm2 = DeliveryManager(self.agents_path, self.graph_path)
        self.assertFalse(dm2.agents["A19"]["is_available"])

    def test_mark_delivered_frees_agent_and_persists(self):
        dm = DeliveryManager(self.agents_path, self.graph_path)
        dm.assign_delivery_for_order("OD2031", "Z3")
        self.assertFalse(dm.agents["A19"]["is_available"])

        dm.mark_delivered("A19")
        self.assertTrue(dm.agents["A19"]["is_available"])

        dm2 = DeliveryManager(self.agents_path, self.graph_path)
        self.assertTrue(dm2.agents["A19"]["is_available"])

    def test_expected_sample_output_scenario(self):
        # Reproduces the exact scenario from Section 4.4's Expected Output.
        dm = DeliveryManager(self.agents_path, self.graph_path)
        agent_id = dm.assign_delivery_for_order("OD2031", "Z3")
        self.assertEqual(agent_id, "A19")
        self.assertEqual(dm.agents["A19"]["name"], "Rohit Kumar")
        self.assertEqual(dm.agents["A19"]["zone_id"], "Z3")
        self.assertEqual(dm.agents["A19"]["rating"], 4.8)


if __name__ == "__main__":
    unittest.main()
