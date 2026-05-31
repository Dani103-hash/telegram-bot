from bot.database.models import get_db

VALID_CHANNEL_SETTINGS_KEYS = frozenset({
    "ai_enabled", "moderation_enabled", "welcome_enabled",
    "ai_system_prompt", "spam_keywords", "welcome_message", "max_warnings",
})

VALID_USER_STATUS_KEYS = frozenset({"warnings", "is_muted", "is_banned"})


async def get_channel_settings(chat_id: int) -> dict:
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM channel_settings WHERE chat_id = ?", (chat_id,)
    )
    row = await cursor.fetchone()
    if row:
        return dict(row)
    await db.execute("INSERT OR IGNORE INTO channel_settings (chat_id) VALUES (?)", (chat_id,))
    await db.commit()
    return {"chat_id": chat_id, "ai_enabled": 1, "moderation_enabled": 1,
            "welcome_enabled": 1, "ai_system_prompt": "", "spam_keywords": "",
            "welcome_message": "", "max_warnings": 3}


async def update_channel_settings(chat_id: int, **kwargs) -> None:
    db = await get_db()
    for key, value in kwargs.items():
        if key not in VALID_CHANNEL_SETTINGS_KEYS:
            raise ValueError(f"Invalid channel_settings column: {key}")
        await db.execute(
            f"UPDATE channel_settings SET {key} = ? WHERE chat_id = ?",
            (value, chat_id),
        )
    await db.commit()


async def get_scheduled_posts(chat_id: int | None = None) -> list[dict]:
    db = await get_db()
    if chat_id:
        cursor = await db.execute(
            "SELECT * FROM scheduled_posts WHERE chat_id = ? AND is_active = 1",
            (chat_id,),
        )
    else:
        cursor = await db.execute(
            "SELECT * FROM scheduled_posts WHERE is_active = 1"
        )
    rows = await cursor.fetchall()
    return [dict(r) for r in rows]


async def add_scheduled_post(chat_id: int, content: str, post_time: str,
                              repeat_interval: str = "", created_by: int = 0) -> int:
    db = await get_db()
    cursor = await db.execute(
        "INSERT INTO scheduled_posts (chat_id, content, post_time, repeat_interval, created_by) "
        "VALUES (?, ?, ?, ?, ?)",
        (chat_id, content, post_time, repeat_interval, created_by),
    )
    await db.commit()
    return cursor.lastrowid


async def remove_scheduled_post(post_id: int) -> None:
    db = await get_db()
    await db.execute("DELETE FROM scheduled_posts WHERE id = ?", (post_id,))
    await db.commit()


async def get_user_warnings(chat_id: int, user_id: int) -> dict:
    db = await get_db()
    cursor = await db.execute(
        "SELECT * FROM user_warnings WHERE chat_id = ? AND user_id = ?",
        (chat_id, user_id),
    )
    row = await cursor.fetchone()
    if row:
        return dict(row)
    await db.execute(
        "INSERT OR IGNORE INTO user_warnings (chat_id, user_id) VALUES (?, ?)",
        (chat_id, user_id),
    )
    await db.commit()
    return {"chat_id": chat_id, "user_id": user_id, "warnings": 0,
            "is_muted": 0, "is_banned": 0}


async def add_warning(chat_id: int, user_id: int) -> int:
    db = await get_db()
    await get_user_warnings(chat_id, user_id)
    await db.execute(
        "UPDATE user_warnings SET warnings = warnings + 1 "
        "WHERE chat_id = ? AND user_id = ?",
        (chat_id, user_id),
    )
    await db.commit()
    data = await get_user_warnings(chat_id, user_id)
    return data["warnings"]


async def set_user_status(chat_id: int, user_id: int, **kwargs) -> None:
    db = await get_db()
    await get_user_warnings(chat_id, user_id)
    for key, value in kwargs.items():
        if key not in VALID_USER_STATUS_KEYS:
            raise ValueError(f"Invalid user_warnings column: {key}")
        await db.execute(
            f"UPDATE user_warnings SET {key} = ? WHERE chat_id = ? AND user_id = ?",
            (value, chat_id, user_id),
        )
    await db.commit()


async def add_conversation(chat_id: int, user_id: int, role: str, content: str) -> None:
    db = await get_db()
    await db.execute(
        "INSERT INTO conversation_history (chat_id, user_id, role, content) VALUES (?, ?, ?, ?)",
        (chat_id, user_id, role, content),
    )
    await db.commit()
    await _prune_conversation(chat_id, user_id)


MAX_CONVERSATION_HISTORY = 50


async def _prune_conversation(chat_id: int, user_id: int) -> None:
    db = await get_db()
    await db.execute(
        "DELETE FROM conversation_history WHERE id NOT IN "
        "(SELECT id FROM conversation_history WHERE chat_id = ? AND user_id = ? "
        "ORDER BY id DESC LIMIT ?)",
        (chat_id, user_id, MAX_CONVERSATION_HISTORY),
    )
    await db.commit()


async def get_conversation(chat_id: int, user_id: int, limit: int = 10) -> list[dict]:
    db = await get_db()
    cursor = await db.execute(
        "SELECT role, content FROM conversation_history "
        "WHERE chat_id = ? AND user_id = ? ORDER BY id DESC LIMIT ?",
        (chat_id, user_id, limit),
    )
    rows = await cursor.fetchall()
    return [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]
