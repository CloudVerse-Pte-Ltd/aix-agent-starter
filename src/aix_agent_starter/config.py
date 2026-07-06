from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    runtime_key: str = os.getenv("AIX_RUNTIME_KEY", "")
    workload_id: str = os.getenv("AIX_WORKLOAD_ID", "aix-agent-starter")
    gateway_base_url: str = os.getenv("AIX_GATEWAY_BASE_URL", "https://aix.cloudverse.ai/v1")
    control_plane_base_url: str = os.getenv("AIX_CONTROL_PLANE_BASE_URL", "https://aix.cloudverse.ai")
    model: str = os.getenv("AIX_MODEL", "aix/auto")
    prompt_name: str = os.getenv("AIX_PROMPT_NAME", "starter-agent-system")
    prompt_ttl_seconds: int = int(os.getenv("AIX_PROMPT_TTL_SECONDS", "60"))
    knowledge_dir: str = os.getenv("AIX_KNOWLEDGE_DIR", "data/knowledge")
    offline_mode: bool = os.getenv("AIX_OFFLINE_MODE", "0") == "1"

    def require_runtime_key(self) -> None:
        if not self.runtime_key and not self.offline_mode:
            raise RuntimeError("AIX_RUNTIME_KEY is required unless AIX_OFFLINE_MODE=1")

