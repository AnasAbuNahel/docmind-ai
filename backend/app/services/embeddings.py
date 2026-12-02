"""Optional semantic embeddings via the Voyage AI REST API."""

from __future__ import annotations

import logging

import httpx

logger = logging.getLogger(__name__)
VOYAGE_URL = "https://api.voyageai.com/v1/embeddings"
BATCH = 64


class Embedder:
    def __init__(self, api_key: str, model: str, client: httpx.Client | None = None):
        self.api_key = api_key
        self.model = model
        self.client = client or httpx.Client(timeout=30)

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    def embed(self, texts: list[str], input_type: str) -> list[list[float]] | None:
        """Returns one vector per text, or None if the service is unavailable."""
        if not self.enabled or not texts:
            return None
        vectors: list[list[float]] = []
        try:
            for start in range(0, len(texts), BATCH):
                res = self.client.post(
                    VOYAGE_URL,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "input": texts[start : start + BATCH],
                        "model": self.model,
                        "input_type": input_type,
                    },
                )
                res.raise_for_status()
                data = sorted(res.json()["data"], key=lambda d: d["index"])
                vectors.extend(d["embedding"] for d in data)
        except (httpx.HTTPError, KeyError, ValueError):
            logger.exception("Embedding request failed; falling back to keyword search")
            return None
        return vectors
