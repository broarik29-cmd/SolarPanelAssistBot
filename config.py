"""Конфигурация бота из переменных окружения."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Загружаем .env из папки проекта (не зависит от текущей рабочей директории)
_project_dir = Path(__file__).resolve().parent
load_dotenv(_project_dir / ".env")

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")


def validate_config() -> None:
    """Проверяет наличие обязательных переменных."""
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError(
            "TELEGRAM_BOT_TOKEN не задан. Скопируйте .env.example в .env и укажите токен."
        )
    if not OPENAI_API_KEY:
        raise ValueError(
            "OPENAI_API_KEY не задан. Скопируйте .env.example в .env и укажите ключ OpenAI."
        )
