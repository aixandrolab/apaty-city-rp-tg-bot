from aiogram import Router, types
from aiogram.filters import Command

from config import load_config
from db import count_media, get_all_actions
from rp.categories import CATEGORIES

router = Router(name="about_router")


@router.message(Command("about"))
async def cmd_about(message: types.Message) -> None:
    config = load_config()
    total = len(get_all_actions())
    categories = len(CATEGORIES)
    media = count_media()

    await message.answer(
        text=(
            f"🎭 <b>{config.bot_name}</b>\n"
            f"<i>версия {config.version}</i>\n\n"

            "<b>О боте</b>\n"
            "<blockquote>"
            "Telegram-бот для ролевых взаимодействий. Работает в inline-"
            "режиме: не нужно добавлять бота в чат — достаточно вызвать "
            "через <code>@username</code> в любом чате.\n\n"
            "Действия подтверждаются кнопкой «Принять» или «Отклонить». "
            "Результат подбирается случайно — иногда всё идёт по плану, "
            "иногда нет, а иногда получается совсем нелепо."
            "</blockquote>\n\n"

            "<b>Как вызывать</b>\n"
            "<blockquote>"
            "<code>@бот снежок</code> — карточка с кнопками "
            "«Принять/Отклонить»\n"
            "<code>@бот снежок @username</code> — сразу, без кнопок\n"
            "<code>@бот апатисити</code> — ссылка на канал, тоже сразу\n"
            "<code>@бот выпить кофе</code> — действие для одного, "
            "без цели и кнопок\n\n"
            "С гифкой: набери название действия целиком, например "
            "<code>@бот снежок</code> или <code>@бот дать пять</code>. "
            "В списке будет две карточки — первая отправит текст "
            "одним тапом, вторая с пометкой «с гифкой» — медиа."
            "</blockquote>\n\n"

            "<b>Статистика</b>\n"
            f"• Действий: <b>{total}</b>\n"
            f"• Категорий: <b>{categories}</b>\n"
            f"• Гифок: <b>{media}</b>\n"
            "• Исходов на действие: <b>до 11</b> "
            "<i>(успех, отказ, нелепость)</i>\n"
            "• Хранилище: SQLite (локально)\n\n"

            "<b>Что нового в 1.1.1</b>\n"
            "<blockquote>"
            "• Одиночные действия: еда, напитки, отдых, творчество\n"
            "• Новогодние и праздничные действия: гирлянда, ёлка, "
            "какао, фейерверк, валентинка\n"
            "• Свои категории: «Для себя», «Зима и праздники», "
            "«Другие праздники»\n"
            "• Гифки подобраны под каждое действие, включая новогодние\n"
            "• Полки действий и флаги синхронизируются при каждом старте"
            "</blockquote>\n\n"

            "<b>Что нового в 1.1.0</b>\n"
            "<blockquote>"
            "• Гифки для всех действий, по две на каждое\n"
            "• Команда <code>апатисити</code> со ссылкой на канал\n"
            "• Ссылка на канал в конце <code>/about</code>\n"
            "• Название действия можно писать с пробелом: «дать пять»\n"
            "• Выбор вида inline-результатов: текст или гифка"
            "</blockquote>\n\n"

            "<b>Что было в 1.0.1</b>\n"
            "<blockquote>"
            "• 5 новых действий: звёзды, стихи, прятки, поздравление, "
            "жужжание на ухо\n"
            "• Нелепые исходы (funny) для всех действий\n"
            "• 10 случайных историй и 10 стихов\n"
            "• 20 чистых анекдотов без 18+\n"
            "• Расширены пулы успехов до 7 вариантов на действие"
            "</blockquote>\n\n"

            "<b>Автор</b>\n"
            f"• {config.author}\n"
            f"• GitHub: <a href=\"{config.author_github}\">@aixandrolab</a>\n\n"

            "<b>Репозиторий</b>\n"
            f"<a href=\"{config.repository}\">{config.repository}</a>\n\n"

            f"<b>Лицензия</b>\n"
            f"{config.license}\n\n"

            "<b>Канал</b>\n"
            f"<a href=\"{config.channel_url}\">АпатиСити</a>"
        ),
        parse_mode="HTML",
        disable_web_page_preview=True,
    )
