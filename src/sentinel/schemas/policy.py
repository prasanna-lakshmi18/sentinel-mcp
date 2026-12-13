from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class Role(str, Enum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"


class ToolInvocationRequest(BaseModel):
    request_id: str
    agent_id: str
    role: Role
    tool_name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolInvocationResponse(BaseModel):
    request_id: str
    status: str
    result: Any = None
    redacted_fields: int = 0
    blocked_reason: str | None = None


class AuditLogEntry(BaseModel):
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    request_id: str
    agent_id: str
    role: Role
    tool_name: str
    allowed: bool
    redacted_count: int
    latency_ms: float
