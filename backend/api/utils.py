"""Small helpers shared by the API routers."""

import re

_TRAILING_NUMBER = re.compile(r"(\d+)$")


def clause_sort_key(clause_id: str | None) -> tuple[int, str]:
    """Order clause ids numerically so CL-1000 sorts after CL-999 (string order would not)."""
    text = str(clause_id or "")
    match = _TRAILING_NUMBER.search(text)
    return (int(match.group(1)) if match else 999999, text)
