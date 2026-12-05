from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedQuery:
    action_name: str | None
    target_text: str | None

    @property
    def is_empty(self) -> bool:
        return self.action_name is None


def _strip_preposition(text: str) -> str:
    for prep in ("в ", "во "):
        if text.lower().startswith(prep):
            return text[len(prep):].strip()
    return text


def parse_query(
    text: str,
    action_variants: list[tuple[str, str]],
) -> ParsedQuery:
    if not text or not text.strip():
        return ParsedQuery(None, None)

    original = text.strip()
    q_lower = original.lower()

    for action_name, display_name in action_variants:
        for variant in (display_name.lower(), action_name.lower()):
            if q_lower == variant:
                return ParsedQuery(action_name, None)
            if q_lower.startswith(variant + " "):
                rest = original[len(variant):].strip()
                rest = _strip_preposition(rest)
                if rest and rest.strip("@").strip():
                    return ParsedQuery(action_name, rest)
                return ParsedQuery(action_name, None)

    return ParsedQuery(None, None)
