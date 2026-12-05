from aiogram import Router, types
from aiogram.filters import Command

router = Router(name="test_router")


@router.message(Command("test"))
async def cmd_test(message: types.Message) -> None:
    await message.answer(
        "✅ <b>ApatyCity RP</b> на связи!\n\n"
        "Попробуй вызвать меня через <code>@имя_бота</code>.",
        parse_mode="HTML",
    )
