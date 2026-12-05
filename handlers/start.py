from aiogram import Router, types
from aiogram.filters import CommandStart

from db import get_all_actions

router = Router(name="start_router")


@router.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    total = len(get_all_actions())

    await message.answer(
        text=(
            "🎭 <b>ApatyCity RP</b>\n"
            "<i>Город, где всё возможно</i>\n\n"
            f"Привет, <b>{message.from_user.first_name}</b>! 👋\n"
            "Я — бот для ролевых действий: от дружеских объятий "
            "до снежных битв и романтических признаний.\n\n"

            "✨ <b>Что я умею</b>\n"
            "<blockquote>"
            f"У меня <b>{total}</b> действий: объятия, снежки, "
            "угощения, комплименты, чаепития и многое другое."
            "</blockquote>\n\n"

            "🚀 <b>Без цели</b>\n"
            "<blockquote>"
            "1️⃣ В любом чате напиши <code>@имя_бота</code>\n"
            "2️⃣ Выбери действие из выпадающего списка\n"
            "3️⃣ Отправь — появятся кнопки «Принять / Отклонить»\n"
            "4️⃣ Кто нажмёт «✅ Принять» — станет целью\n"
            "5️⃣ Сообщение превратится в случайную сценку"
            "</blockquote>\n\n"

            "🎯 <b>С целью — мгновенно</b>\n"
            "<blockquote>"
            "Укажи цель — действие сработает сразу, без кнопок:\n"
            "<code>@бот снежок @username</code>\n"
            "<code>@бот снежок Иван</code>\n\n"
            "Подойдёт и username, и обычное имя."
            "</blockquote>\n\n"

            "📚 <b>Команды</b>\n"
            "/help — полное руководство\n"
            "/actions — все действия по категориям\n"
            "/about — о боте и версия"
        ),
        parse_mode="HTML",
    )
