from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.utils.keyboard import InlineKeyboardBuilder

router = Router(name="start_router")


@router.message(CommandStart())
async def cmd_start(message: types.Message) -> None:
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🎮 Начать РП",
        callback_data="rp_start"
    )

    await message.answer(
        text=(
            f"Привет, {message.from_user.first_name}! 👋\n\n"
            "Я — РП-бот. Пока я только учусь, но скоро здесь появятся "
            "снежки, объятия и другие действия.\n\n"
            "Нажми на кнопку ниже, чтобы начать."
        ),
        reply_markup=builder.as_markup(),
    )
