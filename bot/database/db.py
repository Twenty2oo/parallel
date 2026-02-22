import sqlite3
from datetime import datetime
from typing import Optional
from config import DATABASE_PATH


class Database:
    def __init__(self):
        self.path = DATABASE_PATH

    def _connect(self):
        return sqlite3.connect(self.path)

    def init(self):
        """Создание таблиц"""
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER UNIQUE NOT NULL,
                chat_title TEXT NOT NULL,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                chat_title TEXT NOT NULL,
                call_datetime TEXT NOT NULL,
                tz_offset INTEGER DEFAULT 0,
                morning_sent INTEGER DEFAULT 0,
                before_sent INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Добавляем поле tz_offset в существующую таблицу (если нужно)
        try:
            cursor.execute("ALTER TABLE reminders ADD COLUMN tz_offset INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass  # Поле уже существует

        conn.commit()
        conn.close()

    # === ЧАТЫ ===

    def add_chat(self, chat_id: int, chat_title: str) -> bool:
        """Добавить чат"""
        conn = self._connect()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT OR REPLACE INTO chats (chat_id, chat_title, is_active) VALUES (?, ?, 1)",
                (chat_id, chat_title)
            )
            conn.commit()
            return True
        except Exception as e:
            print(f"Ошибка: {e}")
            return False
        finally:
            conn.close()

    def get_active_chats(self) -> list:
        """Получить активные чаты"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT id, chat_id, chat_title FROM chats WHERE is_active = 1")
        rows = cursor.fetchall()
        conn.close()
        return [{"id": r[0], "chat_id": r[1], "chat_title": r[2]} for r in rows]

    def get_chat(self, chat_id: int) -> Optional[dict]:
        """Получить чат по ID"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, chat_id, chat_title FROM chats WHERE chat_id = ? AND is_active = 1",
            (chat_id,)
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            return {"id": row[0], "chat_id": row[1], "chat_title": row[2]}
        return None

    def delete_chat(self, chat_id: int) -> bool:
        """Удалить чат"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE chats SET is_active = 0 WHERE chat_id = ?", (chat_id,))
        cursor.execute("UPDATE reminders SET is_active = 0 WHERE chat_id = ?", (chat_id,))
        conn.commit()
        conn.close()
        return True

    # === НАПОМИНАНИЯ ===

    def add_reminder(self, chat_id: int, chat_title: str, call_datetime: datetime, tz_offset: int = 0) -> int:
        """Добавить напоминание"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO reminders (chat_id, chat_title, call_datetime, tz_offset) VALUES (?, ?, ?, ?)",
            (chat_id, chat_title, call_datetime.strftime("%Y-%m-%d %H:%M"), tz_offset)
        )
        conn.commit()
        reminder_id = cursor.lastrowid
        conn.close()
        return reminder_id

    def get_active_reminders(self) -> list:
        """Получить активные напоминания"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, chat_id, chat_title, call_datetime, tz_offset, morning_sent, before_sent 
            FROM reminders WHERE is_active = 1 ORDER BY call_datetime
        """)
        rows = cursor.fetchall()
        conn.close()
        return [{
            "id": r[0],
            "chat_id": r[1],
            "chat_title": r[2],
            "call_datetime": datetime.strptime(r[3], "%Y-%m-%d %H:%M"),
            "tz_offset": r[4],
            "morning_sent": r[5],
            "before_sent": r[6]
        } for r in rows]

    def get_reminder(self, reminder_id: int) -> Optional[dict]:
        """Получить напоминание"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, chat_id, chat_title, call_datetime, tz_offset, morning_sent, before_sent 
            FROM reminders WHERE id = ? AND is_active = 1
        """, (reminder_id,))
        row = cursor.fetchone()
        conn.close()
        if row:
            return {
                "id": row[0],
                "chat_id": row[1],
                "chat_title": row[2],
                "call_datetime": datetime.strptime(row[3], "%Y-%m-%d %H:%M"),
                "tz_offset": row[4],
                "morning_sent": row[5],
                "before_sent": row[6]
            }
        return None

    def update_reminder(self, reminder_id: int, new_datetime: datetime, tz_offset: int = None) -> bool:
        """Обновить время напоминания"""
        conn = self._connect()
        cursor = conn.cursor()
        if tz_offset is not None:
            cursor.execute("""
                UPDATE reminders 
                SET call_datetime = ?, tz_offset = ?, morning_sent = 0, before_sent = 0 
                WHERE id = ?
            """, (new_datetime.strftime("%Y-%m-%d %H:%M"), tz_offset, reminder_id))
        else:
            cursor.execute("""
                UPDATE reminders 
                SET call_datetime = ?, morning_sent = 0, before_sent = 0 
                WHERE id = ?
            """, (new_datetime.strftime("%Y-%m-%d %H:%M"), reminder_id))
        conn.commit()
        conn.close()
        return True

    def delete_reminder(self, reminder_id: int) -> bool:
        """Удалить напоминание"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET is_active = 0 WHERE id = ?", (reminder_id,))
        conn.commit()
        conn.close()
        return True

    def mark_morning_sent(self, reminder_id: int):
        """Отметить утреннее как отправленное"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET morning_sent = 1 WHERE id = ?", (reminder_id,))
        conn.commit()
        conn.close()

    def mark_before_sent(self, reminder_id: int):
        """Отметить за 15 мин как отправленное"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE reminders SET before_sent = 1 WHERE id = ?", (reminder_id,))
        conn.commit()
        conn.close()

    def get_pending_reminders(self) -> list:
        """Получить напоминания для отправки"""
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, chat_id, chat_title, call_datetime, tz_offset, morning_sent, before_sent 
            FROM reminders 
            WHERE is_active = 1 AND (morning_sent = 0 OR before_sent = 0)
        """)
        rows = cursor.fetchall()
        conn.close()
        return [{
            "id": r[0],
            "chat_id": r[1],
            "chat_title": r[2],
            "call_datetime": datetime.strptime(r[3], "%Y-%m-%d %H:%M"),
            "tz_offset": r[4],
            "morning_sent": r[5],
            "before_sent": r[6]
        } for r in rows]


db = Database()