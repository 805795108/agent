from __future__ import annotations

import tempfile
import unittest
from importlib import import_module
from pathlib import Path

from server.doc_loaders import chunk_document_text, document_to_cards, load_document, raw_text_to_chunks


class DocLoadersTest(unittest.TestCase):
    def test_raw_text_to_chunks_uses_overlap(self) -> None:
        chunks = raw_text_to_chunks("abcdefghij", chunk_size=6, overlap=2)

        self.assertEqual(chunks, ["abcdef", "efghij"])

    def test_chunk_document_text_token_mode_uses_word_windows(self) -> None:
        chunks = chunk_document_text(
            "alpha beta gamma delta epsilon zeta",
            mode="token",
            chunk_size=3,
            overlap=1,
        )

        self.assertEqual(chunks, ["alpha beta gamma", "gamma delta epsilon", "epsilon zeta"])

    def test_chunk_document_text_markdown_mode_keeps_sections_together(self) -> None:
        chunks = chunk_document_text(
            "# Intro\nAlpha beta.\n## Details\nGamma delta.",
            mode="markdown",
            chunk_size=80,
            overlap=0,
        )

        self.assertEqual(chunks, ["# Intro\nAlpha beta.", "## Details\nGamma delta."])

    def test_chunk_document_text_qa_mode_keeps_question_answer_pairs(self) -> None:
        chunks = chunk_document_text(
            "Q: What is RAG?\nA: Retrieval augmented generation.\n\nQ: Why rerank?\nA: Improve precision.",
            mode="qa",
            chunk_size=100,
            overlap=0,
        )

        self.assertEqual(
            chunks,
            [
                "Q: What is RAG?\nA: Retrieval augmented generation.",
                "Q: Why rerank?\nA: Improve precision.",
            ],
        )

    def test_load_txt_document(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "note.txt"
            path.write_text("hello knowledge", encoding="utf-8")

            doc = load_document(path)

        self.assertEqual(doc.title, "note")
        self.assertEqual(doc.text, "hello knowledge")
        self.assertEqual(doc.kind, "text")

    def test_load_html_document_strips_tags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "page.html"
            path.write_text("<h1>Title</h1><p>Hello <b>world</b></p>", encoding="utf-8")

            doc = load_document(path)

        self.assertIn("Title", doc.text)
        self.assertIn("Hello world", doc.text)
        self.assertNotIn("<h1>", doc.text)

    def test_load_csv_as_qa_rows(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "qa.csv"
            path.write_text("q,a\nWhat?,Answer\nWhy?,Because", encoding="utf-8")

            doc = load_document(path)

        self.assertEqual(doc.kind, "qa")
        self.assertEqual(
            doc.rows,
            [
                {"q": "What?", "a": "Answer"},
                {"q": "Why?", "a": "Because"},
            ],
        )

    def test_document_to_cards_marks_doc_chunk_kind(self) -> None:
        cards = document_to_cards(
            title="Guide",
            text="Use lenient enum parsing when DB values can drift.",
            project="agent_demo",
            platform="backend",
            module="dataset",
            collection="tech-wiki",
            id_factory=lambda _idx: "DEF-20260609-001",
            chunk_size=200,
        )

        self.assertEqual(len(cards), 1)
        card = cards[0]
        self.assertEqual(card["metadata"]["kind"], "doc-chunk")
        self.assertEqual(card["metadata"]["dataset_id"], "tech-wiki")
        self.assertEqual(card["metadata"]["collection"], "tech-wiki")
        self.assertEqual(card["metadata"]["collection_id"], "tech-wiki")
        self.assertEqual(card["metadata"]["source_doc_id"], "Guide")
        self.assertEqual(card["metadata"]["sop_stage"], ["development", "review"])
        self.assertEqual(card["metadata"]["chunk_index"], 0)
        self.assertIn("Guide", card["index_layer"]["problem_summary"])
        self.assertIn("lenient", card["index_layer"]["signals"])

    def test_kb_service_ingest_doc_cards_appends_cards_jsonl(self) -> None:
        service = import_module("server.kb_service")
        original_data = service.DATA
        original_root = service.ROOT
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                data = root / "defect-kb-data"
                service.ROOT = root
                service.DATA = data
                data.mkdir(parents=True)

                result = service.ingest_doc_cards(
                    [
                        {
                            "index_layer": {"problem_summary": "Doc chunk", "signals": ["alpha", "beta", "gamma", "delta", "epsilon"]},
                            "resolution_layer": {
                                "root_cause": "Reference document chunk",
                                "fix_strategy": "body",
                                "patch_digest": "imported",
                                "verification_plan": "read",
                                "abandoned_approaches": [],
                            },
                            "metadata": {
                                "id": "DEF-20260609-001",
                                "date": "2026-06-09",
                                "project": "demo",
                                "platform": "backend",
                                "module": "kb",
                                "source": "manual",
                                "severity": "P2",
                                "kind": "doc-chunk",
                            },
                        }
                    ],
                    actor="test",
                )

                cards_path = data / "cards.jsonl"
                self.assertEqual(result["written"], 1)
                self.assertTrue(cards_path.exists())
                self.assertIn('"kind": "doc-chunk"', cards_path.read_text(encoding="utf-8"))
        finally:
            service.DATA = original_data
            service.ROOT = original_root

    def test_ingest_document_payload_indexes_chunk_body_by_dataset(self) -> None:
        service = import_module("server.kb_service")
        original_data = service.DATA
        original_root = service.ROOT
        original_indexer = service.index_doc_cards
        indexed: dict[str, object] = {}

        def fake_indexer(cards, *, dataset_id):
            indexed["dataset_id"] = dataset_id
            indexed["texts"] = [
                card["resolution_layer"]["fix_strategy"]
                for card in cards
            ]
            return {"indexed": len(cards), "collection": f"dataset_{dataset_id}"}

        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                data = root / "defect-kb-data"
                service.ROOT = root
                service.DATA = data
                service.index_doc_cards = fake_indexer

                result = service.ingest_document_payload(
                    {
                        "title": "RAG Guide",
                        "text": "alpha beta gamma delta",
                        "project": "demo",
                        "platform": "backend",
                        "module": "kb",
                        "collection": "tech-wiki",
                        "chunk_size": 100,
                    },
                    actor="test",
                )

            self.assertEqual(result["indexed"], 1)
            self.assertEqual(indexed["dataset_id"], "tech-wiki")
            self.assertEqual(indexed["texts"], ["alpha beta gamma delta"])
        finally:
            service.DATA = original_data
            service.ROOT = original_root
            service.index_doc_cards = original_indexer


if __name__ == "__main__":
    unittest.main()
