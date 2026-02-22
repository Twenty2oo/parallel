import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID"))
DATABASE_PATH = "database.db"

# Новосибирск UTC+7
TIMEZONE_OFFSET = 7

# Российские часовые пояса (смещение относительно Новосибирска UTC+7)
RUSSIAN_TIMEZONES = [
    {"name": "Калининградское (-6ч)", "offset": -6},  # UTC+1
    {"name": "Московское (-4ч)", "offset": -4},       # UTC+3
    {"name": "Самарское (-3ч)", "offset": -3},        # UTC+4
    {"name": "Екатеринбургское (-2ч)", "offset": -2}, # UTC+5
    {"name": "Омское (-1ч)", "offset": -1},           # UTC+6
    {"name": "Новосибирское (0ч)", "offset": 0},      # UTC+7
    {"name": "Красноярское (+1ч)", "offset": 1},      # UTC+8
    {"name": "Иркутское (+2ч)", "offset": 2},         # UTC+9
    {"name": "Якутское (+3ч)", "offset": 3},          # UTC+10
    {"name": "Владивостокское (+4ч)", "offset": 4},   # UTC+11
    {"name": "Камчатское (+5ч)", "offset": 5},        # UTC+12
]