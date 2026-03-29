from telegram import Update
from telegram.ext import ContextTypes, CommandHandler
from src.data.storage import get_open_trades, get_recent_trades, get_watchlist, add_to_watchlist
from src.data.krx import search_stocks


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 KOO Stock Study Bot\n\n"
        "📋 /check — 체크리스트 시작\n"
        "📥 /entry — 진입 기록\n"
        "📤 /exit — 청산 기록\n"
        "📊 /status — 포지션 현황\n"
        "📈 /recent — 최근 매매\n"
        "👀 /watchlist — 관심 종목 목록\n"
        "➕ /watch [종목명] — 관심 종목 추가\n"
        "❓ /help — 이 메시지"
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = get_open_trades()
    if not trades:
        await update.message.reply_text("현재 열린 포지션 없음")
        return
    msg = f"📊 열린 포지션 ({len(trades)}개)\n\n"
    for t in trades:
        msg += f"ID {t.id}: {t.name} | {t.entry_price:,.0f}원 × {t.quantity}주\n"
        msg += f"   진입: {t.entry_at.strftime('%m/%d %H:%M')}\n\n"
    await update.message.reply_text(msg)


async def cmd_recent(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = get_recent_trades(5)
    if not trades:
        await update.message.reply_text("매매 기록 없음")
        return
    msg = "📈 최근 매매 5건\n\n"
    for t in trades:
        status = f"{t.pnl:+.2f}%" if t.pnl is not None else "진행중"
        msg += f"{t.name} | {status} | {t.entry_at.strftime('%m/%d')}\n"
    await update.message.reply_text(msg)


async def cmd_watchlist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    items = get_watchlist()
    if not items:
        await update.message.reply_text(
            "관심 종목이 없습니다.\n/watch 종목명 으로 추가하세요."
        )
        return
    msg = "👀 관심 종목\n\n"
    for i, item in enumerate(items, 1):
        code = item.ticker.replace(".KS", "").replace(".KQ", "")
        msg += f"{i}. {item.name} ({code})\n"
    await update.message.reply_text(msg)


async def cmd_watch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("사용법: /watch 삼성전자\n또는 /watch 005930")
        return
    query = " ".join(context.args)
    results = search_stocks(query, limit=5)
    if not results:
        await update.message.reply_text(f"'{query}' 검색 결과가 없습니다.")
        return
    if len(results) == 1:
        r = results[0]
        add_to_watchlist(r["ticker"], r["name"])
        await update.message.reply_text(
            f"✅ {r['name']} ({r['code']}) 관심 종목 추가 완료"
        )
        return
    # 여러 결과
    msg = f"'{query}' 검색 결과:\n\n"
    for i, r in enumerate(results, 1):
        msg += f"{i}. {r['name']} ({r['code']}) [{r['market']}]\n"
    msg += "\n/watch 정확한종목명 으로 다시 입력해주세요."
    await update.message.reply_text(msg)


def get_command_handlers():
    return [
        CommandHandler("start", cmd_start),
        CommandHandler("help", cmd_start),
        CommandHandler("status", cmd_status),
        CommandHandler("recent", cmd_recent),
        CommandHandler("watchlist", cmd_watchlist),
        CommandHandler("watch", cmd_watch),
    ]
