from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from openai import AsyncOpenAI

from .config import Settings
from .prompts import PromptClient, ServedPrompt
from .retrieval import Citation


@dataclass(frozen=True)
class GatewayAnswer:
    answer: str
    run_id: str | None
    prompt: ServedPrompt
    route: str | None
    cost_usd: float | None


class GatewayClient:
    def __init__(self, settings: Settings, prompts: PromptClient | None = None) -> None:
        settings.require_runtime_key()
        self.settings = settings
        self.prompts = prompts or PromptClient(settings)
        self.client = AsyncOpenAI(base_url=settings.gateway_base_url, api_key=settings.runtime_key or "offline")

    async def answer(self, *, question: str, citations: list[Citation], metadata: dict[str, Any]) -> GatewayAnswer:
        prompt = await self.prompts.get()
        context = "\n\n".join(f"[{hit.ref}] {hit.text}" for hit in citations) or "No retrieved context."
        response = await self.client.chat.completions.with_raw_response.create(
            model=self.settings.model,
            messages=[
                {"role": "system", "content": prompt.content},
                {"role": "user", "content": f"Question: {question}\n\nContext:\n{context}"},
            ],
            temperature=0.2,
            extra_body={
                "promptId": prompt.prompt_id,
                "promptVersionId": prompt.prompt_version_id,
                "metadata": {
                    **metadata,
                    **prompt.metadata(),
                    "workloadId": self.settings.workload_id,
                    "sourceSurface": metadata.get("sourceSurface") or "aix_agent_starter",
                    "citationRefs": [hit.ref for hit in citations],
                },
            },
        )
        parsed = response.parse()
        dumped = parsed.model_dump() if hasattr(parsed, "model_dump") else {}
        aix = dumped.get("aix") if isinstance(dumped.get("aix"), dict) else {}
        headers = response.headers
        return GatewayAnswer(
            answer=parsed.choices[0].message.content or "",
            run_id=_first(aix.get("runId"), aix.get("run_id"), headers.get("x-aix-run"), headers.get("x-aix-execution-id")),
            prompt=prompt,
            route=_first(aix.get("modelServed"), aix.get("routeReason"), headers.get("x-aix-model-served"), headers.get("x-aix-route-reason")),
            cost_usd=_float(aix.get("costUsd"), aix.get("actualCostUsd"), aix.get("estimatedCostUsd")),
        )


class OfflineGatewayClient:
    def __init__(self, settings: Settings, prompts: PromptClient | None = None) -> None:
        self.settings = settings
        self.prompts = prompts or PromptClient(settings)

    async def answer(self, *, question: str, citations: list[Citation], metadata: dict[str, Any]) -> GatewayAnswer:
        prompt = await self.prompts.get()
        if not citations:
            text = "I do not have enough retrieved context to answer that yet."
        else:
            refs = ", ".join(hit.ref for hit in citations[:2])
            text = f"Based on the retrieved source, {question.strip()} is covered by the cited guidance. Sources: {refs}"
        return GatewayAnswer(answer=text, run_id=None, prompt=prompt, route="offline", cost_usd=None)


def _first(*values: Any) -> str | None:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _float(*values: Any) -> float | None:
    for value in values:
        if isinstance(value, (int, float)):
            return float(value)
        if isinstance(value, str):
            try:
                return float(value)
            except ValueError:
                pass
    return None

