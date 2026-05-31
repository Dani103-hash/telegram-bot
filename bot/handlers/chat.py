import logging
import time

from telegram import Update
from telegram.ext import ContextTypes
from telegram.error import TelegramError

from bot.config import config
from bot.database.storage import (
    add_conversation,
    get_channel_settings,
    get_conversation,
)
from bot.services.opencode_client import client
from bot.utils.helpers import truncate

logger = logging.getLogger(__name__)

_last_ai_call: dict[str, float] = {}
_RATE_LIMIT_TTL = 300


def _evict_rate_limits(now: float) -> None:
    expired = [k for k, v in _last_ai_call.items() if now - v > _RATE_LIMIT_TTL]
    for k in expired:
        del _last_ai_call[k]


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        logger.debug("handle_message: missing message/chat/user")
        return

    msg = update.message
    text = msg.text
    if not text or text.startswith("/"):
        logger.debug("handle_message: no text or command")
        return

    chat_id = update.effective_chat.id
    user_id = update.effective_user.id

    if user_id == context.bot.id:
        logger.debug("handle_message: message from bot itself")
        return

    settings = await get_channel_settings(chat_id)
    if not settings.get("ai_enabled"):
        logger.debug("handle_message: ai disabled for chat %s", chat_id)
        return

    rate_key = f"{chat_id}:{user_id}"
    now = time.time()
    last = _last_ai_call.get(rate_key, 0)
    if now - last < config.AI_RATE_LIMIT_SECONDS:
        logger.debug("handle_message: rate limited")
        return
    _last_ai_call[rate_key] = now

    if len(_last_ai_call) > 1000:
        _evict_rate_limits(now)

    try:
        msg_text = text.strip()
        if not msg_text:
            return

        history = await get_conversation(chat_id, user_id, limit=6)
        history.append({"role": "user", "content": msg_text})

        system_prompt = settings.get("ai_system_prompt") or config.DEFAULT_AI_SYSTEM_PROMPT

        messages = [{"role": "system", "content": system_prompt}] + history

        logger.info("Sending to Zen API: chat=%s, user=%s, msg=%s", chat_id, user_id, msg_text[:50])
        response = await client.send_message(
            msg_text,
            system_prompt=system_prompt,
            messages=messages,
        )
        logger.info("Zen API response received: %s...", response[:80])

        if response.startswith("[Error:"):
            logger.error("Zen API error response: %s", response)
            return

        await add_conversation(chat_id, user_id, "user", msg_text)
        await add_conversation(chat_id, user_id, "assistant", response)

        reply_text = truncate(response, config.MAX_AI_RESPONSE_LENGTH)

        logger.info("Replying to user in chat %s", chat_id)
        try:
            await msg.reply_text(reply_text, parse_mode="Markdown")
        except TelegramError:
            await msg.reply_text(reply_text)

    except Exception as e:
        logger.error("AI handler error: %s", e, exc_info=True)
