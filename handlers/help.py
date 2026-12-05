from aiogram import Router, types
from aiogram.filters import Command

from db import get_all_actions

router = Router(name="help_router")


@router.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    await message.answer(
        "<b>ApatyCity RP</b>\n\n"
        "Вызови меня в любом чате через <code>@имя_бота</code>.\n\n"
        "<b>Как это работает:</b>\n"
        "1. Напиши <code>@бот</code> → выбери действие.\n"
        "2. В чат уйдёт сообщение с кнопками «Принять» / «Отклонить».\n"
        "3. Кто нажмёт «Принять» — станет целью действия.\n"
        "4. Сообщение превратится в случайную сценку с этим пользователем.\n\n"
        "Можно сразу указать цель: <code>@бот снежок @username</code>.\n\n"
        "Список действий: /actions",
        parse_mode="HTML",
    )


@router.message(Command("actions"))
async def cmd_actions(message: types.Message) -> None:
    actions = get_all_actions()
    if not actions:
        await message.answer("Список действий пуст.")
        return
    lines = [
        f"{a.emoji} <b>{a.display_name}</b> — {a.verb}"
        for a in actions
    ]
    await message.answer(
        "<b>Доступные действия:</b>\n\n" + "\n".join(lines),
        parse_mode="HTML",
    )
