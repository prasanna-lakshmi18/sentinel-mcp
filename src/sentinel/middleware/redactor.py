import re
from typing import Any

PATTERNS: dict[str, re.Pattern[str]] = {
    "EMAIL": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"),
    "API_KEY": re.compile(r"\b(sk-[a-zA-Z0-9]{20,}|ghp_[a-zA-Z0-9]{36}|AKIA[0-9A-Z]{16})\b"),
    "IPV4": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
}


def redact_payload(data: Any) -> tuple[Any, int]:
    count = 0

    def _walk(node: Any) -> Any:
        nonlocal count
        if isinstance(node, str):
            sanitized = node
            for label, pattern in PATTERNS.items():
                sanitized, n = pattern.subn(f"[REDACTED_{label}]", sanitized)
                count += n
            return sanitized
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_walk(item) for item in node]
        return node

    return _walk(data), count
