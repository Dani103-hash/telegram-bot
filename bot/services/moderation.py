import logging
import re

from telegram import Update
from telegram.ext import ContextTypes

from bot.database.storage import (
    add_warning,
    get_channel_settings,
    get_user_warnings,
    set_user_status,
)

logger = logging.getLogger(__name__)

DEFAULT_SPAM_KEYWORDS = [
    "buy now", "click here", "free money", "crypto scam",
    "dm me", "whatsapp", "join my", "earn money",
]

URL_PATTERN = re.compile(r"https?://\S+")
SPAM_PATTERNS = [
    re.compile(r"(.)\1{5,}", re.IGNORECASE),
    re.compile(r"[A-Z\s]{20,}", re.IGNORECASE),
]


async def check_spam(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    if not update.message or not update.effective_chat or not update.effective_user:
        return False

    if update.effective_chat.type == "private":
        return False

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id
    text = update.message.text or update.message.caption or ""

    settings = await get_channel_settings(chat_id)
    if not settings.get("moderation_enabled"):
        return False

    user_data = await get_user_warnings(chat_id, user_id)
    if user_data.get("is_banned"):
        try:
            await update.message.delete()
        except Exception:
            pass
        return True
    if user_data.get("is_muted"):
        try:
            await update.message.delete()
        except Exception:
            pass
        return True

    spam_keywords_raw = settings.get("spam_keywords", "")
    keywords = [k.strip().lower() for k in spam_keywords_raw.split(",") if k.strip()]
    if not keywords:
        keywords = DEFAULT_SPAM_KEYWORDS

    text_lower = text.lower()
    is_spam = False

    for kw in keywords:
        if kw in text_lower:
            is_spam = True
            break

    if not is_spam:
        for pattern in SPAM_PATTERNS:
            if pattern.search(text):
                is_spam = True
                break

    if not is_spam and len(URL_PATTERN.findall(text)) > 3:
        is_spam = True

    if is_spam:
        try:
            await update.message.delete()
        except Exception:
            pass

        max_warnings = settings.get("max_warnings", 3)
        warnings = await add_warning(chat_id, user_id)
        logger.info("Spam detected from user %s in chat %s (warning %d/%d)",
                     user_id, chat_id, warnings, max_warnings)

        if warnings >= max_warnings:
            try:
                await context.bot.ban_chat_member(chat_id, user_id)
                await set_user_status(chat_id, user_id, is_banned=1)
                logger.info("User %s banned from chat %s", user_id, chat_id)
            except Exception as e:
                logger.error("Failed to ban user %s: %s", user_id, e)
        else:
            remaining = max_warnings - warnings
            try:
                await update.effective_chat.send_message(
                    f"Warning {warnings}/{max_warnings} for spam. "
                    f"{remaining} more warning(s) and you will be banned."
                )
            except Exception:
                pass

        return True

    return False


async def handle_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat:
        return

    chat_id = update.effective_chat.id
    settings = await get_channel_settings(chat_id)

    if not settings.get("welcome_enabled"):
        return

    welcome_msg = settings.get("welcome_message", "")
    if not welcome_msg:
        welcome_msg = (
            "Welcome to {chat_name}! I'm the bot assistant here. "
            "Use /help to see available commands."
        )

    for member in update.message.new_chat_members:
        if member.is_bot:
            continue
        chat = update.effective_chat
        name = member.first_name or "there"
        msg = welcome_msg.replace("{chat_name}", chat.title or "this group")
        msg = msg.replace("{user_name}", name)
        try:
            await chat.send_message(msg)
        except Exception as e:
            logger.error("Welcome message failed: %s", e)
