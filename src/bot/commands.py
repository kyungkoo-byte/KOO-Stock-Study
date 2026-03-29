from telegram import Update
from telegram.ext import ContextTypes
from src.data.storage import get_open_trades, get_recent_trades


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "👋 KOO Stock Study Bot\n\n"
        "📋 /체크 — 매매 전 체크리스트\n"
        "📥 /매매 — 진입 기록\n"
        "📤 /청산 — 청산 기록\n"
        "📊 /현황 — 포지션 현황\n"
        "📈 /최근 — 최근 매매 5건\n"
        "❓ /도움말 — 이 메시지"
    )
    await update.message.reply_text(msg)


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = get_open_trades()
    if not trades:
        await update.message.reply_text("현재 열린 포지션 없음")
        return
    msg = f"📊 열린 포지션 ({len(trades)}개)\n\n"
    for t in trades:
        msg += f"ID {t.id}: {t.ticker} | {t.entry_price:,.0f}원 × {t.quantity}주\n"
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
        msg += f"{t.ticker} | {status} | {t.entry_at.strftime('%m/%d')}\n"
    await update.message.reply_text(msg)
