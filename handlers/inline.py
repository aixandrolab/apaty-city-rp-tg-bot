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


def _instant_result(
    action,
    author_name: str,
) -> InlineQueryResultArticle | InlineQueryResultMpeg4Gif | InlineQueryResultGif:
    text = _render(action, author_name)
    media = _pick_media(action)
    if media:
        return _media_result(action, media, text)
    return InlineQueryResultArticle(
        id=f"instant:{action.id}:{uuid4()}",
        title=f"{action.emoji} {action.display_name}",
        description="Мгновенно, без подтверждения",
        input_message_content=InputTextMessageContent(
            message_text=text, parse_mode="HTML"
        ),
    )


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


def _pick_media(action):
    media = get_media(action.id)
    return random.choice(media) if media else None


def _media_result(
    action,
    media,
    text: str,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> InlineQueryResultMpeg4Gif | InlineQueryResultGif:
    caption = fit_caption(text)
    thumbnail_url = media.thumbnail_url or media.url

    if media.kind == "gif":
        return InlineQueryResultGif(
            id=f"media:{action.id}:{uuid4()}",
            gif_url=media.url,
            thumbnail_url=thumbnail_url,
            gif_width=media.width or None,
            gif_height=media.height or None,
            gif_duration=media.duration or None,
            title=f"{action.emoji} {action.display_name}",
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
        title=f"{action.emoji} {action.display_name}",
        caption=caption,
        parse_mode="HTML",
        reply_markup=reply_markup,
    )


def _pending_result(
    action,
    author_id: int,
    author_name: str,
) -> InlineQueryResultArticle | InlineQueryResultMpeg4Gif | InlineQueryResultGif:
    media = _pick_media(action)
    pending_id = create_pending(
        action_id=action.id,
        author_id=author_id,
        author_name=author_name,
        target_username=None,
        media_url=media.url if media else None,
    )

    text = (
        f"{action.emoji} <b>{author_name}</b> готов(а): "
        f"<b>{action.display_name}</b>!\n\n"
        f"<i>Кто примет вызов?</i>"
    )

    if media:
        return _media_result(
            action, media, text, _accept_keyboard(pending_id)
        )

    return InlineQueryResultArticle(
        id=f"pending:{action.id}:{uuid4()}",
        title=f"{action.emoji} {action.display_name}",
        description="Нажми «Принять», чтобы стать целью",
        input_message_content=InputTextMessageContent(
            message_text=text, parse_mode="HTML"
        ),
        reply_markup=_accept_keyboard(pending_id),
    )


def _executed_result(
    action,
    author_name: str,
    target_text: str,
) -> InlineQueryResultArticle | InlineQueryResultMpeg4Gif | InlineQueryResultGif:
    target = _normalize_target(target_text)
    text = _render(action, author_name, target)
    media = _pick_media(action)
    if media:
        return _media_result(action, media, text)

    return InlineQueryResultArticle(
        id=f"exec:{action.id}:{uuid4()}",
        title=f"{action.emoji} {action.display_name} → {target}",
        description=f"Мгновенно: {action.verb}",
        input_message_content=InputTextMessageContent(
            message_text=text,
            parse_mode="HTML",
        ),
    )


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
    results = [
        _instant_result(action, user.first_name)
        if not action.requires_accept
        else _pending_result(action, user.id, user.first_name)
        for action in chunk
    ]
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
        result = _instant_result(action, user.first_name)
    elif parsed.target_text:
        result = _executed_result(
            action, user.first_name, parsed.target_text
        )
    else:
        result = _pending_result(action, user.id, user.first_name)

    await inline_query.answer(
        results=[result],
        cache_time=0,
        is_personal=True,
    )
