from uuid import uuid4

from aiogram import Router, types
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQueryResultArticle,
    InputTextMessageContent,
)

from db import create_pending, get_action_by_name, get_all_actions
from rp.parser import parse_query

router = Router(name="inline_router")

PAGE_SIZE = 40


def _keyboard(pending_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(
            text="✅ Принять", callback_data=f"accept|{pending_id}",
        ),
        InlineKeyboardButton(
            text="❌ Отклонить", callback_data=f"decline|{pending_id}",
        ),
    ]])


def _result(
    action,
    author_id: int,
    author_name: str,
    target: str | None,
) -> InlineQueryResultArticle:
    pending_id = create_pending(
        action_id=action.id,
        author_id=author_id,
        author_name=author_name,
        target_username=target,
    )

    if target:
        text = (
            f"{action.emoji} <b>{author_name}</b> целится: "
            f"<b>{action.display_name}</b> → <b>@{target}</b>!\n\n"
            f"<i>@{target}</i>, принимаешь вызов?"
        )
        title = f"{action.emoji} {action.display_name} → @{target}"
        desc = f"Только @{target} может принять"
    else:
        text = (
            f"{action.emoji} <b>{author_name}</b> готов(а): "
            f"<b>{action.display_name}</b>!\n\n"
            f"<i>Кто примет вызов?</i>"
        )
        title = f"{action.emoji} {action.display_name}"
        desc = "Нажми «Принять», чтобы стать целью"

    return InlineQueryResultArticle(
        id=f"{action.id}:{uuid4()}",
        title=title,
        description=desc,
        input_message_content=InputTextMessageContent(
            message_text=text, parse_mode="HTML"
        ),
        reply_markup=_keyboard(pending_id),
    )


async def _send_action_page(
    inline_query: types.InlineQuery,
    user: types.User,
    offset_raw: str,
) -> None:
    all_actions = get_all_actions()

    try:
        offset = int(offset_raw or "0")
    except ValueError:
        offset = 0

    chunk = all_actions[offset: offset + PAGE_SIZE]
    results: list[InlineQueryResultArticle] = [
        _result(action, user.id, user.first_name, None)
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
    parsed = parse_query(inline_query.query)

    if parsed.is_empty:
        await _send_action_page(
            inline_query, user, inline_query.offset
        )
        return

    action = get_action_by_name(parsed.action_name)
    if not action:
        await _send_action_page(
            inline_query, user, inline_query.offset
        )
        return

    target = parsed.target_username
    if target and (user.username or "").lower() == target.lower():
        target = None

    result = _result(action, user.id, user.first_name, target)

    await inline_query.answer(
        results=[result],
        cache_time=0,
        is_personal=True,
    )
