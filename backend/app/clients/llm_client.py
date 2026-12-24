"""OpenAI-compatible LLM client tailored for OpenCode Go (DeepSeek V4.1 Flash)."""

from __future__ import annotations

import json
import re
import time
import uuid
from typing import Any

import httpx

from app.config import settings


def extract_json_object(text: str) -> dict[str, Any]:
    """Robustly extract the first JSON object from an LLM response."""
    if not text:
        raise ValueError("Empty LLM response")
    cleaned = text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    else:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return json.loads(cleaned, strict=False)


class LLMClient:
    def __init__(self) -> None:
        self.base_url = settings.llm_base_url
        self.api_key = settings.llm_api_key
        self.model = settings.llm_model
        self.timeout = settings.llm_timeout_seconds

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        session_id: str | None = None,
        temperature: float | None = None,
        max_tokens: int = 4096,
        reasoning_effort: str | None = "none",
        json_mode: bool = False,
    ) -> tuple[str, int, dict[str, Any]]:
        sid = session_id or f"onto-sess-{uuid.uuid4().hex[:10]}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "User-Agent": settings.user_agent,
            "x-opencode-session": sid,
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": settings.llm_temperature if temperature is None else temperature,
            "max_tokens": max_tokens,
        }
        if reasoning_effort:
            payload["reasoning_effort"] = reasoning_effort
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        t0 = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
        latency_ms = int((time.perf_counter() - t0) * 1000)
        content = data["choices"][0]["message"].get("content") or ""
        usage = data.get("usage", {})
        return content, latency_ms, usage

    async def chat_json(
        self,
        system_prompt: str,
        user_prompt: str,
        session_id: str | None = None,
        max_tokens: int = 4096,
        reasoning_effort: str | None = "none",
    ) -> tuple[dict[str, Any], int]:
        content, latency_ms, _ = await self.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            session_id=session_id,
            max_tokens=max_tokens,
            reasoning_effort=reasoning_effort,
            json_mode=True,
        )
        try:
            return extract_json_object(content), latency_ms
        except Exception:
            # 1 fast retry explicitly reminding single-line SQL without unescaped double quotes
            retry_content, retry_ms, _ = await self.chat_completion(
                messages=[
                    {"role": "system", "content": system_prompt + "\n注意：严格返回合法单行JSON，SQL中禁止使用双引号，用英文下划线别名。"},
                    {"role": "user", "content": user_prompt},
                ],
                session_id=f"{session_id}-jfix",
                max_tokens=max_tokens,
                reasoning_effort="none",
                json_mode=True,
            )
            return extract_json_object(retry_content), latency_ms + retry_ms

    async def ping(self) -> dict[str, Any]:
        try:
            content, ms, _ = await self.chat_completion(
                messages=[{"role": "user", "content": "Reply OK"}],
                session_id="onto-healthcheck",
                max_tokens=256,
            )
            return {"ok": True, "model": self.model, "latency_ms": ms, "sample": content[:40]}
        except Exception as exc:
            return {"ok": False, "model": self.model, "error": str(exc)}


llm_client = LLMClient()
