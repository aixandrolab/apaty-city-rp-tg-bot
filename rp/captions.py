CAPTION_LIMIT = 1024


def fit_caption(text: str) -> str:
    if len(text) <= CAPTION_LIMIT:
        return text
    cut = text[: CAPTION_LIMIT - 1]
    while cut.rfind("<") > cut.rfind(">"):
        cut = cut[: cut.rfind("<")]
    return f"{cut}…"
