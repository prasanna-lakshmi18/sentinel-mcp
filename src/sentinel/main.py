from contextlib import asynccontextmanager
import time
from typing import Any
from fastapi import FastAPI
from pydantic import BaseModel, Field
from src.sentinel.adapters.postgres_tool import UnsafeQueryError, run_readonly_query
from src.sentinel.middleware.audit import AuditStore, RateLimitExceeded, SlidingWindowRateLimiter
from src.sentinel.middleware.rbac import RBACError, authorize_tool
from src.sentinel.middleware.redactor import redact_payload
from src.sentinel.adapters.git_tool import get_git_log
from src.sentinel.schemas.policy import (
    AuditLogEntry,
    Role,
    ToolInvocationRequest,
    ToolInvocationResponse,
)

audit_store = AuditStore()
rate_limiter = SlidingWindowRateLimiter(max_requests=30, window_seconds=60.0)

TOOL_CATALOG: list[dict[str, Any]] = [
    {
        "name": "db.read_query",
        "description": "Execute a validated read-only SQL SELECT query",
        "inputSchema": {
            "type": "object",
            "properties": {"sql": {"type": "string"}},
            "required": ["sql"],
        },
    },
    {
        "name": "git.log",
        "description": "Fetch recent commit summaries",
        "inputSchema": {
            "type": "object",
            "properties": {"limit": {"type": "integer", "default": 5}},
        },
    },
]


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: int | str | None = None
    method: str
    params: dict[str, Any] = Field(default_factory=dict)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await audit_store.init_db()
    yield


app = FastAPI(title="Sentinel-MCP Gateway", version="0.2.0", lifespan=lifespan)


def execute_mock_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    if tool_name == "db.read_query":
        sql = arguments.get("sql", "SELECT id, email FROM users LIMIT 5")
        return run_readonly_query(sql)
    if tool_name == "git.log":
        limit = int(arguments.get("limit", 5))
        return get_git_log(limit=limit)
    return {"output": f"Executed {tool_name} with {arguments}"}


@app.post("/mcp/invoke", response_model=ToolInvocationResponse)
async def invoke_tool(req: ToolInvocationRequest) -> ToolInvocationResponse:
    start = time.perf_counter()
    allowed = False
    redacted_count = 0
    try:
        rate_limiter.check(req.agent_id)
        authorize_tool(req.role, req.tool_name)
        allowed = True
        raw_result = execute_mock_tool(req.tool_name, req.arguments)
        clean_result, redacted_count = redact_payload(raw_result)
        latency_ms = (time.perf_counter() - start) * 1000
        await audit_store.record(
            AuditLogEntry(
                request_id=req.request_id,
                agent_id=req.agent_id,
                role=req.role,
                tool_name=req.tool_name,
                allowed=True,
                redacted_count=redacted_count,
                latency_ms=latency_ms,
            )
        )
        return ToolInvocationResponse(
            request_id=req.request_id,
            status="success",
            result=clean_result,
            redacted_fields=redacted_count,
        )
    except (RateLimitExceeded, RBACError, UnsafeQueryError) as exc:
        latency_ms = (time.perf_counter() - start) * 1000
        await audit_store.record(
            AuditLogEntry(
                request_id=req.request_id,
                agent_id=req.agent_id,
                role=req.role,
                tool_name=req.tool_name,
                allowed=allowed,
                redacted_count=redacted_count,
                latency_ms=latency_ms,
            )
        )
        return ToolInvocationResponse(
            request_id=req.request_id,
            status="blocked",
            result=None,
            redacted_fields=redacted_count,
            blocked_reason=str(exc),
        )


@app.post("/mcp/rpc")
async def handle_json_rpc(rpc: JsonRpcRequest) -> dict[str, Any]:
    if rpc.method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": rpc.id,
            "result": {"tools": TOOL_CATALOG},
        }

    if rpc.method == "tools/call":
        meta = rpc.params.get("_meta", {})
        role_raw = meta.get("role", "developer")
        role = Role(role_raw) if role_raw in Role._value2member_map_ else Role.DEVELOPER
        agent_id = meta.get("agent_id", "mcp-client")
        tool_name = rpc.params.get("name", "")
        arguments = rpc.params.get("arguments", {})

        inv_resp = await invoke_tool(
            ToolInvocationRequest(
                request_id=str(rpc.id or "rpc-call"),
                agent_id=agent_id,
                role=role,
                tool_name=tool_name,
                arguments=arguments,
            )
        )
        is_error = inv_resp.status != "success"
        payload_text = (
            inv_resp.blocked_reason
            if is_error
            else str(inv_resp.result)
        )
        return {
            "jsonrpc": "2.0",
            "id": rpc.id,
            "result": {
                "content": [{"type": "text", "text": payload_text}],
                isError: is_error,
            },
        }

    return {
        "jsonrpc": "2.0",
        "id": rpc.id,
        "error": {"code": -32601, "message": f"Method not found: {rpc.method}"},
    }
