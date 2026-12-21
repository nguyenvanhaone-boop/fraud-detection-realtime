import unittest
from backend.app.graph import TransactionGraph, derive_accounts


class TestTransactionGraph(unittest.TestCase):
    def setUp(self):
        self.graph = TransactionGraph()

    def test_derive_accounts(self):
        # Explicit accounts
        tx1 = {"nameOrig": "ACC_100", "nameDest": "ACC_200", "transaction_id": "tx1"}
        self.assertEqual(derive_accounts(tx1), ("ACC_100", "ACC_200"))

        # Deterministic accounts
        tx2 = {"transaction_id": "tx_abc_123", "step": 1, "type": "PAYMENT", "amount": 100}
        orig, dest = derive_accounts(tx2)
        self.assertTrue(orig.startswith("C"))
        self.assertTrue(dest.startswith("M"))
        self.assertNotEqual(orig, dest)

    def test_add_transaction_and_degrees(self):
        tx = {"nameOrig": "A", "nameDest": "B", "transaction_id": "tx1", "amount": 500.0, "step": 1, "type": "TRANSFER"}
        score = {"decision": "REVIEW", "risk_score": 65.5}
        edge = self.graph.add_transaction(tx, score)

        self.assertEqual(edge.source, "A")
        self.assertEqual(edge.target, "B")
        self.assertEqual(edge.amount, 500.0)
        self.assertEqual(self.graph.nodes["A"].out_degree, 1)
        self.assertEqual(self.graph.nodes["B"].in_degree, 1)
        self.assertEqual(self.graph.nodes["A"].highest_decision, "REVIEW")

    def test_bfs_subgraph_depth_and_limit(self):
        # Create chain: A -> B -> C -> D
        self.graph.add_transaction({"nameOrig": "A", "nameDest": "B", "transaction_id": "t1", "amount": 10})
        self.graph.add_transaction({"nameOrig": "B", "nameDest": "C", "transaction_id": "t2", "amount": 20})
        self.graph.add_transaction({"nameOrig": "C", "nameDest": "D", "transaction_id": "t3", "amount": 30})

        # 1-hop around B should get A, B, C (not D)
        sub1 = self.graph.bfs_subgraph(start_account_id="B", max_depth=1)
        node_ids = {n["id"] for n in sub1["nodes"]}
        self.assertIn("A", node_ids)
        self.assertIn("B", node_ids)
        self.assertIn("C", node_ids)
        self.assertNotIn("D", node_ids)

        # 2-hop around B should include D
        sub2 = self.graph.bfs_subgraph(start_account_id="B", max_depth=2)
        node_ids2 = {n["id"] for n in sub2["nodes"]}
        self.assertIn("D", node_ids2)

    def test_dfs_cycle_detection(self):
        # Create circular flow: A -> B -> C -> A
        self.graph.add_transaction({"nameOrig": "A", "nameDest": "B", "transaction_id": "c1", "amount": 100})
        self.graph.add_transaction({"nameOrig": "B", "nameDest": "C", "transaction_id": "c2", "amount": 100})
        self.graph.add_transaction({"nameOrig": "C", "nameDest": "A", "transaction_id": "c3", "amount": 100})

        cycles = self.graph.detect_cycles()
        self.assertEqual(len(cycles), 1)
        self.assertEqual(set(cycles[0]), {"A", "B", "C"})

        # Marking cycles should flag nodes and edges
        self.graph.mark_cycles()
        self.assertTrue(self.graph.nodes["A"].is_in_cycle)
        self.assertTrue(self.graph.nodes["B"].is_in_cycle)
        self.assertTrue(self.graph.nodes["C"].is_in_cycle)

    def test_connected_components(self):
        # Cluster 1: X -> Y
        self.graph.add_transaction({"nameOrig": "X", "nameDest": "Y", "transaction_id": "g1", "amount": 50})
        # Cluster 2: M -> N -> P
        self.graph.add_transaction({"nameOrig": "M", "nameDest": "N", "transaction_id": "g2", "amount": 50})
        self.graph.add_transaction({"nameOrig": "N", "nameDest": "P", "transaction_id": "g3", "amount": 50})

        components = self.graph.connected_components()
        self.assertEqual(len(components), 2)
        self.assertEqual(len(components[0]), 3)  # {M, N, P}
        self.assertEqual(len(components[1]), 2)  # {X, Y}

    def test_extract_node_features(self):
        # A sends to B and C; B has high risk
        self.graph.add_transaction({"nameOrig": "A", "nameDest": "B", "transaction_id": "f1", "amount": 100}, {"decision": "BLOCK_SIMULATED", "risk_score": 90.0})
        self.graph.add_transaction({"nameOrig": "A", "nameDest": "C", "transaction_id": "f2", "amount": 200}, {"decision": "APPROVE", "risk_score": 10.0})

        features = self.graph.extract_node_features("A")
        self.assertEqual(features["out_degree"], 2)
        self.assertEqual(features["in_degree"], 0)
        self.assertEqual(features["neighbor_fraud_count"], 1)
        self.assertGreaterEqual(features["graph_risk_boost"], 0.0)

    def test_get_stats(self):
        self.graph.add_transaction({"nameOrig": "N1", "nameDest": "N2", "transaction_id": "s1", "amount": 100})
        self.graph.add_transaction({"nameOrig": "N2", "nameDest": "N3", "transaction_id": "s2", "amount": 200})
        self.graph.add_transaction({"nameOrig": "N3", "nameDest": "N1", "transaction_id": "s3", "amount": 300})

        stats = self.graph.get_stats()
        self.assertEqual(stats["total_accounts"], 3)
        self.assertEqual(stats["total_transactions"], 3)
        self.assertEqual(stats["total_cycles_detected"], 1)
        self.assertEqual(stats["total_connected_clusters"], 1)
        self.assertEqual(len(stats["top_hub_accounts"]), 3)
        self.assertTrue(stats["simulated_data"])
        self.assertFalse(stats["affects_risk_score"])

    def test_detect_cycles_cache_respects_max_length(self):
        # 4-node cycle: A -> B -> C -> D -> A
        self.graph.add_transaction({"nameOrig": "A", "nameDest": "B", "transaction_id": "m1", "amount": 10})
        self.graph.add_transaction({"nameOrig": "B", "nameDest": "C", "transaction_id": "m2", "amount": 10})
        self.graph.add_transaction({"nameOrig": "C", "nameDest": "D", "transaction_id": "m3", "amount": 10})
        self.graph.add_transaction({"nameOrig": "D", "nameDest": "A", "transaction_id": "m4", "amount": 10})

        self.assertEqual(self.graph.detect_cycles(max_length=3), [])
        cycles_5 = self.graph.detect_cycles(max_length=5)
        self.assertEqual(len(cycles_5), 1)
        self.assertEqual(set(cycles_5[0]), {"A", "B", "C", "D"})

    def test_overlapping_cycles_all_detected(self):
        # Overlapping cycles: A->B->C->A, A->B->D->A, B->C->D->B
        edges = [
            ("A", "B", "o1"),
            ("B", "C", "o2"),
            ("C", "A", "o3"),
            ("B", "D", "o4"),
            ("D", "A", "o5"),
            ("C", "D", "o6"),
            ("D", "B", "o7"),
        ]
        for orig, dest, tx_id in edges:
            self.graph.add_transaction({"nameOrig": orig, "nameDest": dest, "transaction_id": tx_id, "amount": 50})

        cycles = self.graph.detect_cycles(max_length=4)
        cycle_sets = {frozenset(c) for c in cycles}
        self.assertIn(frozenset({"A", "B", "C"}), cycle_sets)
        self.assertIn(frozenset({"A", "B", "D"}), cycle_sets)
        self.assertIn(frozenset({"B", "C", "D"}), cycle_sets)
        self.assertTrue(self.graph.nodes["D"].is_in_cycle)
        self.assertTrue(self.graph.edges_by_tx["o7"].is_cycle_edge)

    def test_concurrent_read_write_thread_safety(self):
        import concurrent.futures

        def writer(i: int):
            self.graph.add_transaction(
                {"nameOrig": f"C{i % 5}", "nameDest": f"C{(i + 1) % 5}", "transaction_id": f"tx_{i}", "amount": 100}
            )

        def reader(_: int):
            self.graph.bfs_subgraph(max_depth=2, limit=20)
            self.graph.detect_cycles(max_length=5)
            self.graph.get_stats()

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(writer, i) for i in range(40)] + [pool.submit(reader, i) for i in range(40)]
            for fut in futures:
                fut.result()

        self.assertEqual(self.graph.get_stats()["total_transactions"], 40)


if __name__ == "__main__":
    unittest.main()
