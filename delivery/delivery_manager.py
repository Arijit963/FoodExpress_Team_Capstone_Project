"""
delivery_manager.py
====================
FoodExpress - Module 4: Delivery Assignment & Route Optimization
Owner: Member 4 (Logistics Engineer)

RESPONSIBILITIES (from Section 4.4 of the capstone brief)
-----------------------------------------------------------
1. Model the city's delivery zones as a graph (adjacency list) and use
   Breadth-First Search (BFS) to find the nearest AVAILABLE delivery
   agent to a restaurant's zone once an order is confirmed.
2. Maintain a Binary Search Tree (BST) of agents keyed by `rating` so
   admins can pull "top-rated available agents" quickly.
3. mark_delivered() flips an agent's availability back to True.
4. Persist state to agents.json / zones_graph.json - the shared JSON
   data contract from Section 6.1 that the whole team agreed to on
   Day 1. This module NEVER changes that schema unilaterally.

MODULE BOUNDARY (Section 6.2, Integration Sequence, Step 4)
-------------------------------------------------------------
Module 4 is triggered only AFTER Module 3 (Order Engine) confirms an
order. It receives the restaurant's zone_id as a plain argument - it
never reads restaurants.json or orders.json itself. That keeps the four
modules loosely coupled: Module 4 only needs to know "which zone does
this delivery start from", not how Module 2/3 arrived at that answer.

DATA CONTRACT (Section 6.1 - must not be changed without a team stand-up)
-----------------------------------------------------------------------------
    agents.json      -> { "<agent_id>": {"name": str, "zone_id": str,
                                          "rating": float,
                                          "is_available": bool} }
    zones_graph.json -> { "<zone_id>": ["<neighbor_zone_id>", ...] }
"""

import json
from collections import deque


# ---------------------------------------------------------------------------
# 1. FILE I/O
#    (Section 5 table: "File I/O & JSON Persistence -> All Modules")
# ---------------------------------------------------------------------------
def load_json(path):
    """Load a JSON file into a Python dict/list. O(n) in file size."""
    with open(path, "r") as f:
        return json.load(f)


def save_json(path, data):
    """Persist a dict/list back to disk as pretty-printed JSON. O(n)."""
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


# ---------------------------------------------------------------------------
# 2. ZONE INDEX
#    The one optimization the brief's skeleton leaves for us to add.
# ---------------------------------------------------------------------------
def build_zone_index(agents):
    """
    Group agent_ids by the zone they currently sit in.

    WHY THIS EXISTS
    ----------------
    The skeleton in the brief calls `agents_in_zone(agents, zone)` inside
    the BFS loop. If that helper scans the *entire* agents dict every
    single time it's called, the whole assignment degrades to
    O(A * (V + E)) in the worst case - every zone visited during BFS
    re-scans every agent in the system, even ones nowhere near that zone.

    Building this index ONCE, up front, costs O(A) where A = number of
    agents. After that, `agents_in_zone()` is an O(1) dict lookup that
    hands back only the agents actually standing in that zone
    (typically a handful, not the whole fleet). That turns the overall
    assignment algorithm into O(V + E + A) - every zone visited once,
    every agent inspected at most once - instead of O(A * (V + E)).
    This is the single biggest efficiency lever available in this
    module, so it is built as a first-class structure rather than left
    as an inline scan.

    Returns
    -------
    dict[str, list[str]]   zone_id -> [agent_id, agent_id, ...]
    """
    index = {}
    for agent_id, info in agents.items():
        zone = info["zone_id"]
        index.setdefault(zone, []).append(agent_id)
    return index


def agents_in_zone(zone_index, zone):
    """O(1) average lookup of the agent_id list for a given zone."""
    return zone_index.get(zone, [])


# ---------------------------------------------------------------------------
# 3. BFS - NEAREST AVAILABLE AGENT
#    (Section 4.4 Function Skeleton, extended with the zone_index above)
# ---------------------------------------------------------------------------
def assign_nearest_agent(zone_graph, agents, zone_index, start_zone):
    """
    Breadth-First Search outward from `start_zone` (the restaurant's
    zone) until a zone containing an AVAILABLE agent is found.

    WHY BFS AND NOT DFS  (Section 12 viva question, Module 4 row)
    -----------------------------------------------------------------
    BFS explores the graph in layers: it visits every zone that is
    1 hop away before it visits anything 2 hops away, then everything
    2 hops away before anything 3 hops away, and so on. Because every
    road/edge in this graph is UNWEIGHTED (an edge just means "these
    two zones are adjacent", carrying no distance/time value), hop
    count IS distance. So the first available agent BFS finds is
    guaranteed to be the geographically nearest one - this is the
    standard "BFS = shortest path in an unweighted graph" guarantee.

    DFS would instead commit to one path and follow it as deep as
    possible before backtracking. It could plunge 4 zones down one
    branch and grab an agent there, while a closer agent one hop away
    down a different branch never gets checked until later (or not at
    all if we returned early). DFS finds *a* path, not the *shortest*
    one, so it cannot make the "nearest agent" guarantee this feature
    needs. That's exactly why BFS is the correct choice here.

    COMPLEXITY
    ----------
    Time:  O(V + E + A)
           V = zones visited, E = roads traversed, A = total agents
           (each agent is inspected at most once thanks to zone_index,
           so the agent-checking cost is spread across the whole run,
           not repeated per zone).
    Space: O(V) for the `visited` set and the BFS queue.

    Returns
    -------
    (agent_id, agent_info_dict, hops) on success.
    (None, None, -1) if no available agent is reachable at all.
    """
    visited = {start_zone}
    queue = deque([(start_zone, 0)])   # (zone, hop-distance from start)

    while queue:
        zone, hops = queue.popleft()

        # Check every agent physically standing in this zone first -
        # this is what makes BFS return the *nearest* match.
        for agent_id in agents_in_zone(zone_index, zone):
            agent = agents[agent_id]
            if agent["is_available"]:
                return agent_id, agent, hops   # first match = nearest (BFS property)

        # Expand outward to unvisited neighboring zones (next hop layer).
        for neighbor in zone_graph.get(zone, []):
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, hops + 1))

    return None, None, -1


# ---------------------------------------------------------------------------
# 4. BINARY SEARCH TREE - AGENTS INDEXED BY RATING
# ---------------------------------------------------------------------------
class _RatingNode:
    """
    One node in the ratings BST.

    A node stores `agent_ids` as a LIST, not a single value, because
    ratings are floats like 4.5 or 4.8 and many agents legitimately
    share the exact same rating. A textbook BST assumes unique keys;
    bucketing same-rating agents at one node avoids duplicate-key
    edge cases while still keeping true BST ordering on `rating`.
    """
    __slots__ = ("rating", "agent_ids", "left", "right")

    def __init__(self, rating, agent_id):
        self.rating = rating
        self.agent_ids = [agent_id]
        self.left = None
        self.right = None


class AgentRatingBST:
    """
    Binary Search Tree keyed by `rating`, used for the admin-facing
    "top-rated available agents" query (Section 4.4 core feature).

    WHY A BST HERE, AND NOT JUST sorted() ON A LIST
    ------------------------------------------------
    The brief's Module 4 spec explicitly calls for a Binary Search Tree,
    and the rubric (Section 9) requires the algorithm to be implemented
    by hand rather than leaning on a Python built-in - the point is to
    demonstrate the data structure, not just solve the problem in the
    fewest lines.

    Practically: once built, a BST gives O(log n) average insert and
    supports ordered traversal directly, versus re-running
    sorted(agents, key=rating) - an O(n log n) operation - every single
    time an admin asks for the current top agents.

    HONEST CAVEAT (worth saying in the viva)
    ------------------------------------------
    This is a plain, UNBALANCED BST. If agents happen to be inserted in
    already-sorted rating order, it degrades into a linked list and
    every operation becomes O(n) worst case. A production system would
    use a self-balancing tree (AVL / Red-Black) to guarantee O(log n)
    regardless of insertion order. Balancing was outside the Week 3-4
    syllabus this capstone is built on, so it's called out here
    explicitly rather than silently glossed over.
    """

    def __init__(self):
        self.root = None

    def insert(self, rating, agent_id):
        """O(log n) average, O(n) worst case (unbalanced tree)."""
        if self.root is None:
            self.root = _RatingNode(rating, agent_id)
            return
        node = self.root
        while True:
            if rating == node.rating:
                node.agent_ids.append(agent_id)
                return
            elif rating < node.rating:
                if node.left is None:
                    node.left = _RatingNode(rating, agent_id)
                    return
                node = node.left
            else:
                if node.right is None:
                    node.right = _RatingNode(rating, agent_id)
                    return
                node = node.right

    def _inorder_desc(self, node):
        """
        Reverse in-order traversal (right -> self -> left) visits nodes
        from HIGHEST rating to LOWEST - exactly the order an admin
        wants for a "top agents" list. O(n) to walk the whole tree.
        """
        if node is None:
            return
        yield from self._inorder_desc(node.right)
        yield node
        yield from self._inorder_desc(node.left)

    def top_available_agents(self, agents, n=5):
        """
        Walk the tree highest-rating-first, collecting AVAILABLE agents
        until `n` are found (or the tree runs out). O(n) worst case,
        but stops early as soon as `n` results are collected.

        Note: availability is looked up live from `agents` (the single
        source of truth loaded from agents.json) rather than duplicated
        onto the BST node. Duplicating a mutable field like
        is_available onto the tree risks the two copies drifting out of
        sync the moment an agent is assigned or freed elsewhere - the
        BST only ever stores the immutable sort key (rating) plus a
        pointer (agent_id) back to the real record.
        """
        results = []
        for node in self._inorder_desc(self.root):
            for agent_id in node.agent_ids:
                if agents[agent_id]["is_available"]:
                    results.append((agent_id, agents[agent_id]))
                    if len(results) == n:
                        return results
        return results


def build_rating_bst(agents):
    """Build the BST once from the agents dict. O(n log n) average overall."""
    bst = AgentRatingBST()
    for agent_id, info in agents.items():
        bst.insert(info["rating"], agent_id)
    return bst


# ---------------------------------------------------------------------------
# 5. DELIVERY MANAGER
#    The single class main.py and Module 3 actually talk to.
# ---------------------------------------------------------------------------
class DeliveryManager:
    """
    Public-facing entry point for Module 4. main.py (the joint CLI
    orchestrator, Section 3) and Module 3 (Order Engine) import and call
    this class only - everything above it (BFS, BST, zone_index) is an
    internal implementation detail they never need to know about.
    """

    def __init__(self, agents_path="agents.json", graph_path="zones_graph.json"):
        self.agents_path = agents_path
        self.graph_path = graph_path
        self.agents = load_json(agents_path)        # dict[agent_id -> info]
        self.zone_graph = load_json(graph_path)      # dict[zone -> [zone, ...]]
        self.zone_index = build_zone_index(self.agents)
        self.rating_bst = build_rating_bst(self.agents)

    def assign_delivery_for_order(self, order_id, restaurant_zone_id):
        """
        Entry point Module 3 / main.py calls right after an order is
        confirmed (Section 6.2, Step 4). `restaurant_zone_id` is handed
        in by the caller (read from Module 2's restaurant record) -
        this module never opens restaurants.json itself.
        """
        agent_id, agent, hops = assign_nearest_agent(
            self.zone_graph, self.agents, self.zone_index, restaurant_zone_id
        )

        if agent_id is None:
            print(f"No available delivery agent found for Order #{order_id} "
                  f"(Restaurant Zone: {restaurant_zone_id}).")
            return None

        # Agent is now on a delivery - flip availability so BFS can't
        # double-book them on the next order. O(1).
        agent["is_available"] = False
        save_json(self.agents_path, self.agents)

        print(f"Assigning agent for Order #{order_id} "
              f"(Restaurant Zone: {restaurant_zone_id})... "
              f"Nearest available agent found: {agent['name']} "
              f"(Zone {agent['zone_id']}, Rating {agent['rating']})")
        return agent_id

    def mark_delivered(self, agent_id):
        """
        Frees an agent once their delivery is complete so BFS can
        assign them again on the next order. O(1).
        """
        if agent_id not in self.agents:
            print(f"Unknown agent_id: {agent_id}")
            return False
        self.agents[agent_id]["is_available"] = True
        save_json(self.agents_path, self.agents)
        print(f"Agent {self.agents[agent_id]['name']} ({agent_id}) is now available again.")
        return True

    def top_rated_agents(self, n=5):
        """Admin query: top-n currently available agents by rating, via the BST."""
        return self.rating_bst.top_available_agents(self.agents, n)

    def list_all_agents(self):
        return self.agents


# ---------------------------------------------------------------------------
# 6. STANDALONE CLI (for running/demoing this module on its own -
#    Day 3 deliverable: "working standalone module")
# ---------------------------------------------------------------------------
def _run_cli():
    dm = DeliveryManager()
    menu = """
--- Module 4: Delivery Assignment & Route Optimization ---
1. Assign nearest agent to an order
2. View top-rated available agents
3. Mark an order as delivered (free the agent)
4. View all agents
5. Exit
"""
    while True:
        print(menu)
        choice = input("Choose an option: ").strip()
        if choice == "1":
            order_id = input("Order ID: ").strip()
            zone = input("Restaurant zone_id: ").strip()
            dm.assign_delivery_for_order(order_id, zone)
        elif choice == "2":
            n_raw = input("How many top agents? [5]: ").strip()
            n = int(n_raw) if n_raw else 5
            for agent_id, info in dm.top_rated_agents(n):
                print(f"  {agent_id}: {info['name']} - {info['rating']} (Zone {info['zone_id']})")
        elif choice == "3":
            agent_id = input("Agent ID to free: ").strip()
            dm.mark_delivered(agent_id)
        elif choice == "4":
            for agent_id, info in dm.agents.items():
                status = "Available" if info["is_available"] else "Busy"
                print(f"  {agent_id}: {info['name']} | Zone {info['zone_id']} | "
                      f"Rating {info['rating']} | {status}")
        elif choice == "5":
            print("Goodbye.")
            break
        else:
            print("Invalid option.")


if __name__ == "__main__":
    _run_cli()
