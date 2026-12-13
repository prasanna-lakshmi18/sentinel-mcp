from src.sentinel.schemas.policy import Role

ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.ADMIN: {"*"},
    Role.DEVELOPER: {"git.diff", "git.log", "db.read_query"},
    Role.VIEWER: {"git.log"},
}


class RBACError(Exception):
    pass


def authorize_tool(role: Role, tool_name: str) -> None:
    allowed_tools = ROLE_PERMISSIONS.get(role, set())
    if "*" in allowed_tools or tool_name in allowed_tools:
        return
    raise RBACError(f"Role '{role.value}' is not authorized to invoke '{tool_name}'")
