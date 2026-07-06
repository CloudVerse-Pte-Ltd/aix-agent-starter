from __future__ import annotations

import asyncio
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from .config import Settings
from .evidence import EvidenceClient
from .gateway import GatewayClient, OfflineGatewayClient
from .retrieval import KnowledgeIndex


settings = Settings()
knowledge = KnowledgeIndex(settings.knowledge_dir)
evidence = EvidenceClient(settings)
gateway = OfflineGatewayClient(settings) if settings.offline_mode else GatewayClient(settings)
app = FastAPI(title="AIX Agent Starter", version="0.1.0")


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    endUserId: str | None = None
    endUserEmail: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ValueOutcomeRequest(BaseModel):
    runId: str | None = None
    outcomeType: str
    value: float | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


@app.get("/health")
async def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "workloadId": settings.workload_id,
        "offlineMode": settings.offline_mode,
        "knowledge": knowledge.stats(),
        "evidence": "enabled" if evidence.enabled() else "disabled",
    }


@app.post("/ask")
async def ask(request: AskRequest) -> dict[str, Any]:
    hits = knowledge.search(request.question)
    tool_result = sample_tool_lookup_status(request.question)
    metadata = {
        **request.metadata,
        "sourceSystem": "aix_agent_starter",
        "sourceSurface": "agent_console",
        "endUserId": request.endUserId,
        "endUserEmail": request.endUserEmail,
        "sampleTool": tool_result,
    }
    answer = await gateway.answer(question=request.question, citations=hits, metadata=metadata)
    await evidence.write_retrieval(run_id=answer.run_id, question=request.question, citations=hits, metadata=metadata)
    return {
        "answer": answer.answer,
        "citations": [
            {"ref": hit.ref, "title": hit.title, "score": hit.score, "contentHash": hit.content_hash}
            for hit in hits
        ],
        "evidence": {
            "runId": answer.run_id,
            "promptId": answer.prompt.prompt_id,
            "promptVersionId": answer.prompt.prompt_version_id,
            "promptVersion": answer.prompt.prompt_version,
            "promptContentHash": answer.prompt.content_hash,
            "route": answer.route,
            "cost": "see run" if answer.cost_usd is None else answer.cost_usd,
        },
    }


@app.post("/value-outcome")
async def value_outcome(request: ValueOutcomeRequest) -> dict[str, Any]:
    result = await evidence.emit_value_outcome(
        run_id=request.runId,
        outcome_type=request.outcomeType,
        value=request.value,
        metadata=request.metadata,
    )
    return {
        "recorded": result is not None,
        "claimBoundary": "No approved ROI is claimed by this endpoint.",
        "result": result,
    }


def sample_tool_lookup_status(question: str) -> dict[str, str]:
    if "deploy" in question.lower():
        return {"tool": "sample_status", "status": "deployment guidance available"}
    return {"tool": "sample_status", "status": "no tool action required"}


def main() -> None:
    import uvicorn

    uvicorn.run("aix_agent_starter.app:app", host="0.0.0.0", port=8080)


if __name__ == "__main__":
    main()
