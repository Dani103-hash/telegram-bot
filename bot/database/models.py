import aiosqlite

from bot.config import config

_db: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    global _db
    if _db is None:
        import os
        os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
        _db = await aiosqlite.connect(config.DB_PATH)
        _db.row_factory = aiosqlite.Row
        await _create_tables(_db)
    return _db


async def close_db() -> None:
    global _db
    if _db:
        await _db.close()
        _db = None


async def _create_tables(db: aiosqlite.Connection) -> None:
    await db.executescript(
        """
        CREATE TABLE IF NOT EXISTS channel_settings (
            chat_id INTEGER PRIMARY KEY,
            ai_enabled INTEGER DEFAULT 1,
            moderation_enabled INTEGER DEFAULT 1,
            welcome_enabled INTEGER DEFAULT 1,
            ai_system_prompt TEXT DEFAULT '',
            spam_keywords TEXT DEFAULT '',
            welcome_message TEXT DEFAULT '',
            max_warnings INTEGER DEFAULT 3
        );

        CREATE TABLE IF NOT EXISTS scheduled_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            post_time TEXT NOT NULL,
            repeat_interval TEXT DEFAULT '',
            is_active INTEGER DEFAULT 1,
            created_by INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS user_warnings (
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            warnings INTEGER DEFAULT 0,
            is_muted INTEGER DEFAULT 0,
            is_banned INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id)
        );

        CREATE TABLE IF NOT EXISTS conversation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    await db.commit()
