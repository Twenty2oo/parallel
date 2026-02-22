import asyncio
import logging

from bot.loader import bot, dp
from bot.handlers import routers
from bot.database.db import db
from bot.scheduler.jobs import setup_scheduler, scheduler


async def on_startup():
    """При запуске"""
    db.init()
    print("✅ База данных готова")

    setup_scheduler(bot)
    scheduler.start()
    print("✅ Планировщик запущен")

    print("✅ Бот запущен!")


async def on_shutdown():
    """При остановке"""
    scheduler.shutdown()
    print("🛑 Бот остановлен")


async def main():
    """Главная функция"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    # Регистрируем роутеры
    for router in routers:
        dp.include_router(router)

    # Хуки
    dp.startup.register(on_startup)
    dp.shutdown.register(on_shutdown)

    # Запуск
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())