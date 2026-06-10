from __future__ import annotations

import unittest

from server.query_planning import deep_rag_search, extend_query


class QueryPlanningTest(unittest.TestCase):
    def test_extend_query_parses_llm_json_array_and_keeps_original(self) -> None:
        queries = extend_query(
            "How to improve RAG recall?",
            llm=lambda _prompt: '["mixed recall", "query rewrite", "rerank"]',
            max_queries=3,
        )

        self.assertEqual(
            queries,
            ["How to improve RAG recall?", "mixed recall", "query rewrite"],
        )

    def test_deep_rag_search_deduplicates_iterative_results(self) -> None:
        calls: list[str] = []

        def search(query: str):
            calls.append(query)
            return [
                {"id": "A", "summary": "shared"},
                {"id": query, "summary": query},
            ]

        results = deep_rag_search(
            "root",
            search=search,
            extender=lambda query: [query, f"{query}-next"],
            max_depth=2,
            top_k=5,
        )

        self.assertEqual(calls, ["root", "root-next"])
        self.assertEqual([item["id"] for item in results], ["A", "root", "root-next"])


if __name__ == "__main__":
    unittest.main()
