import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / "config.env")


def _int_list(key: str) -> list[int]:
    raw = os.getenv(key, "")
    return [int(x.strip()) for x in raw.split(",") if x.strip().isdigit()]


class Config:
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    OPENCODE_ZEN_URL: str = os.getenv("OPENCODE_ZEN_URL", "https://opencode.ai/zen/v1")
    OPENCODE_API_KEY: str = os.getenv("OPENCODE_API_KEY", "")
    OPENCODE_ZEN_MODEL: str = os.getenv("OPENCODE_ZEN_MODEL", "deepseek-v4-flash-free")
    BOT_ADMINS: list[int] = _int_list("BOT_ADMINS")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    DEFAULT_AI_SYSTEM_PROMPT: str = os.getenv(
        "DEFAULT_AI_SYSTEM_PROMPT",
        "You are a helpful Telegram bot assistant. Be concise and friendly.",
    )
    AI_RATE_LIMIT_SECONDS: int = int(os.getenv("AI_RATE_LIMIT_SECONDS", "3"))
    MAX_AI_RESPONSE_LENGTH: int = int(os.getenv("MAX_AI_RESPONSE_LENGTH", "4000"))
    OPENCODE_TIMEOUT: float = float(os.getenv("OPENCODE_TIMEOUT", "60"))

    DB_PATH: str = str(Path(__file__).parent.parent / "data" / "bot.db")


config = Config()
