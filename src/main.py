import os
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler
from src.data.models import init_db
from src.bot.checklist import get_checklist_handler
from src.bot.journal import get_entry_handler, get_close_handler
from src.bot.commands import cmd_start, cmd_status, cmd_recent

load_dotenv()


def main():
    init_db()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN이 .env 파일에 없습니다.")

    app = ApplicationBuilder().token(token).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("도움말", cmd_start))
    app.add_handler(CommandHandler("현황", cmd_status))
    app.add_handler(CommandHandler("최근", cmd_recent))
    app.add_handler(get_checklist_handler())
    app.add_handler(get_entry_handler())
    app.add_handler(get_close_handler())

    print("🤖 KOO Stock Study Bot 시작")
    app.run_polling()


if __name__ == "__main__":
    main()
