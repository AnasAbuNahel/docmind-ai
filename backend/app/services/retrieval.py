"""Hybrid retrieval: BM25 keyword search fused with optional embedding search.

BM25 needs no external service, so search works out of the box. When a Voyage AI
key is configured, chunks also get embeddings and the two rankings are merged
with Reciprocal Rank Fusion (RRF), which rewards passages that rank well in both.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

import numpy as np

TOKEN_RE = re.compile(r"\w+", re.UNICODE)
STOPWORDS = frozenset(
    "a an and are as at be by for from has have how i in is it its of on or that the this to "
    "was were what when where which who why will with you your do does did can".split()
)
K1, B = 1.5, 0.75
RRF_K = 60


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOPWORDS and len(t) > 1]


@dataclass
class Candidate:
    chunk_id: int
    text: str


def bm25_rank(query: str, candidates: list[Candidate]) -> list[tuple[int, float]]:
    q_terms = set(tokenize(query))
    if not q_terms or not candidates:
        return []
    docs = [Counter(tokenize(c.text)) for c in candidates]
    lengths = [sum(d.values()) for d in docs]
    avg_len = (sum(lengths) / len(lengths)) or 1.0
    n = len(docs)
    df = {t: sum(1 for d in docs if t in d) for t in q_terms}
    idf = {t: math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5)) for t in q_terms}

    scored = []
    for cand, tf, length in zip(candidates, docs, lengths, strict=True):
        score = 0.0
        for t in q_terms:
            f = tf.get(t, 0)
            if f:
                score += idf[t] * f * (K1 + 1) / (f + K1 * (1 - B + B * length / avg_len))
        if score > 0:
            scored.append((cand.chunk_id, score))
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored


def vector_rank(query_vec: list[float], vectors: dict[int, list[float]]) -> list[tuple[int, float]]:
    if not vectors:
        return []
    ids = list(vectors)
    matrix = np.asarray([vectors[i] for i in ids], dtype=np.float32)
    q = np.asarray(query_vec, dtype=np.float32)
    sims = matrix @ q / (np.linalg.norm(matrix, axis=1) * np.linalg.norm(q) + 1e-9)
    order = np.argsort(-sims)
    return [(ids[i], float(sims[i])) for i in order]


def reciprocal_rank_fusion(*rankings: list[tuple[int, float]]) -> list[tuple[int, float]]:
    fused: dict[int, float] = {}
    for ranking in rankings:
        for rank, (chunk_id, _score) in enumerate(ranking):
            fused[chunk_id] = fused.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank + 1)
    return sorted(fused.items(), key=lambda x: x[1], reverse=True)
