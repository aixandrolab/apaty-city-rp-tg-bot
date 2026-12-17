from aiogram import Router, types
from aiogram.filters import Command

from db import get_all_actions
from rp.categories import CATEGORIES

router = Router(name="help_router")

MAX_LEN = 3800


def _collapsed_short(
    category: str,
    names: list[str],
    by_name: dict,
) -> str:
    items = [
        f"{by_name[n].emoji} {by_name[n].display_name}"
        for n in names
        if n in by_name
    ]
    if not items:
        return ""
    return (
        f"<b>{category}</b>\n"
        f"<blockquote expandable>{' • '.join(items)}</blockquote>"
    )


def _collapsed_detailed(
    category: str,
    names: list[str],
    by_name: dict,
) -> str:
    items = [
        f"{by_name[n].emoji} <b>{by_name[n].display_name}</b> — {by_name[n].verb}"
        for n in names
        if n in by_name
    ]
    if not items:
        return ""
    return (
        f"<b>{category}</b>\n"
        f"<blockquote expandable>{chr(10).join(items)}</blockquote>"
    )


async def _send_paginated(
    message: types.Message,
    header: str,
    blocks: list[str],
    footer: str = "",
) -> None:
    full = header + "\n\n".join(blocks) + footer
    if len(full) <= MAX_LEN:
        await message.answer(full, parse_mode="HTML")
        return

    await message.answer(header.strip(), parse_mode="HTML")
    current = ""
    for block in blocks:
        if len(current) + len(block) + 2 > MAX_LEN and current:
            await message.answer(current, parse_mode="HTML")
            current = block
        else:
            current = f"{current}\n\n{block}" if current else block
    if current:
        await message.answer(current, parse_mode="HTML")
    if footer:
        await message.answer(footer.strip(), parse_mode="HTML")


@router.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    by_name = {a.name: a for a in get_all_actions()}

    intro = (
        "🎭 <b>ApatyCity RP</b>\n"
        "<i>Полное руководство</i>\n\n"

        "<b>🚀 Быстрый старт</b>\n"
        "<blockquote>"
        "1. Напиши <code>@имя_бота</code> в любом чате\n"
        "2. Выбери действие из выпадающего списка\n"
        "3. Отправь сообщение — в чате появятся кнопки\n"
        "4. Кто нажмёт «✅ Принять» — станет целью\n"
        "5. Сообщение превратится в случайную сценку"
        "</blockquote>\n\n"

        "<b>🧘 Действие для одного</b>\n"
        "<blockquote>"
        "Часть действий ничего не требует от других — человек делает "
        "их сам:\n"
        "<code>@бот выпить кофе</code>\n"
        "<code>@бот съесть мандарин</code>\n"
        "<code>@бот запутаться в гирлянде</code>\n"
        "<code>@бот выругаться</code>\n"
        "<code>@бот вздремнуть</code>\n\n"
        "Такие действия срабатывают сразу: без кнопок и без цели. "
        "Если дописать @username, действие всё равно случится с тобой."
        "</blockquote>\n\n"

        "<b>🎯 Сразу с целью</b>\n"
        "<blockquote>"
        "Укажи цель — и действие сработает <b>мгновенно</b>, "
        "без кнопок «Принять/Отклонить»:\n"
        "<code>@бот снежок @username</code>\n"
        "<code>@бот снежок Иван</code>\n"
        "<code>@бот снежок в @username</code>\n"
        "<code>@бот открыть окно для @username</code>\n\n"
        "Подойдёт и username, и обычное имя — например, если "
        "у человека скрыт username."
        "</blockquote>\n\n"

        "<b>🎬 Действие с гифкой</b>\n"
        "<blockquote>"
        "Напиши название действия целиком и пробел после него, "
        "например:\n"
        "<code>@бот снежок</code>\n"
        "<code>@бот дать пять</code>\n"
        "<code>@бот посмотреть на звёзды</code>\n\n"
        "В выпадающем списке будет две карточки:\n"
        "• обычная — отправит текстовое сообщение одним тапом\n"
        "• с пометкой «с гифкой» — пришлёт то же действие с медиа\n\n"
        "Гифка доступна только в таком варианте: в общем списке действий "
        "и при неполном названии карточки без медиа."
        "</blockquote>\n\n"

        "<b>✍️ Как писать название</b>\n"
        "<blockquote>"
        "Подойдёт и <code>дать_пять</code>, и <code>дать пять</code>: "
        "регистр и подчёркивания не важны, лишние пробелы бот тоже "
        "проглотит. Цель можно дописать через @username или обычным "
        "именем."
        "</blockquote>\n\n"

        "<b>🎄 Праздничные наборы</b>\n"
        "<blockquote>"
        "Зимние и праздничные сценки собраны отдельно:\n"
        "<code>@бот нарядить ёлку</code>\n"
        "<code>@бот выпить какао</code>\n"
        "<code>@бот бросить мишурой @username</code>\n"
        "<code>@бот подарить валентинку @username</code>\n\n"
        "Смотри категории «🎄 Зима и праздники» и "
        "«🎈 Другие праздники» ниже."
        "</blockquote>\n\n"

        "<b>📣 Ссылка на канал</b>\n"
        "<blockquote>"
        "<code>@бот апатисити</code> — сразу пришлёт ссылку на канал, "
        "без кнопок и без цели."
        "</blockquote>\n\n"

        "<b>🎲 Вариации исходов</b>\n"
        "<blockquote>"
        "У каждого действия есть несколько вариантов развития событий:\n"
        "• <b>Успех</b> — сценка идёт по плану\n"
        "• <b>Отказ</b> — цель уклоняется или отказывается\n"
        "• <b>Нелепость</b> — что-то идёт не так: чай проливается, "
        "снежок попадает в окно, объятия заканчиваются падением\n\n"
        "Иногда «Принять» приводит к забавной случайности — это часть игры."
        "</blockquote>\n\n"

        "<b>❌ Отклонение</b>\n"
        "<blockquote>"
        "Если цель не указана и кто-то нажал «Отклонить» — "
        "сценка случится, но с другим исходом. Отклонить может любой, "
        "кроме автора действия."
        "</blockquote>\n\n"

        "<b>📚 Команды</b>\n"
        "<blockquote>"
        "/start — приветствие\n"
        "/help — это руководство\n"
        "/actions — все действия по категориям с описанием\n"
        "/about — версия и информация о боте\n"
        "/test — проверка живости"
        "</blockquote>\n\n"

        "<b>🎲 Категории действий</b>\n"
        "<i>Нажми на блок — он раскроется</i>\n\n"
    )

    blocks = [
        _collapsed_short(cat, names, by_name)
        for cat, names in CATEGORIES.items()
    ]
    blocks = [b for b in blocks if b]

    footer = (
        "\n📜 <b>/actions</b> — подробный список с описанием каждого действия\n"
        "ℹ️ <b>/about</b> — версия и информация о боте"
    )

    await _send_paginated(message, intro, blocks, footer)


@router.message(Command("actions"))
async def cmd_actions(message: types.Message) -> None:
    by_name = {a.name: a for a in get_all_actions()}

    total = len(get_all_actions())
    header = (
        "🎭 <b>Все действия ApatyCity RP</b>\n"
        f"<i>Всего {total}, нажми на блок — он раскроется</i>\n\n"
        "🧘 <b>Для себя</b> — одиночные, без цели и кнопок\n"
        "🏠 <b>Быт и уют</b> — окно, проветривание, музыка, свет\n"
        "🧠 <b>Настроение</b> — выругаться, выдохнуть, закатить глаза\n"
        "🩺 <b>Забота</b> — лечить, пожалеть, убаюкать, измерить температуру\n"
        "🎄 <b>Зима и праздники</b> — новогодние сценки\n"
        "🎈 <b>Другие праздники</b> — валентинка, первое апреля, пасха\n\n"
    )

    blocks = [
        _collapsed_detailed(cat, names, by_name)
        for cat, names in CATEGORIES.items()
    ]
    blocks = [b for b in blocks if b]

    await _send_paginated(message, header, blocks)
