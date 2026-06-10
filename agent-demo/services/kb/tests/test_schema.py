from __future__ import annotations

import unittest

from engine.schema import KnowledgeItem


class KnowledgeSchemaTest(unittest.TestCase):
    def test_document_chunk_item_carries_dataset_and_chunk_identity(self) -> None:
        item = KnowledgeItem(
            id="KB-20260609-001",
            kind="doc-chunk",
            dataset_id="tech-wiki",
            collection_id="guides",
            source_doc_id="guide.md",
            chunk_index=2,
            title="Guide",
            content="Use mixed recall before rerank.",
            summary="mixed recall guide",
            signals=["mixed", "recall", "rerank", "rag", "dataset"],
            metadata={"platform": "backend"},
        )

        self.assertEqual(item.kind, "doc-chunk")
        self.assertEqual(item.dataset_id, "tech-wiki")
        self.assertEqual(item.collection_id, "guides")
        self.assertEqual(item.chunk_index, 2)
        self.assertEqual(item.search_text, "mixed recall guide\nUse mixed recall before rerank.")

    def test_defect_card_is_a_supported_knowledge_kind(self) -> None:
        item = KnowledgeItem(
            id="DEF-20260609-001",
            kind="defect-card",
            dataset_id="defect-kb",
            collection_id="project",
            title="Enum drift",
            content="Use lenient parsing.",
            summary="Enum drift fix",
            signals=["enum", "drift", "parsing", "backend", "fix"],
        )

        self.assertEqual(item.kind, "defect-card")


if __name__ == "__main__":
    unittest.main()
