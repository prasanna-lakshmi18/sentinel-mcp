from typing import Any
import sqlglot
from sqlglot import exp


class UnsafeQueryError(Exception):
    pass


FORBIDDEN_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Alter,
    exp.Create,
    exp.TruncateTable,
    exp.Command,
)


def validate_readonly_sql(sql: str, dialect: str = "postgres") -> str:
    statements = sqlglot.parse(sql, read=dialect)
    if not statements or any(stmt is None for stmt in statements):
        raise UnsafeQueryError("Invalid or empty SQL query")
    if len(statements) > 1:
        raise UnsafeQueryError("Multi-statement queries are not permitted")

    stmt = statements[0]
    for forbidden in FORBIDDEN_EXPRESSIONS:
        if stmt.find(forbidden) is not None:
            raise UnsafeQueryError(f"Forbidden SQL operation detected: {forbidden.__name__}")

    if not isinstance(stmt, (exp.Select, exp.Union)):
        raise UnsafeQueryError("Only SELECT queries are permitted on read-only tool")

    return stmt.sql(dialect=dialect)


def run_readonly_query(sql: str, dialect: str = "postgres") -> dict[str, Any]:
    safe_sql = validate_readonly_sql(sql, dialect=dialect)
    return {
        "query": safe_sql,
        "rows": [
            {"id": 101, "email": "ops@example.com", "api_key": "sk-test1234567890abcdefghij"}
        ],
    }
