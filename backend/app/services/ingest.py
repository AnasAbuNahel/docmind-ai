"""Turns uploaded files into clean, overlapping text chunks."""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PdfReadError

ALLOWED = {
    "pdf": "application/pdf",
    "txt": "text/plain",
    "md": "text/markdown",
}
CHUNK_CHARS = 900
OVERLAP_CHARS = 150
MAX_PAGES = 500


class IngestError(ValueError):
    pass


@dataclass
class Page:
    number: int
    text: str


@dataclass
class TextChunk:
    page: int
    position: int
    text: str


def detect_type(filename: str, head: bytes) -> str:
    """Validates by extension AND content (magic bytes), never trusting the client MIME type."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED:
        raise IngestError("Only PDF, TXT and Markdown files are supported.")
    if ext == "pdf" and not head.startswith(b"%PDF-"):
        raise IngestError("This file is not a valid PDF.")
    if ext != "pdf" and b"\x00" in head[:2048]:
        raise IngestError("This file does not look like plain text.")
    return ext


def extract_pages(data: bytes, ext: str) -> list[Page]:
    if ext == "pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            if reader.is_encrypted:
                raise IngestError("Password-protected PDFs are not supported.")
            if len(reader.pages) > MAX_PAGES:
                raise IngestError(f"PDFs are limited to {MAX_PAGES} pages.")
            pages = [Page(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages)]
        except PdfReadError as exc:
            raise IngestError("The PDF could not be read.") from exc
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise IngestError("Text files must be UTF-8 encoded.") from exc
        pages = [Page(1, text)]
    if ext == "pdf":
        # PDF text is hard-wrapped per visual line: re-flow single line breaks into spaces.
        pages = [
            Page(p.number, re.sub(r"(?<!\n)\n(?!\n)", " ", re.sub(r"-\n(?=[a-z])", "", p.text)))
            for p in pages
        ]
    pages = [Page(p.number, normalize(p.text)) for p in pages]
    if not any(p.text for p in pages):
        raise IngestError("No readable text was found (scanned PDFs need OCR first).")
    return pages


def normalize(text: str) -> str:
    text = text.replace("\r\n", "\n").replace(" ", " ")
    text = re.sub(r"-\n(?=[a-z])", "", text)  # re-join hyphenated line breaks
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_pages(pages: list[Page]) -> list[TextChunk]:
    """Packs paragraphs into ~CHUNK_CHARS windows with overlap, never crossing pages."""
    chunks: list[TextChunk] = []
    for page in pages:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", page.text) if p.strip()]
        buffer = ""
        for para in paragraphs:
            for piece in _split_long(para):
                if buffer and len(buffer) + len(piece) + 1 > CHUNK_CHARS:
                    chunks.append(TextChunk(page.number, len(chunks), buffer))
                    buffer = buffer[-OVERLAP_CHARS:].split(" ", 1)[-1] + " " + piece
                else:
                    buffer = f"{buffer}\n{piece}" if buffer else piece
        if buffer.strip():
            chunks.append(TextChunk(page.number, len(chunks), buffer.strip()))
    return chunks


def _split_long(paragraph: str) -> list[str]:
    if len(paragraph) <= CHUNK_CHARS:
        return [paragraph]
    sentences = re.split(r"(?<=[.!?؟])\s+", paragraph)
    out, current = [], ""
    for sentence in sentences:
        while len(sentence) > CHUNK_CHARS:  # pathological sentence: hard wrap
            out.append(sentence[:CHUNK_CHARS])
            sentence = sentence[CHUNK_CHARS:]
        if current and len(current) + len(sentence) + 1 > CHUNK_CHARS:
            out.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        out.append(current)
    return out
