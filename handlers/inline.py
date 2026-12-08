import html
import random
from uuid import uuid4

from aiogram import Router, types
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InlineQueryResultGif,
    InlineQueryResultMpeg4Gif,
    InputTextMessageContent,
)

from config import load_config
from db import create_pending, get_all_actions, get_media, get_texts
from rp.captions import fit_caption
from rp.parser import parse_query

router = Router(name="inline_router")

PAGE_SIZE = 40

MODE_ARTICLE = "article"
MODE_MEDIA = "media"
MODE_BOTH = "both"
MODES = (MODE_ARTICLE, MODE_MEDIA, MODE_BOTH)


def _mode() -> str:
    mode = load_config().inline_media_mode
    return mode if mode in MODES else MODE_BOTH


def _channel_url() -> str:
    return load_config().channel_url


def _render(action, author_name: str, target: str = "") -> str:
    texts = get_texts(action.id, "success")
    author = html.escape(author_name)
    safe_target = html.escape(target)

    if texts:
        return random.choice(texts).format(
            author=author,
            target=safe_target,
            channel=_channel_url(),
        )

    if safe_target:
        return (
            f"{action.emoji} <b>{author}</b> {action.verb} "
            f"в <b>{safe_target}</b>!"
        )
    return f"{action.emoji} <b>{author}</b> {action.verb}"


def _pick_media(action):
    media = get_media(action.id)
    return random.choice(media) if media else None


def _accept_keyboard(pending_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Принять", callback_data=f"accept|{pending_id}",
        ),
        InlineKeyboardButton(
            text="❌ Отклонить", callback_data=f"decline|{pending_id}",
        ),
    ]])


def _normalize_target(target: str) -> str:
    target = target.strip()
    if target.startswith("@"):
        return target
    if target and all(c.isascii() and (c.isalnum() or c == "_") for c in target):
        return f"@{target}"
    return target


def _article_result(
    result_id: str,
    action,
    title: str,
    description: str,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    media=None,
) -> InlineQueryResultArticle:
    params = {}
    if media:
        params["thumbnail_url"] = media.thumbnail_url or media.url
        params["thumbnail_width"] = media.width or None
        params["thumbnail_height"] = media.height or None

    return InlineQueryResultArticle(
        id=result_id,
        title=title,
        description=description,
        input_message_content=InputTextMessageContent(
            message_text=text, parse_mode="HTML"
        ),
        reply_markup=reply_markup,
        **params,
    )


def _media_result(
    action,
    media,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
    title: str | None = None,
) -> InlineQueryResultMpeg4Gif | InlineQueryResultGif:
    caption = fit_caption(text)
    thumbnail_url = media.thumbnail_url or media.url
    resolved_title = title or f"{action.emoji} {action.display_name}"

    if media.kind == "gif":
        return InlineQueryResultGif(
            id=f"media:{action.id}:{uuid4()}",
            gif_url=media.url,
            thumbnail_url=thumbnail_url,
            gif_width=media.width or None,
            gif_height=media.height or None,
            gif_duration=media.duration or None,
            title=resolved_title,
            caption=caption,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )

    return InlineQueryResultMpeg4Gif(
        id=f"media:{action.id}:{uuid4()}",
        mpeg4_url=media.url,
        thumbnail_url=thumbnail_url,
        mpeg4_width=media.width or None,
        mpeg4_height=media.height or None,
        mpeg4_duration=media.duration or None,
        title=resolved_title,
        caption=caption,
        parse_mode="HTML",
        reply_markup=reply_markup,
    )


def _pending_text(action, author_name: str) -> str:
    return (
        f"{action.emoji} <b>{author_name}</b> готов(а): "
        f"<b>{action.display_name}</b>!\n\n"
        f"<i>Кто примет вызов?</i>"
    )


def _pending_article(
    action,
    author_id: int,
    author_name: str,
    media,
) -> InlineQueryResultArticle:
    pending_id = create_pending(
        action_id=action.id,
        author_id=author_id,
        author_name=author_name,
        target_username=None,
    )
    return _article_result(
        f"pending:{action.id}:{uuid4()}",
        action,
        f"{action.emoji} {action.display_name}",
        "Нажми «Принять», чтобы стать целью",
        _pending_text(action, author_name),
        _accept_keyboard(pending_id),
        media,
    )


def _pending_media(
    action,
    author_id: int,
    author_name: str,
    media,
    title: str,
) -> InlineQueryResultMpeg4Gif | InlineQueryResultGif:
    pending_id = create_pending(
        action_id=action.id,
        author_id=author_id,
        author_name=author_name,
        target_username=None,
        media_url=media.url,
    )
    return _media_result(
        action,
        media,
        _pending_text(action, author_name),
        _accept_keyboard(pending_id),
        title,
    )


def _pending_results(action, author_id: int, author_name: str) -> list:
    mode = _mode()
    media = _pick_media(action)
    thumb = media if mode == MODE_ARTICLE else None
    results = []

    if mode in (MODE_ARTICLE, MODE_BOTH):
        results.append(
            _pending_article(action, author_id, author_name, thumb)
        )
    if media and mode in (MODE_MEDIA, MODE_BOTH):
        title = f"{action.emoji} {action.display_name}"
        if mode == MODE_BOTH:
            title = f"{title} с гифкой"
        results.append(
            _pending_media(action, author_id, author_name, media, title)
        )
    return results


def _instant_results(action, author_name: str) -> list:
    mode = _mode()
    media = _pick_media(action)
    thumb = media if mode == MODE_ARTICLE else None
    text = _render(action, author_name)
    results = []

    if mode in (MODE_ARTICLE, MODE_BOTH):
        results.append(
            _article_result(
                f"instant:{action.id}:{uuid4()}",
                action,
                f"{action.emoji} {action.display_name}",
                "Мгновенно, без подтверждения",
                text,
                None,
                thumb,
            )
        )
    if media and mode in (MODE_MEDIA, MODE_BOTH):
        title = f"{action.emoji} {action.display_name}"
        if mode == MODE_BOTH:
            title = f"{title} с гифкой"
        results.append(_media_result(action, media, text, None, title))
    return results


def _executed_results(
    action,
    author_name: str,
    target_text: str,
) -> list:
    mode = _mode()
    target = _normalize_target(target_text)
    text = _render(action, author_name, target)
    media = _pick_media(action)
    thumb = media if mode == MODE_ARTICLE else None
    title = f"{action.emoji} {action.display_name} → {target}"
    results = []

    if mode in (MODE_ARTICLE, MODE_BOTH):
        results.append(
            _article_result(
                f"exec:{action.id}:{uuid4()}",
                action,
                title,
                f"Мгновенно: {action.verb}",
                text,
                None,
                thumb,
            )
        )
    if media and mode in (MODE_MEDIA, MODE_BOTH):
        results.append(
            _media_result(
                action,
                media,
                text,
                None,
                f"{title} с гифкой" if mode == MODE_BOTH else title,
            )
        )
    return results


def _page_result(action, user: types.User):
    mode = _mode()
    media = _pick_media(action)
    use_media = bool(media) and mode == MODE_MEDIA

    if not action.requires_accept:
        text = _render(action, user.first_name)
        description = (
            "Мгновенно: действие для одного"
            if action.is_solo
            else "Мгновенно, без подтверждения"
        )
        if use_media:
            return _media_result(action, media, text)
        return _article_result(
            f"instant:{action.id}:{uuid4()}",
            action,
            f"{action.emoji} {action.display_name}",
            description,
            text,
            None,
            media,
        )

    if use_media:
        return _pending_media(
            action, user.id, user.first_name, media,
            f"{action.emoji} {action.display_name}",
        )
    return _pending_article(action, user.id, user.first_name, media)


async def _send_action_page(
    inline_query: types.InlineQuery,
    user: types.User,
    offset_raw: str,
    all_actions: list,
) -> None:
    try:
        offset = int(offset_raw or "0")
    except ValueError:
        offset = 0

    chunk = all_actions[offset: offset + PAGE_SIZE]
    results = [_page_result(action, user) for action in chunk]
    next_offset = (
        str(offset + PAGE_SIZE)
        if offset + PAGE_SIZE < len(all_actions)
        else ""
    )
    await inline_query.answer(
        results=results,
        cache_time=0,
        is_personal=True,
        next_offset=next_offset,
    )


@router.inline_query()
async def inline_rp_handler(inline_query: types.InlineQuery) -> None:
    user = inline_query.from_user
    all_actions = get_all_actions()

    variants = sorted(
        [(a.name, a.display_name) for a in all_actions],
        key=lambda v: len(v[1]),
        reverse=True,
    )
    parsed = parse_query(inline_query.query, variants)

    if parsed.is_empty:
        await _send_action_page(
            inline_query, user, inline_query.offset, all_actions
        )
        return

    action = next(
        (a for a in all_actions if a.name == parsed.action_name),
        None,
    )
    if not action:
        await _send_action_page(
            inline_query, user, inline_query.offset, all_actions
        )
        return

    if not action.requires_accept:
        results = _instant_results(action, user.first_name)
    elif action.is_solo and parsed.target_text:
        results = _instant_results(action, user.first_name)
    elif parsed.target_text:
        results = _executed_results(
            action, user.first_name, parsed.target_text
        )
    else:
        results = _pending_results(action, user.id, user.first_name)

    await inline_query.answer(
        results=results,
        cache_time=0,
        is_personal=True,
    )
