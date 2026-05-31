import logging
from datetime import datetime, timedelta

from telegram.ext import ContextTypes

from bot.database.storage import get_scheduled_posts, remove_scheduled_post

logger = logging.getLogger(__name__)

_sent_posts: dict[int, float] = {}
_SENT_TTL = 120


async def check_scheduled_posts(context: ContextTypes.DEFAULT_TYPE) -> None:
    posts = await get_scheduled_posts()
    now = datetime.now()
    now_ts = now.timestamp()

    for post in posts:
        post_id = post["id"]
        post_time = post.get("post_time", "")
        if not post_time:
            continue

        if post_id in _sent_posts and now_ts - _sent_posts[post_id] < _SENT_TTL:
            continue

        try:
            scheduled = datetime.strptime(post_time, "%Y-%m-%d %H:%M")
        except ValueError:
            try:
                scheduled = datetime.strptime(post_time, "%H:%M").replace(
                    year=now.year, month=now.month, day=now.day
                )
            except ValueError:
                continue

        diff = now - scheduled
        if timedelta(0) <= diff <= timedelta(minutes=2):
            chat_id = post["chat_id"]
            content = post["content"]

            try:
                await context.bot.send_message(chat_id=chat_id, text=content)
                _sent_posts[post_id] = now_ts
                logger.info("Scheduled post %d sent to chat %s", post_id, chat_id)
            except Exception as e:
                logger.error("Failed to send scheduled post %d: %s", post_id, e)

            if not post.get("repeat_interval"):
                await remove_scheduled_post(post_id)
                _sent_posts.pop(post_id, None)
                logger.info("One-time post %d removed", post_id)
