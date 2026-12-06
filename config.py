import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

CHANNEL_URL_PLACEHOLDER = "https://t.me/ApatyCity"


@dataclass(frozen=True)
class Config:
    bot_token: str
    bot_name: str = "ApatyCity RP"
    version: str = "1.1.0"
    author: str = "Alexander Suvorov"
    author_github: str = "https://github.com/aixandrolab"
    repository: str = "https://github.com/aixandrolab/apaty-city-rp-tg-bot"
    license: str = "BSD 3-Clause"
    channel_url: str = CHANNEL_URL_PLACEHOLDER
    tenor_api_key: str = ""
    giphy_api_key: str = ""
    inline_media_mode: str = "both"


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN не найден в переменных окружения (.env)")
    channel_url = os.getenv("CHANNEL_URL") or CHANNEL_URL_PLACEHOLDER
    return Config(
        bot_token=token,
        channel_url=channel_url,
        tenor_api_key=os.getenv("TENOR_API_KEY", ""),
        giphy_api_key=os.getenv("GIPHY_API_KEY", ""),
        inline_media_mode=os.getenv("INLINE_MEDIA_MODE") or "both",
    )
