from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from datetime import datetime, timedelta

from config import ADMIN_ID, TIMEZONE_OFFSET, RUSSIAN_TIMEZONES
from bot.database.db import db
from bot.states.states import ReminderStates, EditStates
from bot.keyboards.inline import (
    chats_keyboard, timezone_keyboard, reminders_keyboard, reminder_actions,
    confirm_keyboard, cancel_keyboard, back_keyboard, main_menu
)

router = Router()


def get_nsk_now() -> datetime:
    """Текущее время по Новосибирску"""
    return datetime.utcnow() + timedelta(hours=TIMEZONE_OFFSET)


def parse_datetime(text: str) -> datetime:
    """Парсинг даты"""
    formats = ["%d.%m.%Y %H:%M", "%d.%m.%y %H:%M", "%d/%m/%Y %H:%M"]
    for fmt in formats:
        try:
            return datetime.strptime(text.strip(), fmt)
        except ValueError:
            continue
    raise ValueError("Неверный формат")


def get_timezone_name(offset: int) -> str:
    """Получить название часового пояса по смещению"""
    for tz in RUSSIAN_TIMEZONES:
        if tz["offset"] == offset:
            return tz["name"]
    return f"Смещение {offset:+d}ч"


# === СОЗДАНИЕ НАПОМИНАНИЯ ===

@router.callback_query(F.data == "create_reminder")
async def create_reminder(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    chats = db.get_active_chats()

    if not chats:
        await callback.message.edit_text(
            "📭 Нет добавленных чатов.\n\nСначала добавьте бота в группу.",
            reply_markup=back_keyboard()
        )
        await callback.answer()
        return

    await state.set_state(ReminderStates.waiting_chat)

    await callback.message.edit_text(
        "📝 <b>Создание напоминания</b>\n\nВыберите чат:",
        reply_markup=chats_keyboard(chats, "select"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("chat_select_"))
async def select_chat(callback: CallbackQuery, state: FSMContext):
    # Проверяем состояние вручную
    current_state = await state.get_state()
    if current_state != ReminderStates.waiting_chat.state:
        await callback.answer()
        return

    chat_id = int(callback.data.split("_")[2])
    chat = db.get_chat(chat_id)

    if not chat:
        await callback.answer("❌ Чат не найден", show_alert=True)
        return

    await state.update_data(chat_id=chat_id, chat_title=chat["chat_title"])
    await state.set_state(ReminderStates.waiting_timezone)

    await callback.message.edit_text(
        f"📝 <b>Создание напоминания</b>\n\n"
        f"Чат: <b>{chat['chat_title']}</b>\n\n"
        f"Выберите часовой пояс клиента:",
        reply_markup=timezone_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("tz_"))
async def select_timezone(callback: CallbackQuery, state: FSMContext):
    # Проверяем состояние вручную
    current_state = await state.get_state()
    if current_state != ReminderStates.waiting_timezone.state:
        await callback.answer()
        return

    tz_offset = int(callback.data.split("_")[1])
    tz_name = get_timezone_name(tz_offset)

    await state.update_data(tz_offset=tz_offset, tz_name=tz_name)
    await state.set_state(ReminderStates.waiting_datetime)

    # Получаем chat_title из state
    data = await state.get_data()
    chat_title = data.get("chat_title", "Неизвестно")

    await callback.message.edit_text(
        f"📝 <b>Создание напоминания</b>\n\n"
        f"Чат: <b>{chat_title}</b>\n"
        f"Часовой пояс: <b>{tz_name}</b>\n\n"
        f"Введите дату и время созвона (по времени клиента):\n\n"
        f"Формат: <code>ДД.ММ.ГГГГ ЧЧ:ММ</code>\n"
        f"Пример: <code>25.12.2024 15:00</code>",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(ReminderStates.waiting_datetime)
async def process_datetime(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        user_dt = parse_datetime(message.text)
        now = get_nsk_now()

        data = await state.get_data()
        tz_offset = data.get("tz_offset", 0)

        # Конвертируем время пользователя в новосибирское
        nsk_dt = user_dt - timedelta(hours=tz_offset)

        if nsk_dt <= now:
            await message.answer(
                "❌ Дата должна быть в будущем.\nПопробуйте снова:",
                reply_markup=cancel_keyboard()
            )
            return

        chat_id = data["chat_id"]
        chat_title = data["chat_title"]
        tz_name = data.get("tz_name", "Новосибирское (0ч)")

        # Сохраняем в БД новосибирское время и смещение
        db.add_reminder(chat_id, chat_title, nsk_dt, tz_offset)
        await state.clear()

        time_str = user_dt.strftime("%d.%m.%Y в %H:%M")

        await message.answer(
            f"✅ <b>Напоминание создано!</b>\n\n"
            f"💬 Чат: <b>{chat_title}</b>\n"
            f"🌍 Часовой пояс: <b>{tz_name}</b>\n"
            f"📅 Созвон: <b>{time_str}</b> (по времени клиента)\n\n"
            f"📨 Будут отправлены:\n"
            f"• Утром в день созвона (9:00 по времени клиента)\n"
            f"• За 15 минут до созвона (по времени клиента)",
            reply_markup=main_menu(),
            parse_mode="HTML"
        )

    except ValueError:
        await message.answer(
            "❌ Неверный формат.\n\n"
            "Используйте: <code>ДД.ММ.ГГГГ ЧЧ:ММ</code>\n"
            "Пример: <code>25.12.2024 15:00</code>",
            reply_markup=cancel_keyboard(),
            parse_mode="HTML"
        )


# === ПРОСМОТР НАПОМИНАНИЙ ===

@router.callback_query(F.data == "my_reminders")
async def show_reminders(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    reminders = db.get_active_reminders()

    if not reminders:
        await callback.message.edit_text(
            "📭 Нет активных напоминаний.",
            reply_markup=back_keyboard()
        )
    else:
        await callback.message.edit_text(
            "📋 <b>Ваши напоминания</b>\n\nВыберите для просмотра:",
            reply_markup=reminders_keyboard(reminders),
            parse_mode="HTML"
        )
    await callback.answer()


@router.callback_query(F.data.startswith("view_rem_"))
async def view_reminder(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    reminder_id = int(callback.data.split("_")[2])
    reminder = db.get_reminder(reminder_id)

    if not reminder:
        await callback.answer("❌ Не найдено", show_alert=True)
        return

    # Конвертируем новосибирское время обратно во время клиента
    user_dt = reminder["call_datetime"] + timedelta(hours=reminder["tz_offset"])
    time_str = user_dt.strftime("%d.%m.%Y в %H:%M")
    tz_name = get_timezone_name(reminder["tz_offset"])

    status = []
    if reminder["morning_sent"]:
        status.append("✅ Утреннее отправлено")
    else:
        status.append("⏳ Утреннее ожидает")

    if reminder["before_sent"]:
        status.append("✅ За 15 мин отправлено")
    else:
        status.append("⏳ За 15 мин ожидает")

    await callback.message.edit_text(
        f"🔔 <b>Напоминание</b>\n\n"
        f"💬 Чат: <b>{reminder['chat_title']}</b>\n"
        f"🌍 Часовой пояс: <b>{tz_name}</b>\n"
        f"📅 Созвон: <b>{time_str}</b> (по времени клиента)\n\n"
        f"<b>Статус:</b>\n" + "\n".join(status),
        reply_markup=reminder_actions(reminder_id),
        parse_mode="HTML"
    )
    await callback.answer()


# === РЕДАКТИРОВАНИЕ ===

@router.callback_query(F.data.startswith("edit_rem_"))
async def edit_reminder(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    reminder_id = int(callback.data.split("_")[2])
    reminder = db.get_reminder(reminder_id)

    if not reminder:
        await callback.answer("❌ Не найдено", show_alert=True)
        return

    # Конвертируем новосибирское время обратно во время клиента
    user_dt = reminder["call_datetime"] + timedelta(hours=reminder["tz_offset"])
    time_str = user_dt.strftime("%d.%m.%Y в %H:%M")
    tz_name = get_timezone_name(reminder["tz_offset"])

    await state.set_state(EditStates.waiting_new_datetime)
    await state.update_data(reminder_id=reminder_id, tz_offset=reminder["tz_offset"])

    await callback.message.edit_text(
        f"✏️ <b>Редактирование</b>\n\n"
        f"Чат: <b>{reminder['chat_title']}</b>\n"
        f"Часовой пояс: <b>{tz_name}</b>\n\n"
        f"Текущее время: <b>{time_str}</b>\n\n"
        f"Введите новую дату и время (по времени клиента):\n\n"
        f"Формат: <code>ДД.ММ.ГГГГ ЧЧ:ММ</code>",
        reply_markup=cancel_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(EditStates.waiting_new_datetime)
async def process_new_datetime(message: Message, state: FSMContext):
    if message.from_user.id != ADMIN_ID:
        return

    try:
        user_dt = parse_datetime(message.text)
        now = get_nsk_now()

        data = await state.get_data()
        reminder_id = data["reminder_id"]
        tz_offset = data.get("tz_offset", 0)

        # Конвертируем время пользователя в новосибирское
        nsk_dt = user_dt - timedelta(hours=tz_offset)

        if nsk_dt <= now:
            await message.answer(
                "❌ Дата должна быть в будущем.",
                reply_markup=cancel_keyboard()
            )
            return

        db.update_reminder(reminder_id, nsk_dt, tz_offset)
        reminder = db.get_reminder(reminder_id)

        await state.clear()

        time_str = user_dt.strftime("%d.%m.%Y в %H:%M")
        tz_name = get_timezone_name(tz_offset)

        await message.answer(
            f"✅ <b>Напоминание обновлено!</b>\n\n"
            f"💬 Чат: <b>{reminder['chat_title']}</b>\n"
            f"🌍 Часовой пояс: <b>{tz_name}</b>\n"
            f"📅 Новое время: <b>{time_str}</b> (по времени клиента)",
            reply_markup=main_menu(),
            parse_mode="HTML"
        )

    except ValueError:
        await message.answer(
            "❌ Неверный формат.\n\n"
            "Используйте: <code>ДД.ММ.ГГГГ ЧЧ:ММ</code>",
            reply_markup=cancel_keyboard(),
            parse_mode="HTML"
        )


# === УДАЛЕНИЕ ===

@router.callback_query(F.data.startswith("del_rem_"))
async def confirm_delete_reminder(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    reminder_id = int(callback.data.split("_")[2])
    reminder = db.get_reminder(reminder_id)

    if not reminder:
        await callback.answer("❌ Не найдено", show_alert=True)
        return

    # Конвертируем новосибирское время обратно во время клиента
    user_dt = reminder["call_datetime"] + timedelta(hours=reminder["tz_offset"])
    time_str = user_dt.strftime("%d.%m.%Y в %H:%M")
    tz_name = get_timezone_name(reminder["tz_offset"])

    await callback.message.edit_text(
        f"🗑 <b>Удалить напоминание?</b>\n\n"
        f"💬 Чат: <b>{reminder['chat_title']}</b>\n"
        f"🌍 Часовой пояс: <b>{tz_name}</b>\n"
        f"📅 Созвон: <b>{time_str}</b> (по времени клиента)",
        reply_markup=confirm_keyboard("rem", reminder_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_rem_"))
async def delete_reminder_confirmed(callback: CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("⛔ Нет доступа", show_alert=True)
        return

    reminder_id = int(callback.data.split("_")[2])
    db.delete_reminder(reminder_id)

    await callback.message.edit_text(
        "✅ Напоминание удалено.",
        reply_markup=main_menu()
    )
    await callback.answer()