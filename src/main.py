import os
import sys
import io
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder
from src.data.models import init_db
from src.data.krx import init_krx_db
from src.bot.checklist import get_checklist_handler
from src.bot.journal import get_entry_handler, get_close_handler
from src.bot.commands import get_command_handlers

load_dotenv()

# Windows 터미널 UTF-8 출력
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


def main():
    print("[*] DB 초기화 중...")
    init_db()
    init_krx_db()

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError(".env 파일에 TELEGRAM_BOT_TOKEN을 입력해주세요.")

    app = ApplicationBuilder().token(token).build()

    for handler in get_command_handlers():
        app.add_handler(handler)
    app.add_handler(get_checklist_handler())
    app.add_handler(get_entry_handler())
    app.add_handler(get_close_handler())

    print("[*] KOO Stock Study Bot 시작!")
    print("[*] Telegram에서 /start 를 눌러보세요.")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
