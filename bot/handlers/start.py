from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext

from config import ADMIN_ID
from bot.keyboards.inline import main_menu

router = Router()


@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    if message.chat.type != "private":
        return

    if message.from_user.id != ADMIN_ID:
        await message.answer("⛔ Нет доступа")
        return

    await state.clear()
    await message.answer(
        "👋 Привет! Я бот для напоминаний о созвонах.\n\n"
        "📌 Добавьте меня в групповой чат, и я сохраню его.\n\n"
        "Выберите действие:",
        reply_markup=main_menu()
    )


@router.callback_query(F.data == "back_menu")
async def back_to_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "📌 Главное меню\n\nВыберите действие:",
        reply_markup=main_menu()
    )
    await callback.answer()