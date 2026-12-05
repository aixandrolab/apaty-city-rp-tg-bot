import re
from dataclasses import dataclass

QUERY_PATTERN = re.compile(r"^\s*([^\s@].*?)(?:\s+@(\w{3,32}))?\s*$")
SPACES = re.compile(r"\s+")


def _normalize(name: str) -> str:
    return SPACES.sub("_", name.strip().lower())


@dataclass(frozen=True)
class ParsedQuery:
    action_name: str | None
    target_username: str | None

    @property
    def is_empty(self) -> bool:
        return self.action_name is None


def parse_query(text: str) -> ParsedQuery:
    if not text or not text.strip():
        return ParsedQuery(None, None)
    match = QUERY_PATTERN.match(text)
    if not match:
        return ParsedQuery(None, None)
    return ParsedQuery(
        action_name=_normalize(match.group(1)),
        target_username=match.group(2),
    )
