# Sentinel-MCP: Policy-Enforced Model Context Protocol (MCP) Gateway

A security and governance gateway for AI coding and operational agents. `Sentinel-MCP` sits between MCP clients and internal tools (databases, Git repositories) to enforce sliding-window rate limits, role-based access control (RBAC), read-only SQL AST validation, recursive PII/secret redaction, and asynchronous audit persistence.

---

## Architecture & Request Lifecycle

```mermaid
flowchart LR
    Client["MCP Client / Agent"] --> RPC["POST /mcp/rpc\n(JSON-RPC 2.0)"]
    RPC --> RL["Sliding-Window\nRate Limiter"]
    RL --> RBAC["RBAC Policy\nEngine"]
    RBAC --> Guard{"Tool Router &\nSQL AST Guard"}
    Guard -->|"db.read_query"| SQL["sqlglot AST\nRead-Only Check"]
    Guard -->|"git.log"| Git["Scoped Git\nAdapter"]
    SQL --> Redact["Recursive PII &\nSecret Redactor"]
    Git --> Redact
    Redact --> Audit["Async Audit Store\n(aiosqlite)"]
    Audit --> Resp["Sanitized MCP\nTool Response"]

## Setup & Local Run

1. **Create and activate a virtual environment (`cmd.exe`):**
   ```cmd
   python -m venv .venv
   .venv\Scripts\activate.bat
