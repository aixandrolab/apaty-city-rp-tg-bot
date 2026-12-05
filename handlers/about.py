from aiogram import Router, types
from aiogram.filters import Command

from config import load_config
from db import get_all_actions

router = Router(name="about_router")


@router.message(Command("about"))
async def cmd_about(message: types.Message) -> None:
    config = load_config()
    total = len(get_all_actions())

    await message.answer(
        text=(
            f"🎭 <b>{config.bot_name}</b>\n"
            f"<i>Версия {config.version}</i>\n\n"

            "<b>О боте</b>\n"
            "<blockquote>"
            "Telegram-бот для ролевых взаимодействий. Работает в inline-"
            "режиме: не нужно добавлять бота в чат — достаточно вызвать "
            "через <code>@username</code>."
            "</blockquote>\n\n"

            "<b>Статистика</b>\n"
            f"• Действий: <b>{total}</b>\n"
            "• Категорий: <b>6</b>\n"
            "• Хранилище: SQLite\n\n"

            "<b>Автор</b>\n"
            f"• {config.author}\n"
            f"• GitHub: <a href=\"{config.author_github}\">@aixandrolab</a>\n\n"

            "<b>Репозиторий</b>\n"
            f"<a href=\"{config.repository}\">{config.repository}</a>\n\n"

            f"<b>Лицензия</b>\n"
            f"{config.license}"
        ),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
