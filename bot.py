"""Telegram-бот с AI-консультантом по солнечным батареям."""
import asyncio
import logging
from collections import defaultdict

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from config import TELEGRAM_BOT_TOKEN, validate_config
from solar_consultant import SolarConsultant

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# История диалога по user_id: список {"role": "user"|"assistant", "content": "..."}
chat_histories: dict[int, list[dict]] = defaultdict(list)
MAX_HISTORY = 20  # храним последние 20 пар сообщений

consultant = SolarConsultant()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /start."""
    await update.message.reply_text(
        "Привет! Я консультант по солнечным батареям. "
        "Задавайте любые вопросы: выбор панелей, расчёт мощности, окупаемость, установка, "
        "инверторы, аккумуляторы, зелёный тариф и т.д.\n\n"
        "Просто напишите сообщение — я отвечу."
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /help."""
    await update.message.reply_text(
        "Примеры вопросов:\n"
        "• Сколько панелей нужно на дом 100 м²?\n"
        "• В чём разница между монокристаллом и поликристаллом?\n"
        "• Как считается окупаемость солнечной станции?\n"
        "• Что такое зелёный тариф?\n"
        "• Какой угол наклона панелей лучше?\n\n"
        "Напишите свой вопрос — отвечу развёрнуто."
    )


async def clear_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Команда /clear — очистить историю диалога."""
    user_id = update.effective_user.id if update.effective_user else 0
    chat_histories[user_id] = []
    await update.message.reply_text("История диалога очищена. Можете начать новый разговор.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Обработка текстовых сообщений — отправка в OpenAI и ответ пользователю."""
    if not update.message or not update.message.text:
        return

    user_id = update.effective_user.id if update.effective_user else 0
    text = update.message.text.strip()

    if not text:
        await update.message.reply_text("Напишите, пожалуйста, текст вопроса.")
        return

    # Пока модель думает — показываем "печатает..."
    await context.bot.send_chat_action(
        chat_id=update.effective_chat.id, action=ChatAction.TYPING
    )

    try:
        history = chat_histories[user_id]
        answer = await consultant.ask(text, history)

        # Обновляем историю
        history.append({"role": "user", "content": text})
        history.append({"role": "assistant", "content": answer})
        if len(history) > MAX_HISTORY * 2:
            chat_histories[user_id] = history[-MAX_HISTORY * 2 :]

        # Telegram ограничивает сообщение ~4096 символами
        if len(answer) > 4000:
            for i in range(0, len(answer), 4000):
                await update.message.reply_text(answer[i : i + 4000])
        else:
            await update.message.reply_text(answer)

    except Exception as e:
        logger.exception("Ошибка при обращении к OpenAI: %s", e)
        await update.message.reply_text(
            "Произошла ошибка при обработке запроса. Проверьте OPENAI_API_KEY и попробуйте позже."
        )


def main() -> None:
    validate_config()
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("clear", clear_history))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
