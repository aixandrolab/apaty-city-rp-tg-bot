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
            f"<b>{action.name}</b> → <b>@{target}</b>!\n\n"
            f"<i>@{target}</i>, принимаешь вызов?"
        )
        title = f"{action.emoji} {action.name} → @{target}"
        desc = f"Только @{target} может принять"
    else:
        text = (
            f"{action.emoji} <b>{author_name}</b> готов(а): "
            f"<b>{action.name}</b>!\n\n"
            f"<i>Кто примет вызов?</i>"
        )
        title = f"{action.emoji} {action.name}"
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


@router.inline_query()
async def inline_rp_handler(inline_query: types.InlineQuery) -> None:
    user = inline_query.from_user
    parsed = parse_query(inline_query.query)
    results: list[InlineQueryResultArticle] = []

    if parsed.is_empty:
        for action in get_all_actions():
            results.append(_result(action, user.id, user.first_name, None))
        return await inline_query.answer(
            results=results, cache_time=0, is_personal=True,
        )

    action = get_action_by_name(parsed.action_name)
    if not action:
        for a in get_all_actions():
            results.append(_result(a, user.id, user.first_name, None))
        return await inline_query.answer(
            results=results, cache_time=0, is_personal=True,
        )

    target = parsed.target_username
    if target and (user.username or "").lower() == target.lower():
        target = None
    results.append(_result(action, user.id, user.first_name, target))

    await inline_query.answer(
        results=results, cache_time=0, is_personal=True,
    )
