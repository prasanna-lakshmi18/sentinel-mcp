import time
from fastapi import FastAPI, HTTPException
from src.sentinel.middleware.rbac import RBACError, authorize_tool
from src.sentinel.middleware.redactor import redact_payload
from src.sentinel.schemas.policy import ToolInvocationRequest, ToolInvocationResponse

app = FastAPI(title="Sentinel-MCP Gateway", version="0.1.0")


def execute_mock_tool(tool_name: str, arguments: dict) -> dict:
    if tool_name == "db.read_query":
        return {
            "rows": [
                {"id": 1, "email": "alice@example.com", "token": "sk-proj1234567890abcdefghij"}
            ]
        }
    if tool_name == "git.log":
        return {"commits": ["a1b2c3d - fix connection pool leak on 10.0.14.22"]}
    return {"output": f"Executed {tool_name} with {arguments}"}


@app.post("/mcp/invoke", response_model=ToolInvocationResponse)
async def invoke_tool(req: ToolInvocationRequest) -> ToolInvocationResponse:
    start = time.perf_counter()
    try:
        authorize_tool(req.role, req.tool_name)
    except RBACError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    raw_result = execute_mock_tool(req.tool_name, req.arguments)
    clean_result, redacted_count = redact_payload(raw_result)
    _ = (time.perf_counter() - start) * 1000

    return ToolInvocationResponse(
        request_id=req.request_id,
        status="success",
        result=clean_result,
        redacted_fields=redacted_count,
    )
