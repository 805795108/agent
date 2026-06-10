from __future__ import annotations

import unittest

from server.rag_search import hybrid_rank


class RagSearchTest(unittest.TestCase):
    def test_hybrid_rank_uses_rrf_to_promote_items_seen_by_both_recallers(self) -> None:
        ranked = hybrid_rank(
            query="rerank rag",
            vector_results=[
                {"id": "A", "text": "semantic only", "score": 0.9},
                {"id": "B", "text": "rerank rag common", "score": 0.7},
            ],
            keyword_results=[
                {"id": "B", "text": "rerank rag common", "score": 1.0},
                {"id": "C", "text": "keyword only", "score": 0.8},
            ],
            top_k=3,
            reranker=None,
        )

        self.assertEqual([item["id"] for item in ranked], ["B", "A", "C"])
        self.assertGreater(ranked[0]["rrf_score"], ranked[1]["rrf_score"])

    def test_hybrid_rank_applies_injected_reranker_after_fusion(self) -> None:
        ranked = hybrid_rank(
            query="query",
            vector_results=[
                {"id": "A", "text": "first", "score": 0.9},
                {"id": "B", "text": "second", "score": 0.8},
            ],
            keyword_results=[],
            top_k=2,
            reranker=lambda _query, docs, _top_k: [1, 0],
        )

        self.assertEqual([item["id"] for item in ranked], ["B", "A"])


if __name__ == "__main__":
    unittest.main()
