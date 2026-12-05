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
            "угощения, комплименты, чаепития и многое другое. "
            "Выбери любое и отправь в чат — кто-то нажмёт "
            "«✅ Принять», и действие случится!"
            "</blockquote>\n\n"

            "🚀 <b>Как начать</b>\n"
            "<blockquote>"
            "1️⃣ В любом чате напиши <code>@имя_бота</code>\n"
            "2️⃣ Выбери действие из выпадающего списка\n"
            "3️⃣ Отправь сообщение — в чате появятся кнопки\n"
            "4️⃣ Кто нажмёт «✅ Принять» — станет целью действия\n"
            "5️⃣ Сообщение превратится в случайную сценку"
            "</blockquote>\n\n"

            "💡 <b>Быстрый способ</b>\n"
            "<blockquote>"
            "Сразу укажи цель — тогда принять сможет только этот человек:\n"
            "<code>@бот снежок @username</code>"
            "</blockquote>\n\n"

            "📚 <b>Команды</b>\n"
            "/help — полное руководство\n"
            "/actions — все действия по категориям\n"
            "/about — о боте"
        ),
        parse_mode="HTML",
    )
