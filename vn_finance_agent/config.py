from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class Settings:
    host: str = os.getenv("VN_AGENT_HOST", "127.0.0.1")
    port: int = int(os.getenv("VN_AGENT_PORT", "8080"))
    provider: str = os.getenv("VN_AGENT_PROVIDER", "mock").lower()
    cache_ttl_seconds: int = int(os.getenv("VN_AGENT_CACHE_TTL", "300"))

