from collections import defaultdict, deque
import time
import aiosqlite
from src.sentinel.schemas.policy import AuditLogEntry


class RateLimitExceeded(Exception):
    pass


class SlidingWindowRateLimiter:
    def __init__(self, max_requests: int = 30, window_seconds: float = 60.0) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str) -> None:
        now = time.monotonic()
        q = self._hits[key]
        cutoff = now - self.window_seconds
        while q and q[0] <= cutoff:
            q.popleft()
        if len(q) >= self.max_requests:
            raise RateLimitExceeded(
                f"Rate limit exceeded for '{key}' ({self.max_requests}/{self.window_seconds}s)"
            )
        q.append(now)


class AuditStore:
    def __init__(self, db_path: str = "audit.db") -> None:
        self.db_path = db_path

    async def init_db(self) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    request_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    allowed INTEGER NOT NULL,
                    redacted_count INTEGER NOT NULL,
                    latency_ms REAL NOT NULL
                )
                """
            )
            await db.commit()

    async def record(self, entry: AuditLogEntry) -> None:
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                """
                INSERT INTO audit_logs (
                    timestamp, request_id, agent_id, role, tool_name,
                    allowed, redacted_count, latency_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.timestamp.isoformat(),
                    entry.request_id,
                    entry.agent_id,
                    entry.role.value,
                    entry.tool_name,
                    1 if entry.allowed else 0,
                    entry.redacted_count,
                    entry.latency_ms,
                ),
            )
            await db.commit()

