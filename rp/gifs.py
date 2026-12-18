import argparse
import asyncio
import logging

import aiohttp

from config import load_config
from db import (
    add_media,
    delete_media,
    get_action_by_name,
    get_media,
    load_gif_links,
    media_from_link,
)

logger = logging.getLogger(__name__)

TENOR_SEARCH_URL = "https://tenor.googleapis.com/v2/search"
GIPHY_SEARCH_URL = "https://api.giphy.com/v1/gifs/search"
TIMEOUT_SECONDS = 10
LIMIT_PER_QUERY = 8
MEDIA_PER_ACTION = 2
LOCALE = "ru_RU"
MEDIA_FILTER = "mp4,tinygif"
GIPHY_RATING = "pg-13"

SEARCH_QUERIES: dict[str, tuple[str, ...]] = {
    "снежок": ("snowball fight", "throwing snow"),
    "обнять": ("hug", "warm hug"),
    "поцеловать": ("kiss", "cheek kiss"),
    "погладить": ("head pat", "petting head"),
    "приобнять": ("side hug", "shoulder hug"),
    "укусить": ("playful bite", "bite arm"),
    "ударить": ("punch", "playful punch"),
    "пнуть": ("kick", "playful kick"),
    "пощекотать": ("tickle", "tickling"),
    "покормить": ("feeding", "spoon feed"),
    "подарить_цветы": ("giving flowers", "bouquet flowers"),
    "спеть": ("singing", "microphone sing"),
    "станцевать": ("happy dance", "dancing together"),
    "подмигнуть": ("wink", "winking eye"),
    "пожать_руку": ("handshake", "shaking hands"),
    "похвалить": ("thumbs up", "praise"),
    "наградить": ("award medal", "giving medal"),
    "толкнуть": ("push", "shove"),
    "облить_водой": ("water splash", "splash water"),
    "обрызгать": ("water spray", "squirt water"),
    "щелкнуть": ("flick forehead", "flick nose"),
    "пощечина": ("slap", "slap face"),
    "взять_за_руку": ("holding hands", "hand holding"),
    "укрыть_пледом": ("blanket", "cozy blanket"),
    "успокоить": ("calm down", "comforting"),
    "флиртовать": ("flirting", "wink flirt"),
    "признаться": ("love confession", "i love you"),
    "комплимент": ("compliment", "blush smile"),
    "анекдот": ("laughing", "joke laugh"),
    "фокус": ("magic trick", "magician"),
    "напугать": ("scare", "boo scared"),
    "торт": ("cake in face", "pie in face"),
    "угостить_кофе": ("coffee", "coffee cup"),
    "подарок": ("gift", "present gift"),
    "взъерошить": ("messy hair", "hair ruffl"),
    "подбодрить": ("cheer up", "you can do it"),
    "дать_пять": ("high five", "fist bump"),
    "помахать": ("waving", "wave hello"),
    "погулять": ("walking together", "walk in park"),
    "посидеть_рядом": ("sitting together", "sitting side by side"),
    "поиграть": ("playing games", "video game play"),
    "посмеяться": ("laughing together", "lol laugh"),
    "поддержать": ("support hug", "you got this"),
    "дать_совет": ("giving advice", "advice talking"),
    "рассказать_историю": ("storytelling", "telling story"),
    "поделиться_секретом": ("whisper secret", "telling secret"),
    "помочь": ("helping hand", "helping"),
    "подвезти": ("driving car", "road trip drive"),
    "дать_списать": ("copy homework", "homework copy"),
    "подарить_улыбку": ("smile", "sweet smile"),
    "погладить_по_спине": ("back rub", "pat back"),
    "обнять_крепко": ("tight hug", "bear hug"),
    "угостить_чаем": ("tea", "cup of tea"),
    "чаепитие": ("tea party", "tea time"),
    "угостить_пиццей": ("pizza", "pizza slice"),
    "угостить_мороженым": ("ice cream", "eating ice cream"),
    "угостить_шоколадом": ("chocolate", "chocolate bar"),
    "угостить_супом": ("soup", "hot soup"),
    "угостить_блинами": ("pancakes", "stack of pancakes"),
    "угостить_печеньем": ("cookies", "cookie eating"),
    "угостить_соком": ("juice", "orange juice"),
    "угостить_кефиром": ("milk glass", "drinking milk"),
    "приготовить_ужин": ("cooking dinner", "cooking kitchen"),
    "поделиться_наушниками": ("headphones", "sharing earbuds"),
    "подержать_зонт": ("umbrella", "holding umbrella"),
    "дать_куртку": ("jacket", "putting on jacket"),
    "сделать_фото": ("selfie", "taking photo"),
    "посмотреть_на_звёзды": ("stargazing", "looking at stars"),
    "рассказать_стих": ("poetry", "reciting poem"),
    "спрятать": ("peekaboo", "hiding"),
    "поздравить": ("congratulations", "confetti celebration"),
    "пожужжать_на_ухо": ("whispering ear", "whisper"),
    "открыть_окно": ("open window", "window breeze"),
    "открыть_окно_для": ("open window", "window breeze"),
    "проветрить_комнату": ("fresh air window", "curtain wind"),
    "включить_музыку": ("listening music", "headphones music"),
    "выключить_свет": ("light switch", "turn off light"),
    "посидеть_на_подоконнике": ("window sill", "sitting by window"),
    "хлопнуть_дверью": ("slamming door", "angry door"),
    "выругаться": ("angry talking", "frustrated shouting"),
    "выдохнуть": ("deep breath", "relax breathing"),
    "закатить_глаза": ("eye roll", "rolling eyes"),
    "уставиться_в_стену": ("staring blankly", "blank stare"),
    "лечить": ("first aid", "bandage wound"),
    "пожалеть": ("comforting hug", "console crying"),
    "убаюкать": ("lullaby sleep", "putting to bed"),
    "принести_воды": ("glass of water", "drinking water"),
    "поправить_одеяло": ("tucking in blanket", "blanket sleep"),
    "измерить_температуру": ("thermometer", "sick thermometer"),
}


def _mapped(
    url: str,
    thumbnail_url: str = "",
    width: int = 0,
    height: int = 0,
    duration: int = 0,
) -> dict | None:
    return media_from_link({
        "url": url,
        "thumbnail_url": thumbnail_url,
        "width": width,
        "height": height,
        "duration": duration,
    })


def _tenor_media(item: dict) -> dict | None:
    formats = item.get("media_formats") or {}
    mp4 = formats.get("mp4") or formats.get("tinymp4") or {}
    thumb = formats.get("tinygif") or formats.get("gif") or {}
    dims = mp4.get("dims") or []

    return _mapped(
        str(mp4.get("url") or ""),
        str(thumb.get("url") or ""),
        int(dims[0]) if len(dims) > 0 else 0,
        int(dims[1]) if len(dims) > 1 else 0,
        int(round(mp4.get("duration") or 0)),
    )


def _giphy_media(item: dict) -> dict | None:
    images = item.get("images") or {}
    original = images.get("original") or {}
    mp4 = original.get("mp4") or (images.get("original_mp4") or {}).get("mp4")
    preview = images.get("preview_gif") or images.get("fixed_width") or {}

    return _mapped(
        str(mp4 or original.get("url") or ""),
        str(preview.get("url") or ""),
        int(original.get("width") or 0),
        int(original.get("height") or 0),
    )


def _provider() -> tuple[str, str] | None:
    config = load_config()
    if config.giphy_api_key:
        return "giphy", config.giphy_api_key
    if config.tenor_api_key:
        return "tenor", config.tenor_api_key
    return None


async def _search(
    session: aiohttp.ClientSession,
    provider: str,
    query: str,
    api_key: str,
) -> list[dict]:
    if provider == "giphy":
        url = GIPHY_SEARCH_URL
        params = {
            "api_key": api_key,
            "q": query,
            "limit": str(LIMIT_PER_QUERY),
            "rating": GIPHY_RATING,
        }
    else:
        url = TENOR_SEARCH_URL
        params = {
            "key": api_key,
            "q": query,
            "limit": str(LIMIT_PER_QUERY),
            "media_filter": MEDIA_FILTER,
            "contentfilter": "high",
            "locale": LOCALE,
        }

    async with session.get(url, params=params) as response:
        if response.status != 200:
            body = await response.text()
            logger.warning(
                "%s search failed for %r: HTTP %s %s",
                provider,
                query,
                response.status,
                body[:200],
            )
            return []
        payload = await response.json(content_type=None)

    if not isinstance(payload, dict):
        return []
    results = payload.get("data") if provider == "giphy" else payload.get("results")
    return results if isinstance(results, list) else []


def _store(action, media: dict) -> bool:
    return add_media(
        action_id=action.id,
        url=media["url"],
        thumbnail_url=media["thumbnail_url"],
        width=media["width"],
        height=media["height"],
        duration=media["duration"],
        kind=media["kind"],
    )


async def preload_gifs(force: bool = False) -> int:
    manual = load_gif_links()
    provider = _provider()

    if provider is None and not any(manual.values()):
        raise RuntimeError(
            "no media source: set GIPHY_API_KEY or TENOR_API_KEY, "
            "or fill gif_links.json"
        )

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
            if force:
                delete_media(action.id)

            added = 0
            for entry in manual.get(action_name) or []:
                if added >= MEDIA_PER_ACTION:
                    break
                media = media_from_link(entry)
                if media and _store(action, media):
                    added += 1

            if provider and added < MEDIA_PER_ACTION:
                provider_name, api_key = provider
                mapper = (
                    _giphy_media if provider_name == "giphy" else _tenor_media
                )
                for query in queries:
                    if added >= MEDIA_PER_ACTION:
                        break
                    for item in await _search(
                        session, provider_name, query, api_key
                    ):
                        if added >= MEDIA_PER_ACTION:
                            break
                        media = mapper(item)
                        if media and _store(action, media):
                            added += 1

            added_total += added
            logger.info("action %r: %s media stored", action_name, added)

    return added_total


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Preload action media from manual links or a provider"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace media that is already stored for an action",
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO)
    added = asyncio.run(preload_gifs(force=args.force))
    print(f"media rows added: {added}")


if __name__ == "__main__":
    main()
