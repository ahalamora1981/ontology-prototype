"""TypeSafe AI System One Decision Model client (opencode-go/jev-1.16)."""

from __future__ import annotations

import time
from typing import Any

import httpx

from app.config import settings


class DecisionClient:
    def __init__(self) -> None:
        self.url = settings.decision_url
        self.api_key = settings.llm_api_key
        self.model = settings.decision_model
        self.timeout = min(settings.llm_timeout_seconds, 30.0)

    async def decide(
        self,
        state: str | dict[str, Any],
        questions: dict[str, dict[str, Any]],
    ) -> tuple[dict[str, Any], int]:
        """Evaluate typed questions (noul / choice / score) in parallel against state."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": settings.user_agent,
        }
        payload = {
            "model": self.model,
            "state": state,
            "questions": questions,
        }
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(self.url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
        latency_ms = int((time.perf_counter() - t0) * 1000)
        return data.get("answers", {}), latency_ms

    async def ping(self) -> dict[str, Any]:
        try:
            answers, ms = await self.decide(
                state="System health check for pharmaceutical supply chain ontology.",
                questions={
                    "ready": {
                        "type": "noul",
                        "instructions": "Is this a system health check message?",
                    }
                },
            )
            return {
                "ok": True,
                "model": self.model,
                "latency_ms": ms,
                "sample": answers.get("ready"),
            }
        except Exception as exc:
            return {"ok": False, "model": self.model, "error": str(exc)}


decision_client = DecisionClient()
