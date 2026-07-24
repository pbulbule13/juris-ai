"""
Local LLM provider backed by Ollama.

Design notes
------------
- We use Ollama's **native** ``POST /api/chat`` with the ``format`` field set to a
  JSON schema for structured extraction. Ollama's OpenAI-compatible endpoint
  currently ignores ``response_format={"type": "json_schema"}`` (ollama#10001),
  so the native endpoint is the reliable path for schema-constrained output.
- The client is intentionally thin and dependency-light (``httpx``) and takes its
  base URL + model from settings but allows overrides, so it is trivially
  injectable/fakeable in tests and repointable at ``llama-server`` later.
- Everything here is LOCAL. No call in this module reaches any third party.
"""

from __future__ import annotations

from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from juris_ai.core.config import settings

T = TypeVar("T", bound=BaseModel)


class LocalLLMError(RuntimeError):
    """Raised when the local model is unreachable or returns unusable output."""


class LocalLLM:
    """Minimal async client for a local Ollama model."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        num_ctx: int | None = None,
        keep_alive: str | None = None,
        timeout: float = 600.0,
    ) -> None:
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.local_llm_model
        self.temperature = (
            temperature if temperature is not None else settings.local_llm_temperature
        )
        self.num_ctx = num_ctx or settings.local_llm_num_ctx
        self.keep_alive = keep_alive or settings.local_llm_keep_alive
        self.timeout = timeout

    async def health(self) -> dict[str, Any]:
        """Return service status and whether the configured model is available.

        Never raises for a down service — returns a structured status so the app
        can boot and show an "LLM offline" banner instead of crashing.
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                resp.raise_for_status()
                names = {m.get("name") for m in resp.json().get("models", [])}
        except (httpx.HTTPError, ValueError) as exc:
            return {"available": False, "model_present": False, "error": str(exc)}
        return {
            "available": True,
            "model_present": self.model in names,
            "model": self.model,
            "models": sorted(n for n in names if n),
        }

    async def complete(self, messages: list[dict[str, str]]) -> str:
        """Free-text chat completion (non-streaming)."""
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "keep_alive": self.keep_alive,
            "options": {"temperature": self.temperature, "num_ctx": self.num_ctx},
        }
        data = await self._post("/api/chat", payload)
        content = data.get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise LocalLLMError("Local model returned an empty completion.")
        return content

    async def structured(self, messages: list[dict[str, str]], schema: type[T]) -> T:
        """Schema-constrained extraction. Returns a validated Pydantic instance.

        Uses Ollama's native ``format`` to constrain token sampling to the schema,
        then validates with Pydantic (never trust runtime enforcement blindly).
        Retries once with an explicit repair instruction on validation failure.
        """
        json_schema = schema.model_json_schema()
        base_payload = {
            "model": self.model,
            "stream": False,
            "keep_alive": self.keep_alive,
            "format": json_schema,
            # temperature 0 for deterministic extraction
            "options": {"temperature": 0.0, "num_ctx": self.num_ctx},
        }

        data = await self._post("/api/chat", {**base_payload, "messages": messages})
        content = data.get("message", {}).get("content", "")
        try:
            return schema.model_validate_json(content)
        except ValidationError:
            repair = messages + [
                {"role": "assistant", "content": content},
                {
                    "role": "user",
                    "content": (
                        "That did not match the required schema. Return ONLY a valid "
                        "JSON object conforming exactly to the schema, nothing else."
                    ),
                },
            ]
            data = await self._post("/api/chat", {**base_payload, "messages": repair})
            content = data.get("message", {}).get("content", "")
            try:
                return schema.model_validate_json(content)
            except ValidationError as exc:
                raise LocalLLMError(f"Model output failed schema validation: {exc}") from exc

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(f"{self.base_url}{path}", json=payload)
                resp.raise_for_status()
                data: dict[str, Any] = resp.json()
                return data
        except httpx.HTTPError as exc:
            raise LocalLLMError(
                f"Local model call failed ({path}). Is Ollama running and is "
                f"'{self.model}' pulled?  ({exc})"
            ) from exc


_default: LocalLLM | None = None


def get_local_llm() -> LocalLLM:
    """Return a process-wide default LocalLLM instance."""
    global _default
    if _default is None:
        _default = LocalLLM()
    return _default
