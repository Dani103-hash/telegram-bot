import logging
from datetime import datetime

from telegram import Update
from telegram.ext import ContextTypes

from bot.config import config
from bot.database.storage import (
    add_scheduled_post,
    get_channel_settings,
    get_scheduled_posts,
    remove_scheduled_post,
)
from bot.utils.helpers import is_admin

logger = logging.getLogger(__name__)


async def schedule_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /schedule <YYYY-MM-DD HH:MM> <message>\n"
            "Example: /schedule 2026-06-01 14:30 Hello everyone!"
        )
        return

    time_str = context.args[0]
    try:
        datetime.strptime(time_str, "%Y-%m-%d %H:%M")
    except ValueError:
        await update.message.reply_text(
            "Invalid date format. Use: YYYY-MM-DD HH:MM"
        )
        return

    content = " ".join(context.args[1:])
    chat_id = update.effective_chat.id

    post_id = await add_scheduled_post(
        chat_id=chat_id,
        content=content,
        post_time=time_str,
        created_by=user_id,
    )

    await update.message.reply_text(
        f"Post scheduled for {time_str} (ID: {post_id})."
    )


async def list_scheduled(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    chat_id = update.effective_chat.id
    posts = await get_scheduled_posts(chat_id)

    if not posts:
        await update.message.reply_text("No scheduled posts.")
        return

    lines = ["Scheduled posts:\n"]
    for p in posts:
        lines.append(f"#{p['id']} | {p['post_time']} | {p['content'][:50]}...")
    await update.message.reply_text("\n".join(lines))


async def cancel_post(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /cancelpost <post_id>")
        return

    try:
        post_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("Invalid post ID.")
        return

    await remove_scheduled_post(post_id)
    await update.message.reply_text(f"Post #{post_id} cancelled.")
