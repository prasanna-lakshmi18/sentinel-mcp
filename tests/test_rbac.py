# tests/test_redactor.py
from src.sentinel.middleware.redactor import redact_payload


def test_recursive_redaction():
    payload = {
        "user": "contact dev@company.io",
        "nested": ["ip 192.168.1.10", {"secret": "ghp_123456789012345678901234567890123456"}],
    }
    cleaned, count = redact_payload(payload)
    assert count == 3
    assert cleaned["user"] == "contact [REDACTED_EMAIL]"
    assert cleaned["nested"][0] == "ip [REDACTED_IPV4]"
    assert cleaned["nested"][1]["secret"] == "[REDACTED_API_KEY]"
