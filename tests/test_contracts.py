import os

os.environ.setdefault("AIX_OFFLINE_MODE", "1")

import pytest

from aix_agent_starter.config import Settings
from aix_agent_starter.prompts import PromptClient
from aix_agent_starter.retrieval import KnowledgeIndex


def test_retrieval_returns_real_chunk_refs():
    index = KnowledgeIndex("data/knowledge")
    hits = index.search("How do I connect an agent to AIX?")
    assert hits
    assert hits[0].ref.startswith("sample.md#")
    assert hits[0].content_hash


@pytest.mark.asyncio
async def test_prompt_without_runtime_key_is_marked_stale():
    prompt = await PromptClient(Settings(offline_mode=True, runtime_key="")).get()
    assert prompt.stale is True
    assert prompt.prompt_id is None
    assert prompt.content_hash
