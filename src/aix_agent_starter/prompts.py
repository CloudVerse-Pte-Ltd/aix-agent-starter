from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings


LOCAL_SYSTEM_PROMPT = (
    "You are a governed support agent. Answer only from retrieved context. "
    "If context is missing, say what is missing and ask for the right source. "
    "Return concise answers with citations."
)


@dataclass(frozen=True)
class ServedPrompt:
    content: str
    prompt_id: str | None
    prompt_version_id: str | None
    prompt_version: str | None
    content_hash: str
    source: str
    stale: bool

    def metadata(self) -> dict[str, Any]:
        return {
            "promptId": self.prompt_id,
            "promptVersionId": self.prompt_version_id,
            "promptVersion": self.prompt_version,
            "promptContentHash": self.content_hash,
            "promptServedSource": self.source,
            "promptServedStale": self.stale,
        }


class PromptClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._etag: str | None = None
        self._lkg: dict[str, Any] | None = None
        self._expires_at = 0.0

    async def get(self) -> ServedPrompt:
        now = time.time()
        if self._lkg and now < self._expires_at:
            return self._from_payload(self._lkg, stale=False)
        if not self.settings.runtime_key:
            return self._local(stale=True, source="local_no_runtime_key")
        try:
            payload, etag = await self._fetch()
            if payload:
                self._etag = etag or self._etag
                self._lkg = payload
                ttl = int(payload.get("ttlSeconds") or self.settings.prompt_ttl_seconds)
                self._expires_at = now + max(5, min(ttl, 3600))
                return self._from_payload(payload, stale=False)
        except Exception:
            if self._lkg:
                return self._from_payload(self._lkg, stale=True)
        return self._local(stale=True, source="local_no_registry_prompt")

    async def _fetch(self) -> tuple[dict[str, Any] | None, str | None]:
        headers = {"authorization": f"Bearer {self.settings.runtime_key}", "accept": "application/json"}
        if self._etag:
            headers["if-none-match"] = self._etag
        url = f"{self.settings.control_plane_base_url.rstrip('/')}/api/prompts/bound"
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(url, headers=headers)
            if response.status_code == 304 and self._lkg:
                return self._lkg, self._etag
            response.raise_for_status()
            return response.json(), response.headers.get("etag")

    def _from_payload(self, payload: dict[str, Any], stale: bool) -> ServedPrompt:
        prompts = payload.get("prompts") if isinstance(payload.get("prompts"), list) else []
        selected = next((p for p in prompts if p.get("name") == self.settings.prompt_name and p.get("contentAvailable") is True), None)
        selected = selected or next((p for p in prompts if p.get("role") == "system" and p.get("contentAvailable") is True), None)
        if not selected:
            return self._local(stale=True, source="local_no_served_prompt")
        content = str(selected.get("content") or selected.get("contentText") or "")
        return ServedPrompt(
            content=content,
            prompt_id=selected.get("promptId"),
            prompt_version_id=selected.get("promptVersionId"),
            prompt_version=selected.get("version"),
            content_hash=hashlib.sha256(content.encode("utf-8")).hexdigest(),
            source="aix_registry",
            stale=stale,
        )

    def _local(self, *, stale: bool, source: str) -> ServedPrompt:
        return ServedPrompt(
            content=LOCAL_SYSTEM_PROMPT,
            prompt_id=None,
            prompt_version_id=None,
            prompt_version=None,
            content_hash=hashlib.sha256(LOCAL_SYSTEM_PROMPT.encode("utf-8")).hexdigest(),
            source=source,
            stale=stale,
        )

