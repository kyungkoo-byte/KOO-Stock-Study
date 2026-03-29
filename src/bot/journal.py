from telegram import Update, ReplyKeyboardRemove
from telegram.ext import (
    ContextTypes, ConversationHandler, CommandHandler,
    MessageHandler, filters
)
from src.data.storage import save_trade, close_trade, get_open_trades

ENTRY_TICKER, ENTRY_PRICE, ENTRY_QTY = range(3)
CLOSE_SELECT, CLOSE_PRICE, CLOSE_RETRO = range(3, 6)


# --- 진입 ---
async def start_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📥 매매 진입 기록\n\n종목 코드? (예: 005930)\n/cancel 로 취소")
    return ENTRY_TICKER


async def entry_ticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ticker"] = update.message.text.strip().upper()
    await update.message.reply_text("진입가? (숫자만, 예: 72000)")
    return ENTRY_PRICE


async def entry_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["entry_price"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("수량? (주)")
    return ENTRY_QTY


async def entry_qty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["quantity"] = int(update.message.text.replace(",", ""))
    trade = save_trade({
        "ticker": context.user_data["ticker"],
        "entry_price": context.user_data["entry_price"],
        "quantity": context.user_data["quantity"],
        "direction": "매수",
        "status": "open",
    })
    await update.message.reply_text(
        f"✅ 진입 기록 완료 (ID: {trade.id})\n"
        f"{trade.ticker} | {trade.entry_price:,.0f}원 × {trade.quantity}주\n\n"
        f"청산 시 /청산 으로 기록하세요",
        reply_markup=ReplyKeyboardRemove()
    )
    context.user_data.clear()
    return ConversationHandler.END


# --- 청산 ---
async def start_close(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = get_open_trades()
    if not trades:
        await update.message.reply_text("현재 열린 포지션이 없습니다.")
        return ConversationHandler.END
    msg = "📤 청산할 매매 ID를 입력하세요:\n\n"
    for t in trades:
        msg += f"ID {t.id}: {t.ticker} | {t.entry_price:,.0f}원 × {t.quantity}주\n"
    msg += "\n/cancel 로 취소"
    await update.message.reply_text(msg)
    return CLOSE_SELECT


async def close_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["trade_id"] = int(update.message.text.strip())
    await update.message.reply_text("청산가? (숫자만)")
    return CLOSE_PRICE


async def close_price_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["exit_price"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("📝 회고: 이번 매매에서 배운 점은? (없으면 '없음')")
    return CLOSE_RETRO


async def close_retro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    retro = None if text.strip() == "없음" else text
    trade = close_trade(
        context.user_data["trade_id"],
        context.user_data["exit_price"],
        retro
    )
    if not trade:
        await update.message.reply_text("❌ 해당 ID의 매매를 찾을 수 없습니다.")
        return ConversationHandler.END

    emoji = "✅" if (trade.pnl or 0) >= 0 else "❌"
    await update.message.reply_text(
        f"{emoji} 청산 완료\n\n"
        f"{trade.ticker} | 진입 {trade.entry_price:,.0f} → 청산 {trade.exit_price:,.0f}\n"
        f"손익: {trade.pnl:+.2f}%",
        reply_markup=ReplyKeyboardRemove()
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("취소됐습니다.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


def get_entry_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("매매", start_entry)],
        states={
            ENTRY_TICKER: [MessageHandler(filters.TEXT & ~filters.COMMAND, entry_ticker)],
            ENTRY_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, entry_price)],
            ENTRY_QTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, entry_qty)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )


def get_close_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("청산", start_close)],
        states={
            CLOSE_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_select)],
            CLOSE_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_price_handler)],
            CLOSE_RETRO: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_retro)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
