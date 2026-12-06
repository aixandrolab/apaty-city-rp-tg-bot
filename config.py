import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    bot_name: str = "ApatyCity RP"
    version: str = "1.0.1"
    author: str = "Alexander Suvorov"
    author_github: str = "https://github.com/aixandrolab"
    repository: str = "https://github.com/aixandrolab/apaty-city-rp-tg-bot"
    license: str = "BSD 3-Clause"


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise ValueError("BOT_TOKEN не найден в переменных окружения (.env)")
    return Config(bot_token=token)
