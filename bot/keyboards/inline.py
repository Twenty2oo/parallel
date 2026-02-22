from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import RUSSIAN_TIMEZONES


def main_menu() -> InlineKeyboardMarkup:
    """Главное меню"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="📝 Создать напоминание", callback_data="create_reminder"))
    builder.row(InlineKeyboardButton(text="📋 Мои напоминания", callback_data="my_reminders"))
    builder.row(InlineKeyboardButton(text="💬 Управление чатами", callback_data="manage_chats"))
    return builder.as_markup()


def timezone_keyboard() -> InlineKeyboardMarkup:
    """Выбор часового пояса"""
    builder = InlineKeyboardBuilder()
    for tz in RUSSIAN_TIMEZONES:
        builder.row(InlineKeyboardButton(
            text=tz["name"],
            callback_data=f"tz_{tz['offset']}"
        ))
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="back_menu"))
    return builder.as_markup()


def chats_keyboard(chats: list, action: str = "select") -> InlineKeyboardMarkup:
    """Список чатов"""
    builder = InlineKeyboardBuilder()
    for chat in chats:
        builder.row(InlineKeyboardButton(
            text=f"💬 {chat['chat_title']}",
            callback_data=f"chat_{action}_{chat['chat_id']}"
        ))
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="back_menu"))
    return builder.as_markup()


def chats_delete_keyboard(chats: list) -> InlineKeyboardMarkup:
    """Список чатов для удаления"""
    builder = InlineKeyboardBuilder()
    for chat in chats:
        builder.row(InlineKeyboardButton(
            text=f"🗑 {chat['chat_title']}",
            callback_data=f"del_chat_{chat['chat_id']}"
        ))
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="back_menu"))
    return builder.as_markup()


def reminders_keyboard(reminders: list) -> InlineKeyboardMarkup:
    """Список напоминаний"""
    builder = InlineKeyboardBuilder()
    for r in reminders:
        time_str = r["call_datetime"].strftime("%d.%m.%Y %H:%M")
        builder.row(InlineKeyboardButton(
            text=f"🔔 {r['chat_title']} - {time_str}",
            callback_data=f"view_rem_{r['id']}"
        ))
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="back_menu"))
    return builder.as_markup()


def reminder_actions(reminder_id: int) -> InlineKeyboardMarkup:
    """Действия с напоминанием"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="✏️ Изменить время", callback_data=f"edit_rem_{reminder_id}"))
    builder.row(InlineKeyboardButton(text="🗑 Удалить", callback_data=f"del_rem_{reminder_id}"))
    builder.row(InlineKeyboardButton(text="◀️ Назад", callback_data="my_reminders"))
    return builder.as_markup()


def confirm_keyboard(action: str, item_id: int) -> InlineKeyboardMarkup:
    """Подтверждение"""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="✅ Да", callback_data=f"confirm_{action}_{item_id}"),
        InlineKeyboardButton(text="❌ Нет", callback_data="back_menu")
    )
    return builder.as_markup()


def cancel_keyboard() -> InlineKeyboardMarkup:
    """Кнопка отмены"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="❌ Отмена", callback_data="back_menu"))
    return builder.as_markup()


def back_keyboard() -> InlineKeyboardMarkup:
    """Кнопка назад"""
    builder = InlineKeyboardBuilder()
    builder.row(InlineKeyboardButton(text="◀️ В меню", callback_data="back_menu"))
    return builder.as_markup()