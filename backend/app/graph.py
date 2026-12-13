"""Graph analysis module for transaction networks.

Implements adjacency list, BFS k-hop traversal, DFS cycle detection,
weakly connected components, and graph feature extraction for risk ranking.
"""

from __future__ import annotations

import hashlib
import threading
from collections import defaultdict, deque
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

SIMULATED_GRAPH_NOTICE = (
    "Đồ thị mô phỏng (tài khoản sinh từ hash transaction_id và các vòng C_RING_* cấy sẵn để minh họa thuật toán); "
    "chỉ phục vụ trực quan hóa, không ảnh hưởng risk_score hay quyết định giao dịch."
)


def derive_accounts(tx: dict) -> tuple[str, str]:
    """Extract or deterministically derive source and target account IDs."""
    if "nameOrig" in tx and "nameDest" in tx:
        return str(tx["nameOrig"]), str(tx["nameDest"])
    if "source_account" in tx and "target_account" in tx:
        return str(tx["source_account"]), str(tx["target_account"])
    
    tx_id = str(tx.get("transaction_id", ""))
    digest = hashlib.sha256(tx_id.encode("utf-8")).digest()
    
    # Check for synthetic laundering ring indicator (every 10th transfer)
    is_ring = tx.get("type") == "TRANSFER" and int.from_bytes(digest[:2], "big") % 5 == 0
    if is_ring:
        ring_id = int.from_bytes(digest[2:4], "big") % 4
        hop = int.from_bytes(digest[4:6], "big") % 3
        # Predefined 3-hop money laundering rings
        ring_nodes = [
            (f"C_RING_{ring_id}_A", f"C_RING_{ring_id}_B"),
            (f"C_RING_{ring_id}_B", f"C_RING_{ring_id}_C"),
            (f"C_RING_{ring_id}_C", f"C_RING_{ring_id}_A"),
        ]
        return ring_nodes[hop]

    # Deterministic clustered account pool for standard transactions
    orig_idx = int.from_bytes(digest[:4], "big") % 50
    dest_idx = int.from_bytes(digest[4:8], "big") % 50
    if orig_idx == dest_idx:
        dest_idx = (dest_idx + 1) % 50
    
    return f"C{1000000000 + orig_idx}", f"M{2000000000 + dest_idx}"


@dataclass
class GraphNode:
    id: str
    node_type: str = "ACCOUNT"  # ORIGIN, DESTINATION, RING_MEMBER, MERCHANT
    risk_score: float = 0.0
    highest_decision: str = "APPROVE"
    tx_count: int = 0
    total_in: float = 0.0
    total_out: float = 0.0
    in_degree: int = 0
    out_degree: int = 0
    is_in_cycle: bool = False
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphEdge:
    source: str
    target: str
    transaction_id: str
    amount: float
    tx_type: str
    step: int
    decision: str = "APPROVE"
    risk_score: float = 0.0
    is_cycle_edge: bool = False
    attributes: dict[str, Any] = field(default_factory=dict)


class TransactionGraph:
    """Directed graph backed by adjacency list for transaction network analysis."""

    def __init__(self):
        self._lock = threading.RLock()
        # source -> list of GraphEdge
        self.adj_out: dict[str, list[GraphEdge]] = defaultdict(list)
        # target -> list of GraphEdge
        self.adj_in: dict[str, list[GraphEdge]] = defaultdict(list)
        # node_id -> GraphNode
        self.nodes: dict[str, GraphNode] = {}
        # transaction_id -> GraphEdge
        self.edges_by_tx: dict[str, GraphEdge] = {}
        self._cached_cycles: dict[int, list[list[str]]] = {}

    def clear(self):
        with self._lock:
            self.adj_out.clear()
            self.adj_in.clear()
            self.nodes.clear()
            self.edges_by_tx.clear()
            self._cached_cycles.clear()

    def add_transaction(
        self,
        tx_dict: dict,
        score_result: dict | None = None,
        *,
        update_cycles: bool = True,
    ) -> GraphEdge:
        """Add a transaction into the graph as a directed edge between accounts."""
        with self._lock:
            orig, dest = derive_accounts(tx_dict)
            tx_id = str(tx_dict.get("transaction_id", ""))
            if tx_id and tx_id in self.edges_by_tx:
                return self.edges_by_tx[tx_id]

            raw_amt = tx_dict.get("amount", 0.0)
            try:
                amount = float(Decimal(str(raw_amt)))
            except Exception:
                amount = 0.0

            step = int(tx_dict.get("step", 1))
            tx_type = str(tx_dict.get("type", "PAYMENT"))

            decision = "APPROVE"
            risk_score = 0.0
            if score_result:
                decision = str(score_result.get("decision", "APPROVE"))
                risk_score = float(score_result.get("risk_score", 0.0))

            # Ensure node objects exist
            if orig not in self.nodes:
                self.nodes[orig] = GraphNode(id=orig, node_type="ORIGIN")
            if dest not in self.nodes:
                self.nodes[dest] = GraphNode(id=dest, node_type="DESTINATION")

            # Update node stats
            orig_node = self.nodes[orig]
            dest_node = self.nodes[dest]

            orig_node.total_out += amount
            orig_node.tx_count += 1
            orig_node.out_degree += 1

            dest_node.total_in += amount
            dest_node.tx_count += 1
            dest_node.in_degree += 1

            # Track worst decision and max risk
            for node in (orig_node, dest_node):
                if risk_score > node.risk_score:
                    node.risk_score = risk_score
                if decision == "BLOCK_SIMULATED":
                    node.highest_decision = "BLOCK_SIMULATED"
                elif decision == "REVIEW" and node.highest_decision != "BLOCK_SIMULATED":
                    node.highest_decision = "REVIEW"

            edge = GraphEdge(
                source=orig,
                target=dest,
                transaction_id=tx_id,
                amount=amount,
                tx_type=tx_type,
                step=step,
                decision=decision,
                risk_score=risk_score,
            )

            self.adj_out[orig].append(edge)
            self.adj_in[dest].append(edge)
            self.edges_by_tx[tx_id] = edge
            self._cached_cycles.clear()
            if update_cycles:
                self.mark_cycles()
            return edge

    def build_from_records(self, records: list[dict]):
        """Populate graph from a list of transaction records (e.g. from Database.list)."""
        with self._lock:
            self.clear()
            for rec in records:
                payload = rec.get("transaction") or rec.get("payload") or rec
                score_res = rec.get("score_result") or rec
                self.add_transaction(payload, score_res, update_cycles=False)
            self.mark_cycles()

    # -------------------------------------------------------------------------
    # Algorithm 1: BFS k-hop subgraph traversal with pagination and limit
    # -------------------------------------------------------------------------
    def bfs_subgraph(
        self,
        start_account_id: str | None = None,
        start_tx_id: str | None = None,
        max_depth: int = 2,
        limit: int = 60,
    ) -> dict[str, Any]:
        """Extract a k-hop subgraph around a target node or transaction using BFS."""
        with self._lock:
            if not self.nodes:
                return {
                    "nodes": [],
                    "edges": [],
                    "simulated_data": True,
                    "affects_risk_score": False,
                    "data_notice": SIMULATED_GRAPH_NOTICE,
                    "summary": {"total_nodes": 0, "total_edges": 0},
                }

            start_nodes = set()
            if start_tx_id and start_tx_id in self.edges_by_tx:
                e = self.edges_by_tx[start_tx_id]
                start_nodes.add(e.source)
                start_nodes.add(e.target)
            elif start_account_id and start_account_id in self.nodes:
                start_nodes.add(start_account_id)
            else:
                # Fallback: pick the highest risk accounts
                sorted_by_risk = sorted(
                    self.nodes.values(),
                    key=lambda n: (n.highest_decision == "BLOCK_SIMULATED", n.risk_score, n.tx_count),
                    reverse=True,
                )
                start_nodes.update(n.id for n in sorted_by_risk[:2])

            visited_nodes: set[str] = set(start_nodes)
            visited_edges: dict[str, GraphEdge] = {}
            queue: deque[tuple[str, int]] = deque((node, 0) for node in start_nodes)

            while queue and len(visited_nodes) < limit:
                curr, depth = queue.popleft()
                if depth >= max_depth:
                    continue

                # Forward neighbors (out-edges)
                for edge in self.adj_out.get(curr, []):
                    visited_edges[edge.transaction_id] = edge
                    nxt = edge.target
                    if nxt not in visited_nodes:
                        visited_nodes.add(nxt)
                        queue.append((nxt, depth + 1))
                        if len(visited_nodes) >= limit:
                            break

                # Backward neighbors (in-edges)
                for edge in self.adj_in.get(curr, []):
                    visited_edges[edge.transaction_id] = edge
                    prev = edge.source
                    if prev not in visited_nodes:
                        visited_nodes.add(prev)
                        queue.append((prev, depth + 1))
                        if len(visited_nodes) >= limit:
                            break

            # Also capture all interconnecting edges among the visited nodes
            for node_id in visited_nodes:
                for edge in self.adj_out.get(node_id, []):
                    if edge.target in visited_nodes:
                        visited_edges[edge.transaction_id] = edge

            node_list = [self._node_dict(self.nodes[nid]) for nid in visited_nodes if nid in self.nodes]
            edge_list = [self._edge_dict(e) for e in visited_edges.values()]

            return {
                "nodes": node_list,
                "edges": edge_list,
                "simulated_data": True,
                "affects_risk_score": False,
                "data_notice": SIMULATED_GRAPH_NOTICE,
                "summary": {
                    "total_nodes": len(node_list),
                    "total_edges": len(edge_list),
                    "max_depth": max_depth,
                    "center_accounts": list(start_nodes),
                },
            }

    # -------------------------------------------------------------------------
    # Algorithm 2: Bounded Simple-Cycle Detection (Johnson-style canonical root)
    # -------------------------------------------------------------------------
    def detect_cycles(self, max_length: int = 5) -> list[list[str]]:
        """Find simple circular transaction routes up to max_length without missing overlapping cycles."""
        with self._lock:
            if max_length in self._cached_cycles:
                return [list(c) for c in self._cached_cycles[max_length]]

            cycles: list[list[str]] = []
            seen_cycles: set[tuple[str, ...]] = set()
            ordered_nodes = sorted(self.nodes.keys())

            for start in ordered_nodes:
                path: list[str] = [start]
                on_path: set[str] = {start}

                def dfs(curr: str):
                    # Deduplicate target neighbors per node to avoid combinatorial blowup on multi-edges.
                    neighbors = sorted({edge.target for edge in self.adj_out.get(curr, [])})
                    for nxt in neighbors:
                        if nxt < start:
                            continue
                        if nxt == start:
                            if 2 <= len(path) <= max_length:
                                key = tuple(path)
                                if key not in seen_cycles:
                                    seen_cycles.add(key)
                                    cycles.append(list(path))
                        elif nxt not in on_path and len(path) < max_length:
                            on_path.add(nxt)
                            path.append(nxt)
                            dfs(nxt)
                            path.pop()
                            on_path.remove(nxt)

                dfs(start)

            self._cached_cycles[max_length] = cycles
            return [list(c) for c in cycles]

    def mark_cycles(self, max_length: int = 5):
        """Flag nodes and edges that participate in money laundering cycles."""
        with self._lock:
            for node in self.nodes.values():
                node.is_in_cycle = False
            for edge in self.edges_by_tx.values():
                edge.is_cycle_edge = False

            cycles = self.detect_cycles(max_length=max_length)
            for cycle in cycles:
                for nid in cycle:
                    if nid in self.nodes:
                        self.nodes[nid].is_in_cycle = True
                for i in range(len(cycle)):
                    u, v = cycle[i], cycle[(i + 1) % len(cycle)]
                    for edge in self.adj_out.get(u, []):
                        if edge.target == v:
                            edge.is_cycle_edge = True

    # -------------------------------------------------------------------------
    # Algorithm 3: Weakly Connected Components (Fraud Ring Clustering)
    # -------------------------------------------------------------------------
    def connected_components(self) -> list[list[str]]:
        """Find independent connected clusters of accounts."""
        with self._lock:
            visited: set[str] = set()
            components: list[list[str]] = []

            for node_id in self.nodes:
                if node_id in visited:
                    continue
                component: list[str] = []
                queue = deque([node_id])
                visited.add(node_id)

                while queue:
                    curr = queue.popleft()
                    component.append(curr)

                    # Both forward and backward edges for weakly connected component
                    for e in self.adj_out.get(curr, []):
                        if e.target not in visited:
                            visited.add(e.target)
                            queue.append(e.target)
                    for e in self.adj_in.get(curr, []):
                        if e.source not in visited:
                            visited.add(e.source)
                            queue.append(e.source)

                components.append(component)

            components.sort(key=len, reverse=True)
            return components

    # -------------------------------------------------------------------------
    # AI Graph Feature Extraction & Risk Modifier
    # -------------------------------------------------------------------------
    def extract_node_features(self, account_id: str) -> dict[str, Any]:
        """Extract graph topology features for advisory inspection (does not alter scoring)."""
        with self._lock:
            node = self.nodes.get(account_id)
            if not node:
                return {
                    "in_degree": 0,
                    "out_degree": 0,
                    "tx_count": 0,
                    "flow_ratio": 1.0,
                    "is_in_cycle": False,
                    "neighbor_fraud_count": 0,
                    "graph_risk_boost": 0.0,
                    "advisory_only": True,
                    "affects_risk_score": False,
                    "simulated_data": True,
                    "data_notice": SIMULATED_GRAPH_NOTICE,
                }

            # Count how many immediate neighbors are flagged
            neighbor_fraud_count = 0
            for edge in self.adj_out.get(account_id, []):
                if self.nodes.get(edge.target, GraphNode(id="")).highest_decision in ("REVIEW", "BLOCK_SIMULATED"):
                    neighbor_fraud_count += 1
            for edge in self.adj_in.get(account_id, []):
                if self.nodes.get(edge.source, GraphNode(id="")).highest_decision in ("REVIEW", "BLOCK_SIMULATED"):
                    neighbor_fraud_count += 1

            flow_ratio = node.total_in / (node.total_out + 1e-5) if node.total_out > 0 else 1.0

            # Graph risk boost (0.0 to 35.0 points) - advisory only, not added to transaction risk_score
            risk_boost = 0.0
            reason_codes = []
            if node.is_in_cycle:
                risk_boost += 25.0
                reason_codes.append({"code": "GRAPH_CYCLE_DETECTED", "description": "Tài khoản nằm trong chu trình luân chuyển tiền khép kín (mô phỏng)"})
            if node.out_degree >= 5:
                risk_boost += 10.0
                reason_codes.append({"code": "GRAPH_HIGH_OUT_DEGREE", "description": f"Phân tán tiền tới {node.out_degree} tài khoản khác nhau"})
            if neighbor_fraud_count >= 2:
                risk_boost += 15.0
                reason_codes.append({"code": "GRAPH_FRAUD_RING_LINK", "description": f"Liên kết trực tiếp với {neighbor_fraud_count} tài khoản bị cảnh báo"})

            return {
                "in_degree": node.in_degree,
                "out_degree": node.out_degree,
                "total_in": round(node.total_in, 2),
                "total_out": round(node.total_out, 2),
                "tx_count": node.tx_count,
                "flow_ratio": round(flow_ratio, 3),
                "is_in_cycle": node.is_in_cycle,
                "neighbor_fraud_count": neighbor_fraud_count,
                "graph_risk_boost": min(risk_boost, 35.0),
                "advisory_only": True,
                "affects_risk_score": False,
                "simulated_data": True,
                "data_notice": SIMULATED_GRAPH_NOTICE,
                "reason_codes": reason_codes,
            }

    # -------------------------------------------------------------------------
    # Summary Statistics
    # -------------------------------------------------------------------------
    def get_stats(self) -> dict[str, Any]:
        """Global graph topology summary."""
        with self._lock:
            cycles = self.detect_cycles()
            components = self.connected_components()

            top_hubs = sorted(
                self.nodes.values(),
                key=lambda n: n.in_degree + n.out_degree,
                reverse=True,
            )[:5]

            return {
                "total_accounts": len(self.nodes),
                "total_transactions": len(self.edges_by_tx),
                "total_cycles_detected": len(cycles),
                "total_connected_clusters": len(components),
                "largest_cluster_size": len(components[0]) if components else 0,
                "simulated_data": True,
                "affects_risk_score": False,
                "data_notice": SIMULATED_GRAPH_NOTICE,
                "top_hub_accounts": [
                    {
                        "account_id": h.id,
                        "degree": h.in_degree + h.out_degree,
                        "in_degree": h.in_degree,
                        "out_degree": h.out_degree,
                        "highest_decision": h.highest_decision,
                        "risk_score": h.risk_score,
                    }
                    for h in top_hubs
                ],
                "sample_cycles": cycles[:3],
            }

    @staticmethod
    def _normalize_cycle(cycle: list[str]) -> list[str]:
        """Normalize cycle representation to canonical min-first rotation."""
        if not cycle:
            return cycle
        min_idx = cycle.index(min(cycle))
        return cycle[min_idx:] + cycle[:min_idx]

    @staticmethod
    def _node_dict(node: GraphNode) -> dict[str, Any]:
        return {
            "id": node.id,
            "label": node.id,
            "node_type": node.node_type,
            "risk_score": round(node.risk_score, 2),
            "highest_decision": node.highest_decision,
            "tx_count": node.tx_count,
            "total_in": round(node.total_in, 2),
            "total_out": round(node.total_out, 2),
            "in_degree": node.in_degree,
            "out_degree": node.out_degree,
            "is_in_cycle": node.is_in_cycle,
        }

    @staticmethod
    def _edge_dict(edge: GraphEdge) -> dict[str, Any]:
        return {
            "source": edge.source,
            "target": edge.target,
            "transaction_id": edge.transaction_id,
            "amount": round(edge.amount, 2),
            "type": edge.tx_type,
            "step": edge.step,
            "decision": edge.decision,
            "risk_score": round(edge.risk_score, 2),
            "is_cycle_edge": edge.is_cycle_edge,
        }
