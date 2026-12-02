"""Runs hybrid search over one user's chunks."""

from __future__ import annotations

from flask import current_app
from sqlalchemy import select

from ..extensions import db
from ..models import Chunk, Document
from .embeddings import Embedder
from .llm import Source
from .retrieval import Candidate, bm25_rank, reciprocal_rank_fusion, vector_rank


def get_embedder() -> Embedder:
    cfg = current_app.config
    embedder = current_app.extensions.get("docmind_embedder")
    if embedder is None:
        embedder = Embedder(cfg["VOYAGE_API_KEY"], cfg["VOYAGE_MODEL"])
        current_app.extensions["docmind_embedder"] = embedder
    return embedder


def search(owner_id: int, query: str, document_ids: list[int] | None = None) -> list[Source]:
    top_k = current_app.config["RETRIEVAL_TOP_K"]
    stmt = (
        select(Chunk.id, Chunk.text, Chunk.page, Chunk.document_id, Chunk.embedding, Document.title)
        .join(Document, Document.id == Chunk.document_id)
        .where(Chunk.owner_id == owner_id)  # tenant isolation
    )
    if document_ids:
        stmt = stmt.where(Chunk.document_id.in_(document_ids))
    rows = db.session.execute(stmt).all()
    if not rows:
        return []

    by_id = {r.id: r for r in rows}
    rankings = [bm25_rank(query, [Candidate(r.id, r.text) for r in rows])]

    vectors = {r.id: r.embedding for r in rows if r.embedding}
    if vectors:
        q_vec = get_embedder().embed([query], input_type="query")
        if q_vec:
            rankings.append(vector_rank(q_vec[0], vectors))

    fused = reciprocal_rank_fusion(*rankings) if len(rankings) > 1 else rankings[0]
    return [
        Source(
            number=i + 1,
            chunk_id=chunk_id,
            document_id=by_id[chunk_id].document_id,
            document_title=by_id[chunk_id].title,
            page=by_id[chunk_id].page,
            text=by_id[chunk_id].text,
        )
        for i, (chunk_id, _score) in enumerate(fused[:top_k])
    ]
