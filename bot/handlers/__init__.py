from bot.handlers import start, reminders, chats, group_events

routers = [
    start.router,
    reminders.router,
    chats.router,
    group_events.router,
]