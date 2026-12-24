"""Hybrid Ontology Retriever combining Qwen3-Embedding-8B cosine similarity + keyword/synonym scoring."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from app.clients.embedding_client import embedding_client
from app.core.domain_registry import DomainPack
from app.models.schemas import RetrievedConcept


@dataclass
class _CorpusDoc:
    kind: str
    id: str
    label: str
    detail: str
    keywords: list[str]
    text: str


class OntologyRetriever:
    def __init__(self) -> None:
        self._docs: dict[str, list[_CorpusDoc]] = {}
        self._vectors: dict[str, np.ndarray] = {}

    def _build_docs(self, pack: DomainPack) -> list[_CorpusDoc]:
        docs: list[_CorpusDoc] = []
        for e in pack.entities:
            syns = e.get("synonyms", [])
            attrs = ", ".join(f"{a['name']}({a['label']})" for a in e.get("key_attributes", []))
            text = (
                f"实体 {e['label']} ({e['id']} / {e.get('en_label', '')}) | "
                f"物理表: {e.get('physical_table', '')} | 别名: {', '.join(syns)} | "
                f"说明: {e.get('description', '')} | 字段: {attrs}"
            )
            docs.append(_CorpusDoc(
                kind="entity",
                id=e["id"],
                label=e["label"],
                detail=e.get("description", ""),
                keywords=[e["id"], e["label"], e.get("en_label", ""), e.get("physical_table", ""), *syns],
                text=text,
            ))
        for m in pack.metrics:
            syns = m.get("synonyms", [])
            text = (
                f"认证指标 {m['label']} ({m['id']}) | 别名: {', '.join(syns)} | "
                f"口径定义: {m.get('formula_human', '')} | 陷阱提醒: {m.get('trap_warning', '')}"
            )
            docs.append(_CorpusDoc(
                kind="metric",
                id=m["id"],
                label=m["label"],
                detail=m.get("formula_human", ""),
                keywords=[m["id"], m["label"], *syns],
                text=text,
            ))
        for r in pack.rules:
            text = f"业务规则 {r['label']} ({r['id']}) | 规则内容: {r.get('condition_human', '')}"
            docs.append(_CorpusDoc(
                kind="rule",
                id=r["id"],
                label=r["label"],
                detail=r.get("condition_human", ""),
                keywords=[r["id"], r["label"], r.get("trap_category", "")],
                text=text,
            ))
        for a in pack.actions:
            text = f"业务动作 {a['label']} ({a['id']}) | 说明: {a.get('description', '')}"
            docs.append(_CorpusDoc(
                kind="action",
                id=a["id"],
                label=a["label"],
                detail=a.get("description", ""),
                keywords=[a["id"], a["label"], a.get("category", "")],
                text=text,
            ))
        return docs

    async def ensure_indexed(self, pack: DomainPack) -> None:
        if pack.id in self._vectors:
            return
        docs = self._build_docs(pack)
        keys = [f"{d.kind}:{d.id}" for d in docs]
        texts = [d.text for d in docs]
        matrix = await embedding_client.get_or_build_corpus_vectors(pack.id, keys, texts)
        self._docs[pack.id] = docs
        self._vectors[pack.id] = matrix

    def _keyword_score(self, query: str, keywords: list[str]) -> float:
        q = query.lower()
        hits = 0
        for kw in keywords:
            k = (kw or "").strip().lower()
            if len(k) >= 2 and k in q:
                hits += 1
        if hits == 0:
            return 0.0
        return min(1.0, 0.45 + 0.25 * (hits - 1))

    async def retrieve(self, pack: DomainPack, query: str, top_k: int = 8) -> tuple[list[RetrievedConcept], int]:
        await self.ensure_indexed(pack)
        docs = self._docs[pack.id]
        matrix = self._vectors[pack.id]

        q_vecs, latency_ms = await embedding_client.embed_texts([query])
        q_arr = np.asarray(q_vecs[0], dtype=np.float32)
        q_arr = q_arr / (np.linalg.norm(q_arr) + 1e-12)
        cos_scores = matrix @ q_arr

        scored: list[tuple[float, _CorpusDoc]] = []
        for idx, doc in enumerate(docs):
            cos_s = float(max(0.0, cos_scores[idx]))
            kw_s = self._keyword_score(query, doc.keywords)
            hybrid = 0.75 * cos_s + 0.25 * kw_s
            scored.append((hybrid, doc))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = [
            RetrievedConcept(
                kind=doc.kind,  # type: ignore[arg-type]
                id=doc.id,
                label=doc.label,
                score=round(score, 4),
                detail=doc.detail,
            )
            for score, doc in scored[:top_k]
        ]
        return results, latency_ms


ontology_retriever = OntologyRetriever()
