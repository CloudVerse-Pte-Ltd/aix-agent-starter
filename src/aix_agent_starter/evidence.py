from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx

from .config import Settings
from .retrieval import Citation


@dataclass
class EvidenceClient:
    settings: Settings

    def enabled(self) -> bool:
        return bool(self.settings.runtime_key and self.settings.control_plane_base_url and not self.settings.offline_mode)

    async def write_retrieval(self, *, run_id: str | None, question: str, citations: list[Citation], metadata: dict[str, Any]) -> dict[str, Any] | None:
        if not self.enabled() or not run_id or not citations:
            return None
        return await self._post("/api/support-agent/knowledge/retrieval-evidence", {
            "runId": run_id,
            "question": question,
            "sourceRef": f"starter-kit:{self.settings.workload_id}",
            "citations": [
                {
                    "ref": citation.ref,
                    "title": citation.title,
                    "score": citation.score,
                    "contentHash": citation.content_hash,
                }
                for citation in citations
            ],
            "metadata": metadata,
        })

    async def emit_value_outcome(self, *, run_id: str | None, outcome_type: str, value: float | None, metadata: dict[str, Any]) -> dict[str, Any] | None:
        if not self.enabled() or not run_id:
            return None
        return await self._post("/api/aix/value/outcomes", {
            "runId": run_id,
            "workloadId": self.settings.workload_id,
            "outcomeType": outcome_type,
            "value": value,
            "metadata": metadata,
            "claimBoundary": "Starter kit records an explicit value outcome event only; it does not claim approved ROI.",
        })

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "authorization": f"Bearer {self.settings.runtime_key}",
            "content-type": "application/json",
            "accept": "application/json",
        }
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(f"{self.settings.control_plane_base_url.rstrip('/')}{path}", json=payload, headers=headers)
            response.raise_for_status()
            return response.json()

