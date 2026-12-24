"""Embedding client for opencode-go/qwen3-embedding-8b with local disk caching."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any

import httpx
import numpy as np

from app.config import CACHE_DIR, settings


class EmbeddingClient:
    def __init__(self) -> None:
        self.base_url = settings.embedding_base_url
        self.api_key = settings.embedding_api_key
        self.model = settings.embedding_model
        self.dimensions = settings.embedding_dimensions
        self.timeout = settings.llm_timeout_seconds
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    async def embed_texts(self, texts: list[str]) -> tuple[list[list[float]], int]:
        if not texts:
            return [], 0
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": settings.user_agent,
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "input": texts,
            "dimensions": self.dimensions,
        }
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/embeddings",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
        latency_ms = int((time.perf_counter() - t0) * 1000)
        items = sorted(data.get("data", []), key=lambda x: x.get("index", 0))
        vectors = [it["embedding"] for it in items]
        return vectors, latency_ms

    def load_or_build_index_sync_path(self, domain_id: str) -> Path:
        return CACHE_DIR / f"embeddings_{domain_id}.json"

    async def get_or_build_corpus_vectors(
        self,
        domain_id: str,
        doc_keys: list[str],
        doc_texts: list[str],
    ) -> np.ndarray:
        """Return L2-normalized embedding matrix (N x D) with SHA-256 disk caching."""
        signature = hashlib.sha256(
            json.dumps(
                {"model": self.model, "dim": self.dimensions, "keys": doc_keys, "texts": doc_texts},
                ensure_ascii=False,
            ).encode("utf-8")
        ).hexdigest()
        cache_file = self.load_or_build_index_sync_path(domain_id)
        if cache_file.exists():
            try:
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if cached.get("signature") == signature and len(cached.get("vectors", [])) == len(doc_texts):
                    arr = np.asarray(cached["vectors"], dtype=np.float32)
                    norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-12
                    return arr / norms
            except Exception:
                pass

        vectors, _ = await self.embed_texts(doc_texts)
        cache_file.write_text(
            json.dumps({"signature": signature, "keys": doc_keys, "vectors": vectors}),
            encoding="utf-8",
        )
        arr = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True) + 1e-12
        return arr / norms

    async def ping(self) -> dict[str, Any]:
        try:
            vecs, ms = await self.embed_texts(["ontology semantic index health check"])
            dim = len(vecs[0]) if vecs else 0
            return {"ok": True, "model": self.model, "dimensions": dim, "latency_ms": ms}
        except Exception as exc:
            return {"ok": False, "model": self.model, "error": str(exc)}


embedding_client = EmbeddingClient()
