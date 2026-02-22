from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from config import TIMEZONE_OFFSET
from bot.database.db import db

scheduler = AsyncIOScheduler()


def get_nsk_now() -> datetime:
    """Текущее время по Новосибирску"""
    return datetime.utcnow() + timedelta(hours=TIMEZONE_OFFSET)


async def check_reminders(bot):
    """Проверка и отправка напоминаний"""
    now = get_nsk_now()

    reminders = db.get_pending_reminders()

    for r in reminders:
        # call_datetime хранится в новосибирском времени
        call_nsk = r["call_datetime"]
        tz_offset = r["tz_offset"]  # смещение клиента относительно НСК

        # Конвертируем в время клиента
        call_client = call_nsk + timedelta(hours=tz_offset)
        call_date_client = call_client.date()
        call_time_str = call_client.strftime("%H:%M")

        # Получаем текущее время клиента
        now_client = now + timedelta(hours=tz_offset)
        today_client = now_client.date()

        # Утреннее напоминание (9:00 по времени клиента в день созвона)
        if not r["morning_sent"] and call_date_client == today_client:
            morning_client = datetime.combine(today_client, datetime.strptime("09:00", "%H:%M").time())
            # Конвертируем 9:00 клиента в новосибирское время для сравнения
            morning_nsk = morning_client - timedelta(hours=tz_offset)

            if now >= morning_nsk:
                try:
                    await bot.send_message(
                        r["chat_id"],
                        f"Добрый день👋 Сегодня созвон в {call_time_str} (по вашему времени), все в силе?"
                    )
                    db.mark_morning_sent(r["id"])
                    print(f"✅ Утреннее отправлено: {r['chat_title']} (9:00 по времени клиента)")
                except Exception as e:
                    print(f"❌ Ошибка: {e}")

        # За 15 минут до созвона (по времени клиента)
        if not r["before_sent"]:
            # 15 минут до созвона по времени клиента
            before_client = call_client - timedelta(minutes=15)
            # Конвертируем в новосибирское время для сравнения
            before_nsk = before_client - timedelta(hours=tz_offset)

            if now >= before_nsk:
                try:
                    await bot.send_message(
                        r["chat_id"],
                        "Напоминалка о созвоне. Через 15 минут вышлю ссылку для подключения"
                    )
                    db.mark_before_sent(r["id"])
                    print(f"✅ За 15 мин отправлено: {r['chat_title']} (по времени клиента)")
                except Exception as e:
                    print(f"❌ Ошибка: {e}")


def setup_scheduler(bot):
    """Настройка планировщика"""
    scheduler.add_job(
        check_reminders,
        'interval',
        minutes=1,
        args=[bot],
        id='check_reminders',
        replace_existing=True
    )
    return scheduler