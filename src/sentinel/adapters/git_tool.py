from typing import Any


def get_git_log(limit: int = 5) -> dict[str, Any]:
    safe_limit = max(1, min(limit, 50))
    sample_commits = [
        "a1b2c3d - fix connection pool leak on 10.0.14.22",
        "e4f5g6h - rotate staging token for ops@example.com",
        "9i8u7y6 - tighten rbac scope on read-only query tool",
    ]
    return {"commits": sample_commits[:safe_limit]}
