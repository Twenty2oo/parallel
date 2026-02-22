from aiogram import Router, F
from aiogram.types import CallbackQuery

from config import ADMIN_ID
from bot.database.db import db
from bot.keyboards.inline import chats_delete_keyboard, confirm_keyboard, back_keyboard, main_menu

router = Router()


@router.callback_query(F.data == "manage_chats")
async def manage_chats(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    chats = db.get_active_chats()

    if not chats:
        await callback.message.edit_text(
            "📭 Нет добавленных чатов.\n\nДобавьте бота в группу.",
            reply_markup=back_keyboard()
        )
    else:
        await callback.message.edit_text(
            "💬 <b>Управление чатами</b>\n\nВыберите чат для удаления:",
            reply_markup=chats_delete_keyboard(chats),
            parse_mode="HTML"
        )
    await callback.answer()


@router.callback_query(F.data.startswith("del_chat_"))
async def confirm_delete_chat(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    chat_id = int(callback.data.split("_")[2])
    chat = db.get_chat(chat_id)

    if not chat:
        await callback.answer("❌ Чат не найден", show_alert=True)
        return

    await callback.message.edit_text(
        f"🗑 Удалить чат <b>{chat['chat_title']}</b>?\n\n"
        f"⚠️ Все напоминания будут отменены!",
        reply_markup=confirm_keyboard("chat", chat_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_chat_"))
async def delete_chat_confirmed(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    chat_id = int(callback.data.split("_")[2])
    db.delete_chat(chat_id)

    await callback.message.edit_text(
        "✅ Чат удален.",
        reply_markup=main_menu()
    )
    await callback.answer()