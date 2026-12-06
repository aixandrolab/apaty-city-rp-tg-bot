import re
from dataclasses import dataclass

_WHITESPACE = re.compile(r"\s+")
_NBSP = ("\u00a0", "\u202f", "\u2009")


@dataclass(frozen=True)
class ParsedQuery:
    action_name: str | None
    target_text: str | None

    @property
    def is_empty(self) -> bool:
        return self.action_name is None


def _normalize(text: str) -> str:
    for space in _NBSP:
        text = text.replace(space, " ")
    return _WHITESPACE.sub(" ", text).strip()


def _strip_preposition(text: str) -> str:
    for prep in ("в ", "во "):
        if text.lower().startswith(prep):
            return text[len(prep):].strip()
    return text


def parse_query(
    text: str,
    action_variants: list[tuple[str, str]],
) -> ParsedQuery:
    original = _normalize(text)
    if not original:
        return ParsedQuery(None, None)

    q_lower = original.lower()

    for action_name, display_name in action_variants:
        for variant in (
            _normalize(display_name).lower(),
            _normalize(action_name).lower(),
        ):
            if not variant:
                continue
            if q_lower == variant:
                return ParsedQuery(action_name, None)
            if q_lower.startswith(variant + " "):
                rest = original[len(variant):].strip()
                rest = _strip_preposition(rest)
                if rest and rest.strip("@").strip():
                    return ParsedQuery(action_name, rest)
                return ParsedQuery(action_name, None)

    return ParsedQuery(None, None)
