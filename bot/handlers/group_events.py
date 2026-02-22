from aiogram import Router
from aiogram.types import ChatMemberUpdated
from aiogram.filters import ChatMemberUpdatedFilter, IS_MEMBER, IS_NOT_MEMBER

from config import ADMIN_ID
from bot.database.db import db
from bot.loader import bot

router = Router()


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=IS_NOT_MEMBER >> IS_MEMBER))
async def bot_added(event: ChatMemberUpdated):
    """Бот добавлен в группу"""
    if event.chat.type not in ["group", "supergroup"]:
        return

    chat_id = event.chat.id
    chat_title = event.chat.title or "Без названия"

    db.add_chat(chat_id, chat_title)

    try:
        await bot.send_message(
            ADMIN_ID,
            f"✅ Бот добавлен в чат:\n💬 <b>{chat_title}</b>",
            parse_mode="HTML"
        )
    except:
        pass


@router.my_chat_member(ChatMemberUpdatedFilter(member_status_changed=IS_MEMBER >> IS_NOT_MEMBER))
async def bot_removed(event: ChatMemberUpdated):
    """Бот удален из группы"""
    chat_id = event.chat.id
    chat_title = event.chat.title or "Без названия"

    db.delete_chat(chat_id)

    try:
        await bot.send_message(
            ADMIN_ID,
            f"❌ Бот удален из чата:\n💬 <b>{chat_title}</b>",
            parse_mode="HTML"
        )
    except:
        pass