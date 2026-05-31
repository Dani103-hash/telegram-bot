import logging

from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "Hello! I'm your autonomous Telegram bot.\n\n"
        "I can:\n"
        "- Respond to messages using AI\n"
        "- Moderate groups (spam detection, ban, mute)\n"
        "- Schedule posts to channels\n"
        "- Welcome new members\n\n"
        "Use /help to see all commands."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    await update.message.reply_text(
        "Bot Commands:\n\n"
        "General:\n"
        "  /start - Welcome message\n"
        "  /help - Show this help\n\n"
        "AI Chat:\n"
        "  Reply to my messages or mention me in a group\n\n"
        "Admin (moderation):\n"
        "  /ban - Ban a user (reply to their message)\n"
        "  /unban - Unban a user\n"
        "  /mute - Mute a user\n"
        "  /unmute - Unmute a user\n"
        "  /unwarn - Clear warnings for a user\n"
        "  /toggleai - Enable/disable AI responses\n"
        "  /togglemod - Enable/disable auto-moderation\n"
        "  /setwelcome <msg> - Set welcome message\n"
        "  /setspam <kw1, kw2> - Set spam keywords\n"
        "  /setaiprompt <prompt> - Set AI personality\n"
        "  /setmodel <provider/model> - Change AI model\n"
        "  /models - List available providers/models\n\n"
        "Admin (scheduling):\n"
        "  /schedule <datetime> <msg> - Schedule a post\n"
        "  /listposts - List scheduled posts\n"
        "  /cancelpost <id> - Cancel a scheduled post"
    )


async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat:
        return

    from bot.database.storage import get_channel_settings
    from bot.services.opencode_client import client

    chat_id = update.effective_chat.id
    settings = await get_channel_settings(chat_id)
    opencode_ok = await client.health_check()
    cfg = await client.get_config()

    ai_status = "ON" if settings.get("ai_enabled") else "OFF"
    mod_status = "ON" if settings.get("moderation_enabled") else "OFF"
    oc_status = "Connected" if opencode_ok else "No API key"
    model = cfg.get("model", "Not set") if cfg else "Not set"

    await update.message.reply_text(
        f"Bot Status:\n"
        f"  AI Chat: {ai_status}\n"
        f"  Moderation: {mod_status}\n"
        f"  Model: {model}\n"
        f"  OpenCode: {oc_status}"
    )
