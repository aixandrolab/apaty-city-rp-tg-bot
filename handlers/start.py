from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router(name="start_router")


@router.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    builder = InlineKeyboardBuilder()
    builder.button(text="🎮 Начать РП", callback_data="rp_start")

    await message.answer(
        text=(
            f"Привет, {message.from_user.first_name}! 👋\n\n"
            "Я — <b>ApatyCity RP</b>. Снежки, объятия и другие действия.\n\n"
            "💡 <b>Как пользоваться:</b>\n"
            "1. В любом чате напиши <code>@имя_бота</code>.\n"
            "2. Выбери РП-действие (например, «снежок»).\n"
            "3. Сообщение появится в чате с кнопками.\n"
            "4. Кто-то нажимает «✅ Принять» — и действие исполняется!\n\n"
            "Команды: /help, /actions"
        ),
        reply_markup=builder.as_markup(),
        parse_mode="HTML",
    )
