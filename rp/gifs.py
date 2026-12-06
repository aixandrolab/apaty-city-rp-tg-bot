import asyncio
import logging

import aiohttp

from config import load_config
from db import add_media, get_action_by_name, get_media

logger = logging.getLogger(__name__)

TENOR_SEARCH_URL = "https://tenor.googleapis.com/v2/search"
TIMEOUT_SECONDS = 10
LIMIT_PER_QUERY = 8
MEDIA_PER_ACTION = 2
LOCALE = "ru_RU"
MEDIA_FILTER = "mp4,tinygif"

SEARCH_QUERIES: dict[str, tuple[str, ...]] = {
    "обнять": ("hug", "warm hug"),
    "снежок": ("snowball fight", "throwing snow"),
    "поцеловать": ("kiss", "cheek kiss"),
    "станцевать": ("happy dance", "dancing together"),
    "дать_пять": ("high five", "fist bump"),
}


def _to_media(item: dict) -> dict | None:
    formats = item.get("media_formats") or {}
    mp4 = formats.get("mp4") or formats.get("tinymp4") or {}
    thumb = formats.get("tinygif") or formats.get("gif") or {}

    url = mp4.get("url")
    thumbnail_url = thumb.get("url")
    if not url or not thumbnail_url:
        return None

    dims = mp4.get("dims") or []
    return {
        "kind": "mp4",
        "url": url,
        "thumbnail_url": thumbnail_url,
        "width": int(dims[0]) if len(dims) > 0 else 0,
        "height": int(dims[1]) if len(dims) > 1 else 0,
        "duration": int(round(mp4.get("duration") or 0)),
    }


async def _search(
    session: aiohttp.ClientSession,
    query: str,
    api_key: str,
) -> list[dict]:
    params = {
        "q": query,
        "key": api_key,
        "limit": str(LIMIT_PER_QUERY),
        "media_filter": MEDIA_FILTER,
        "contentfilter": "high",
        "locale": LOCALE,
    }
    async with session.get(TENOR_SEARCH_URL, params=params) as response:
        if response.status != 200:
            body = await response.text()
            logger.warning(
                "tenor search failed for %r: HTTP %s %s",
                query,
                response.status,
                body[:200],
            )
            return []
        payload = await response.json(content_type=None)
    results = payload.get("results") or []
    return results if isinstance(results, list) else []


async def preload_gifs(force: bool = False) -> int:
    api_key = load_config().tenor_api_key
    if not api_key:
        raise RuntimeError("TENOR_API_KEY is not set")

    added_total = 0
    timeout = aiohttp.ClientTimeout(total=TIMEOUT_SECONDS)

    async with aiohttp.ClientSession(timeout=timeout) as session:
        for action_name, queries in SEARCH_QUERIES.items():
            action = get_action_by_name(action_name)
            if not action:
                logger.warning("action %r not found, skipped", action_name)
                continue
            if not force and len(get_media(action.id)) >= MEDIA_PER_ACTION:
                continue

            added = 0
            for query in queries:
                if added >= MEDIA_PER_ACTION:
                    break
                for item in await _search(session, query, api_key):
                    if added >= MEDIA_PER_ACTION:
                        break
                    media = _to_media(item)
                    if not media:
                        continue
                    if add_media(
                        action_id=action.id,
                        url=media["url"],
                        thumbnail_url=media["thumbnail_url"],
                        width=media["width"],
                        height=media["height"],
                        duration=media["duration"],
                        kind=media["kind"],
                    ):
                        added += 1

            added_total += added
            logger.info("action %r: %s media stored", action_name, added)

    return added_total


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    added = asyncio.run(preload_gifs())
    print(f"media rows added: {added}")


if __name__ == "__main__":
    main()
