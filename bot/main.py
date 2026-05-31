import logging
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
)

from bot.config import config
from bot.database.models import close_db
from bot.handlers.chat import handle_message
from bot.handlers.commands import help_command, start_command, status_command
from bot.handlers.content import cancel_post, list_scheduled, schedule_post
from bot.handlers.moderation import (
    ban_command,
    mute_command,
    set_ai_prompt,
    set_model,
    set_spam_keywords,
    set_welcome,
    toggle_ai,
    toggle_moderation,
    unban_command,
    list_models,
    unmute_command,
    unwarn_command,
)
from bot.services.moderation import check_spam, handle_new_member
from bot.services.opencode_client import client
from bot.services.scheduler import check_scheduled_posts

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
)
logger = logging.getLogger(__name__)


async def post_init(application: Application) -> None:
    logger.info("Bot starting up...")

    if not config.OPENCODE_API_KEY:
        logger.warning("OPENCODE_API_KEY is not set. AI features will not work.")

    oc_ok = await client.health_check()
    if oc_ok:
        logger.info("OpenCode Zen API configured at %s (model: %s)", config.OPENCODE_ZEN_URL, config.OPENCODE_ZEN_MODEL)
    else:
        logger.warning("OpenCode Zen API key not configured. AI features will return errors.")

    for admin_id in config.BOT_ADMINS:
        try:
            await application.bot.send_message(
                chat_id=admin_id,
                text="Bot is online and ready! Send me a message to test.",
            )
            logger.info("Startup notification sent to admin %s", admin_id)
        except Exception as e:
            logger.warning("Could not notify admin %s: %s", admin_id, e)

    job_queue = application.job_queue
    if job_queue:
        job_queue.run_repeating(
            check_scheduled_posts,
            interval=60,
            first=10,
        )
        logger.info("Scheduler started (checking every 60s)")


async def post_shutdown(application: Application) -> None:
    logger.info("Bot shutting down...")
    await client.close()
    await close_db()


async def spam_handler(update, context):
    return await check_spam(update, context)


async def spam_handler(update, context):
    return await check_spam(update, context)


def main() -> None:
    if not config.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set!")
        return

    app = (
        Application.builder()
        .token(config.TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("status", status_command))

    app.add_handler(CommandHandler("ban", ban_command))
    app.add_handler(CommandHandler("unban", unban_command))
    app.add_handler(CommandHandler("mute", mute_command))
    app.add_handler(CommandHandler("unmute", unmute_command))
    app.add_handler(CommandHandler("unwarn", unwarn_command))
    app.add_handler(CommandHandler("toggleai", toggle_ai))
    app.add_handler(CommandHandler("togglemod", toggle_moderation))
    app.add_handler(CommandHandler("setwelcome", set_welcome))
    app.add_handler(CommandHandler("setspam", set_spam_keywords))
    app.add_handler(CommandHandler("setaiprompt", set_ai_prompt))
    app.add_handler(CommandHandler("setmodel", set_model))
    app.add_handler(CommandHandler("models", list_models))

    app.add_handler(CommandHandler("schedule", schedule_post))
    app.add_handler(CommandHandler("listposts", list_scheduled))
    app.add_handler(CommandHandler("cancelpost", cancel_post))

    app.add_handler(
        MessageHandler(filters.StatusUpdate.NEW_CHAT_MEMBERS, handle_new_member)
    )

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message),
        group=1,
    )
    app.add_handler(
        MessageHandler(filters.TEXT | filters.CAPTION, spam_handler),
        group=2,
    )

    logger.info("Bot is starting (polling mode)...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
