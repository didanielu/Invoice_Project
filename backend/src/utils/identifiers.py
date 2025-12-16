import uuid


def prefixed_id(prefix: str) -> str:
    safe_prefix = prefix.strip().upper()
    return f"{safe_prefix}#{uuid.uuid4()}"


def company_id() -> str:
    return prefixed_id("COMPANY")


def user_id() -> str:
    return prefixed_id("USER")
