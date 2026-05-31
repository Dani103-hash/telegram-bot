import asyncio
import logging
import httpx

from bot.config import config

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_BASE_DELAY = 1.0


class OpenCodeClient:
    def __init__(self):
        self.base_url = config.OPENCODE_ZEN_URL.rstrip("/")
        self.api_key = config.OPENCODE_API_KEY
        self.model = config.OPENCODE_ZEN_MODEL
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=config.OPENCODE_TIMEOUT,
            )
        return self._client

    async def health_check(self) -> bool:
        if not self.api_key:
            return False
        return True

    async def set_model(self, model: str) -> bool:
        self.model = model
        return True

    async def get_config(self) -> dict | None:
        return {"model": self.model}

    async def get_providers(self) -> dict | None:
        return {
            "providers": [
                {
                    "id": "zen",
                    "name": "OpenCode Zen",
                    "models": {
                        "deepseek-v4-flash-free": "DeepSeek V4 Flash (Free)",
                        "mimo-v2.5-free": "MiMo-V2.5 (Free)",
                        "nemotron-3-super-free": "Nemotron 3 (Free)",
                        "big-pickle": "Stealth Model (Free)",
                    },
                }
            ],
            "default": {"zen": self.model},
        }

    async def send_message(self, message: str, session_id: str | None = None,
                           system_prompt: str = "", messages: list[dict] | None = None) -> str:
        for attempt in range(MAX_RETRIES):
            try:
                client = await self._get_client()

                if messages is None:
                    messages = []
                    if system_prompt:
                        messages.append({"role": "system", "content": system_prompt})
                    messages.append({"role": "user", "content": message})

                payload = {
                    "model": self.model,
                    "messages": messages,
                }

                resp = await client.post(
                    "/chat/completions",
                    json=payload,
                )

                if resp.status_code == 200:
                    data = resp.json()
                    return self._extract_response(data)

                if resp.status_code >= 500 and attempt < MAX_RETRIES - 1:
                    delay = RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning("Zen API error %s, retrying in %.1fs",
                                   resp.status_code, delay)
                    await asyncio.sleep(delay)
                    continue

                logger.warning("Zen API error: %s - %s", resp.status_code, resp.text[:200])
                return f"[Error: Zen API returned {resp.status_code}]"

            except httpx.ConnectError:
                if attempt < MAX_RETRIES - 1:
                    delay = RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning("Connect error attempt %d, retrying in %.1fs", attempt + 1, delay)
                    await asyncio.sleep(delay)
                    continue
                return "[Error: Cannot connect to OpenCode Zen API]"
            except httpx.ReadTimeout:
                if attempt < MAX_RETRIES - 1:
                    delay = RETRY_BASE_DELAY * (2 ** attempt)
                    logger.warning("Timeout attempt %d, retrying in %.1fs", attempt + 1, delay)
                    await asyncio.sleep(delay)
                    continue
                return "[Error: Zen API timed out]"
            except Exception as e:
                logger.error("Zen API error: %s", e)
                return f"[Error: {e}]"

        return "[Error: Max retries exceeded]"

    def _extract_response(self, data: dict) -> str:
        try:
            choices = data.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                content = message.get("content", "")
                if content:
                    return content
            if "text" in data:
                return str(data["text"])
            if "message" in data:
                msg = data["message"]
                if isinstance(msg, str):
                    return msg
                if isinstance(msg, dict) and "content" in msg:
                    return str(msg["content"])
            return str(data)
        except Exception as e:
            logger.error("Failed to extract response: %s", e)
            return str(data)

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()


client = OpenCodeClient()
