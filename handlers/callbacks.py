import html
import random

from aiogram import Bot, Router, types

from config import load_config
from db import (
    delete_pending,
    get_action_by_id,
    get_pending,
    get_texts,
)
from rp.captions import fit_caption

router = Router(name="callbacks_router")


def _format(template: str, author: str, target: str) -> str:
    return template.format(
        author=html.escape(author),
        target=html.escape(target),
        channel=load_config().channel_url,
    )


def _fallback(action, kind: str) -> str:
    if kind == "success":
        return (
            f"{action.emoji} <b>{{author}}</b> "
            f"{action.verb} с <b>{{target}}</b>!"
        )
    return (
        f"❌ <b>{{author}}</b> не смог(ла) выполнить "
        f"действие с <b>{{target}}</b>."
    )


def _pick_template(action, kind: str) -> str:
    if kind == "success":
        funny = get_texts(action.id, "funny")
        if funny and random.random() < 0.3:
            return random.choice(funny)
    pool = get_texts(action.id, kind)
    if pool:
        return random.choice(pool)
    return _fallback(action, kind)


async def _resolve(
    callback: types.CallbackQuery,
    bot: Bot,
    kind: str,
) -> None:
    try:
        pending_id = int(callback.data.split("|", 1)[1])
    except (ValueError, IndexError):
        await callback.answer("Ошибка", show_alert=True)
        return

    pending = get_pending(pending_id)
    if not pending:
        await callback.answer("Действие устарело", show_alert=True)
        return

    user = callback.from_user

    if user.id == pending.author_id:
        await callback.answer("Нельзя применить к себе", show_alert=True)
        return

    if pending.target_username and (
        (user.username or "").lower() != pending.target_username.lower()
    ):
        await callback.answer(
            f"Это действие для @{pending.target_username}",
            show_alert=True,
        )
        return

    action = get_action_by_id(pending.action_id)
    if not action:
        await callback.answer("Действие не найдено", show_alert=True)
        return

    template = _pick_template(action, kind)
    text = _format(template, pending.author_name, user.first_name)

    try:
        if pending.media_url:
            await bot.edit_message_caption(
                caption=fit_caption(text),
                inline_message_id=callback.inline_message_id,
                parse_mode="HTML",
            )
        else:
            await bot.edit_message_text(
                text=text,
                inline_message_id=callback.inline_message_id,
                parse_mode="HTML",
            )
    except Exception:
        await callback.answer("Не удалось обновить", show_alert=True)
        return

    delete_pending(pending_id)
    await callback.answer(
        "Принято!" if kind == "success" else "Отклонено"
    )


@router.callback_query(
    lambda c: c.data and c.data.startswith("accept|")
)
async def on_accept(
    callback: types.CallbackQuery, bot: Bot
) -> None:
    await _resolve(callback, bot, "success")


@router.callback_query(
    lambda c: c.data and c.data.startswith("decline|")
)
async def on_decline(
    callback: types.CallbackQuery, bot: Bot
) -> None:
    await _resolve(callback, bot, "decline")
