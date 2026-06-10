from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, Literal


@dataclass(frozen=True)
class LoadedDocument:
    title: str
    text: str
    kind: str = "text"
    rows: list[dict[str, str]] = field(default_factory=list)


class _TextHTMLParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self.parts.append(text)

    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.parts)).strip()


def raw_text_to_chunks(text: str, *, chunk_size: int = 1000, overlap: int = 120) -> list[str]:
    """Split text into character windows with overlap."""

    normalized = text.strip()
    if not normalized:
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0:
        raise ValueError("overlap must be non-negative")
    step = max(1, chunk_size - overlap)
    chunks: list[str] = []
    for start in range(0, len(normalized), step):
        chunk = normalized[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(normalized):
            break
    return chunks


ChunkMode = Literal["char", "token", "markdown", "qa"]


def chunk_document_text(
    text: str,
    *,
    mode: ChunkMode = "char",
    chunk_size: int = 1000,
    overlap: int = 120,
) -> list[str]:
    """Split document text using the requested data processing mode.

    The modes mirror the first FastGPT-inspired processing modes while keeping
    this service dependency-light: token windows, markdown sections, and Q/A
    records all return plain chunks ready for embedding.
    """

    if mode == "char":
        return raw_text_to_chunks(text, chunk_size=chunk_size, overlap=overlap)
    if mode == "token":
        return _token_chunks(text, chunk_size=chunk_size, overlap=overlap)
    if mode == "markdown":
        return _markdown_chunks(text, chunk_size=chunk_size, overlap=overlap)
    if mode == "qa":
        return _qa_chunks(text, chunk_size=chunk_size, overlap=overlap)
    raise ValueError(f"Unsupported chunk mode: {mode}")


def _token_chunks(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0:
        raise ValueError("overlap must be non-negative")
    tokens = re.findall(r"\S+", text.strip())
    if not tokens:
        return []
    step = max(1, chunk_size - overlap)
    chunks: list[str] = []
    for start in range(0, len(tokens), step):
        chunk = " ".join(tokens[start : start + chunk_size]).strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(tokens):
            break
    return chunks


def _markdown_chunks(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    sections: list[str] = []
    current: list[str] = []
    for line in text.strip().splitlines():
        if line.lstrip().startswith("#") and current:
            sections.append("\n".join(current).strip())
            current = [line.rstrip()]
        else:
            current.append(line.rstrip())
    if current:
        sections.append("\n".join(current).strip())
    chunks: list[str] = []
    for section in sections:
        if len(section) <= chunk_size:
            chunks.append(section)
        else:
            chunks.extend(raw_text_to_chunks(section, chunk_size=chunk_size, overlap=overlap))
    return [chunk for chunk in chunks if chunk]


def _qa_chunks(text: str, *, chunk_size: int, overlap: int) -> list[str]:
    pairs = [
        match.group(0).strip()
        for match in re.finditer(
            r"(?ms)^Q:\s*.+?^A:\s*.+?(?=\n\s*\n\s*Q:|\Z)",
            text.strip(),
        )
    ]
    if pairs:
        return pairs
    return raw_text_to_chunks(text, chunk_size=chunk_size, overlap=overlap)


def load_document(path: str | Path) -> LoadedDocument:
    """Load a document by extension, using optional deps only when needed."""

    file_path = Path(path)
    ext = file_path.suffix.lower().lstrip(".")
    title = file_path.stem
    if ext in {"txt", "md"}:
        return LoadedDocument(title=title, text=file_path.read_text(encoding="utf-8"), kind="text")
    if ext == "html":
        parser = _TextHTMLParser()
        parser.feed(file_path.read_text(encoding="utf-8"))
        return LoadedDocument(title=title, text=parser.text(), kind="text")
    if ext == "csv":
        rows = _load_csv_rows(file_path)
        text = "\n".join(f"Q: {row['q']}\nA: {row['a']}" for row in rows)
        return LoadedDocument(title=title, text=text, kind="qa", rows=rows)
    if ext == "pdf":
        return LoadedDocument(title=title, text=_load_pdf(file_path), kind="text")
    if ext == "docx":
        return LoadedDocument(title=title, text=_load_docx(file_path), kind="text")
    if ext == "pptx":
        return LoadedDocument(title=title, text=_load_pptx(file_path), kind="text")
    if ext == "xlsx":
        return LoadedDocument(title=title, text=_load_xlsx(file_path), kind="text")
    raise ValueError(f"Unsupported document extension: {ext or '(none)'}")


def document_to_cards(
    *,
    title: str,
    text: str,
    project: str,
    platform: str,
    module: str,
    collection: str,
    id_factory: Callable[[int], str],
    chunk_size: int = 1000,
    overlap: int = 120,
    chunk_mode: ChunkMode = "char",
) -> list[dict]:
    """Convert raw document text into schema-compatible doc-chunk cards."""

    chunks = chunk_document_text(text, mode=chunk_mode, chunk_size=chunk_size, overlap=overlap)
    dataset_id = collection
    collection_id = collection
    source_doc_id = title
    cards: list[dict] = []
    for index, chunk in enumerate(chunks):
        signals = _signals(chunk)
        card_id = id_factory(index)
        summary = f"{title} chunk {index + 1}: {chunk[:160].strip()}"
        cards.append(
            {
                "index_layer": {
                    "problem_summary": summary,
                    "signals": signals,
                },
                "resolution_layer": {
                    "root_cause": "Reference document chunk",
                    "fix_strategy": chunk,
                    "patch_digest": f"Imported from document collection `{collection}`.",
                    "verification_plan": "Review the source document and cited chunk before applying.",
                    "abandoned_approaches": [],
                },
                "metadata": {
                    "id": card_id,
                    "date": _today(),
                    "project": project,
                    "platform": platform,
                    "module": module,
                    "source": "manual",
                    "severity": "P2",
                    "confidence": "confirmed",
                    "maturity": "verified",
                    "layer": "tech-wiki",
                    "sop_stage": ["development", "review"],
                    "kind": "doc-chunk",
                    "dataset_id": dataset_id,
                    "collection": collection,
                    "collection_id": collection_id,
                    "source_doc_id": source_doc_id,
                    "chunk_index": index,
                    "quick": False,
                    "references": [],
                    "contradicts": [],
                },
            }
        )
    return cards


def _today() -> str:
    from datetime import datetime

    return datetime.now().strftime("%Y-%m-%d")


def _signals(text: str) -> list[str]:
    tokens = [
        token.lower()
        for token in re.split(r"[\s,;./\-_|()（）、，。：:`'\"]+", text)
        if len(token.strip()) > 2
    ]
    seen: set[str] = set()
    signals: list[str] = []
    for token in tokens:
        if token in seen:
            continue
        seen.add(token)
        signals.append(token)
        if len(signals) >= 8:
            break
    i = 0
    while len(signals) < 5:
        signals.append(f"doc-{i}")
        i += 1
    return signals[:12]


def _load_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows: list[dict[str, str]] = []
        for row in reader:
            question = (row.get("q") or row.get("question") or "").strip()
            answer = (row.get("a") or row.get("answer") or "").strip()
            if question or answer:
                rows.append({"q": question, "a": answer})
        return rows


def _load_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ImportError("PDF loading requires optional dependency `pypdf`.") from exc
    reader = PdfReader(str(path))
    return "\n".join(page.extract_text() or "" for page in reader.pages).strip()


def _load_docx(path: Path) -> str:
    try:
        import docx
    except ImportError as exc:
        raise ImportError("DOCX loading requires optional dependency `python-docx`.") from exc
    document = docx.Document(str(path))
    return "\n".join(paragraph.text for paragraph in document.paragraphs if paragraph.text).strip()


def _load_pptx(path: Path) -> str:
    try:
        from pptx import Presentation
    except ImportError as exc:
        raise ImportError("PPTX loading requires optional dependency `python-pptx`.") from exc
    presentation = Presentation(str(path))
    parts: list[str] = []
    for slide in presentation.slides:
        for shape in slide.shapes:
            text = getattr(shape, "text", "")
            if text:
                parts.append(text)
    return "\n".join(parts).strip()


def _load_xlsx(path: Path) -> str:
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ImportError("XLSX loading requires optional dependency `openpyxl`.") from exc
    workbook = load_workbook(str(path), read_only=True, data_only=True)
    rows: list[str] = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            values = [str(value) for value in row if value is not None]
            if values:
                rows.append("\t".join(values))
    return "\n".join(rows).strip()
