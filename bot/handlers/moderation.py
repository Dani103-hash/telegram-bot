import logging

from telegram import Update
from telegram.ext import ContextTypes

from bot.config import config
from bot.database.storage import (
    get_channel_settings,
    get_user_warnings,
    set_user_status,
    update_channel_settings,
)
from bot.utils.helpers import is_admin

logger = logging.getLogger(__name__)


async def ban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not update.message.reply_to_message or not update.message.reply_to_message.from_user:
        await update.message.reply_text("Reply to a user's message to ban them.")
        return

    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id

    try:
        await context.bot.ban_chat_member(chat_id, target.id)
        await set_user_status(chat_id, target.id, is_banned=1)
        await update.message.reply_text(f"User {target.first_name} has been banned.")
    except Exception as e:
        await update.message.reply_text(f"Failed to ban: {e}")


async def mute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not update.message.reply_to_message or not update.message.reply_to_message.from_user:
        await update.message.reply_text("Reply to a user's message to mute them.")
        return

    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id

    try:
        from telegram import ChatPermissions
        permissions = ChatPermissions(can_send_messages=False)
        await context.bot.restrict_chat_member(chat_id, target.id, permissions)
        await set_user_status(chat_id, target.id, is_muted=1)
        await update.message.reply_text(f"User {target.first_name} has been muted.")
    except Exception as e:
        await update.message.reply_text(f"Failed to mute: {e}")


async def unwarn_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not update.message.reply_to_message or not update.message.reply_to_message.from_user:
        await update.message.reply_text("Reply to a user's message to clear their warnings.")
        return

    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id

    await set_user_status(chat_id, target.id, warnings=0, is_muted=0, is_banned=0)
    await update.message.reply_text(
        f"Warnings cleared for {target.first_name}."
    )


async def unmute_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not update.message.reply_to_message or not update.message.reply_to_message.from_user:
        await update.message.reply_text("Reply to a user's message to unmute them.")
        return

    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id

    try:
        from telegram import ChatPermissions
        permissions = ChatPermissions(
            can_send_messages=True,
            can_send_audios=True,
            can_send_documents=True,
            can_send_photos=True,
            can_send_videos=True,
            can_send_video_notes=True,
            can_send_voice_notes=True,
            can_send_polls=True,
            can_send_other_messages=True,
            can_add_web_page_previews=True,
            can_invite_users=True,
        )
        await context.bot.restrict_chat_member(chat_id, target.id, permissions)
        await set_user_status(chat_id, target.id, is_muted=0)
        await update.message.reply_text(f"User {target.first_name} has been unmuted.")
    except Exception as e:
        await update.message.reply_text(f"Failed to unmute: {e}")


async def unban_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not update.message.reply_to_message or not update.message.reply_to_message.from_user:
        await update.message.reply_text("Reply to a user's message to unban them.")
        return

    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id

    try:
        await context.bot.unban_chat_member(chat_id, target.id)
        await set_user_status(chat_id, target.id, is_banned=0)
        await update.message.reply_text(f"User {target.first_name} has been unbanned.")
    except Exception as e:
        await update.message.reply_text(f"Failed to unban: {e}")


async def toggle_ai(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    chat_id = update.effective_chat.id
    settings = await get_channel_settings(chat_id)
    new_val = 0 if settings.get("ai_enabled") else 1
    await update_channel_settings(chat_id, ai_enabled=new_val)
    status = "enabled" if new_val else "disabled"
    await update.message.reply_text(f"AI chat has been {status}.")


async def toggle_moderation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    chat_id = update.effective_chat.id
    settings = await get_channel_settings(chat_id)
    new_val = 0 if settings.get("moderation_enabled") else 1
    await update_channel_settings(chat_id, moderation_enabled=new_val)
    status = "enabled" if new_val else "disabled"
    await update.message.reply_text(f"Auto-moderation has been {status}.")


async def set_welcome(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /setwelcome <message>\n"
            "Placeholders: {user_name}, {chat_name}"
        )
        return

    chat_id = update.effective_chat.id
    msg = " ".join(context.args)
    await update_channel_settings(chat_id, welcome_message=msg)
    await update.message.reply_text("Welcome message updated.")


async def set_spam_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /setspam <keyword1, keyword2, ...>"
        )
        return

    chat_id = update.effective_chat.id
    keywords = " ".join(context.args)
    await update_channel_settings(chat_id, spam_keywords=keywords)
    await update.message.reply_text("Spam keywords updated.")


async def set_ai_prompt(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not context.args:
        await update.message.reply_text("Usage: /setaiprompt <system prompt>")
        return

    chat_id = update.effective_chat.id
    prompt = " ".join(context.args)
    await update_channel_settings(chat_id, ai_system_prompt=prompt)
    await update.message.reply_text("AI system prompt updated.")


ZEN_MODELS = {
    "deepseek-v4-flash-free": "DeepSeek V4 Flash (Free)",
    "mimo-v2.5-free": "MiMo-V2.5 (Free)",
    "nemotron-3-super-free": "Nemotron 3 (Free)",
    "big-pickle": "Stealth Model (Free)",
}


async def set_model(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    if not context.args:
        await update.message.reply_text(
            "Usage: /setmodel <model_id>\n"
            "Example: /setmodel deepseek-v4-flash-free\n\n"
            "Use /models to see available models."
        )
        return

    model = context.args[0]
    if model not in ZEN_MODELS:
        await update.message.reply_text(
            f"Unknown model: {model}\n"
            f"Available: {', '.join(ZEN_MODELS.keys())}"
        )
        return

    from bot.services.opencode_client import client

    ok = await client.set_model(model)
    if ok:
        await update.message.reply_text(f"Model updated to: {ZEN_MODELS[model]}")
    else:
        await update.message.reply_text(f"Failed to set model: {model}")


async def list_models(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_chat or not update.effective_user:
        return

    user_id = update.effective_user.id
    if not is_admin(user_id, config.BOT_ADMINS):
        await update.message.reply_text("Only admins can use this command.")
        return

    from bot.services.opencode_client import client

    current_config = await client.get_config()
    current_model = current_config.get("model", "deepseek-v4-flash-free") if current_config else "deepseek-v4-flash-free"

    lines = ["Available Zen models:\n"]
    for mid, mname in ZEN_MODELS.items():
        indicator = "  [Active]" if mid == current_model else ""
        lines.append(f"  {mid}{indicator}")
        lines.append(f"    {mname}")
    lines.append("")
    lines.append(f"Current model: {current_model}")
    lines.append("\nUse /setmodel <model_id> to change.")

    await update.message.reply_text("\n".join(lines))
