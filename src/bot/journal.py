from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from src.data.storage import get_watchlist, save_trade, close_trade, get_open_trades

ENTRY_SELECT, ENTRY_PRICE, ENTRY_QTY = range(3)
CLOSE_SELECT, CLOSE_PRICE, CLOSE_RETRO = range(3, 6)


async def start_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    watchlist = get_watchlist()
    if not watchlist:
        await update.message.reply_text(
            "관심 종목이 없습니다.\n/watch 종목명 으로 먼저 추가해주세요."
        )
        return ConversationHandler.END

    msg = "📥 진입할 종목을 선택하세요:\n\n"
    keyboard = []
    for i, item in enumerate(watchlist, 1):
        msg += f"{i}. {item.name}\n"
        keyboard.append([f"{i}. {item.name}"])

    context.user_data["watchlist"] = watchlist
    await update.message.reply_text(
        msg,
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return ENTRY_SELECT


async def entry_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        idx = int(update.message.text.split(".")[0].strip()) - 1
        selected = context.user_data["watchlist"][idx]
        context.user_data["ticker"] = selected.ticker
        context.user_data["name"] = selected.name
    except (ValueError, IndexError):
        await update.message.reply_text("올바른 번호를 입력해주세요.")
        return ENTRY_SELECT

    await update.message.reply_text(
        f"진입가? (숫자만)",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ENTRY_PRICE


async def entry_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["entry_price"] = float(update.message.text.replace(",", ""))
    except ValueError:
        await update.message.reply_text("숫자만 입력해주세요.")
        return ENTRY_PRICE
    await update.message.reply_text("수량? (주)")
    return ENTRY_QTY


async def entry_qty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["quantity"] = int(update.message.text.replace(",", ""))
    except ValueError:
        await update.message.reply_text("정수로 입력해주세요.")
        return ENTRY_QTY

    trade = save_trade({
        "ticker": context.user_data["ticker"],
        "name": context.user_data["name"],
        "entry_price": context.user_data["entry_price"],
        "quantity": context.user_data["quantity"],
        "direction": "매수",
        "status": "open",
    })
    await update.message.reply_text(
        f"✅ 진입 기록 완료 (ID: {trade.id})\n"
        f"{trade.name} | {trade.entry_price:,.0f}원 × {trade.quantity}주\n\n"
        f"/exit 으로 청산을 기록하세요",
        reply_markup=ReplyKeyboardRemove(),
    )
    context.user_data.clear()
    return ConversationHandler.END


async def start_close(update: Update, context: ContextTypes.DEFAULT_TYPE):
    trades = get_open_trades()
    if not trades:
        await update.message.reply_text("열린 포지션이 없습니다.")
        return ConversationHandler.END

    msg = "📤 청산할 매매 ID를 입력하세요:\n\n"
    for t in trades:
        msg += f"ID {t.id}: {t.name} | {t.entry_price:,.0f}원 × {t.quantity}주\n"
        msg += f"   진입: {t.entry_at.strftime('%m/%d %H:%M')}\n\n"
    await update.message.reply_text(msg)
    return CLOSE_SELECT


async def close_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["trade_id"] = int(update.message.text.strip())
    except ValueError:
        await update.message.reply_text("ID 숫자를 입력해주세요.")
        return CLOSE_SELECT
    await update.message.reply_text("청산가? (숫자만)")
    return CLOSE_PRICE


async def close_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["exit_price"] = float(update.message.text.replace(",", ""))
    except ValueError:
        await update.message.reply_text("숫자만 입력해주세요.")
        return CLOSE_PRICE
    await update.message.reply_text("📝 회고: 이번 매매에서 배운 점은? (없으면 -)")
    return CLOSE_RETRO


async def close_retro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    retro = update.message.text.strip()
    retro = retro if retro != "-" else None
    trade = close_trade(context.user_data["trade_id"], context.user_data["exit_price"], retro)
    if not trade:
        await update.message.reply_text("❌ 해당 ID를 찾을 수 없습니다.")
        return ConversationHandler.END

    pnl = trade.pnl or 0
    emoji = "✅" if pnl >= 0 else "❌"
    await update.message.reply_text(
        f"{emoji} 청산 완료\n"
        f"{trade.name} | {trade.entry_price:,.0f} → {trade.exit_price:,.0f}\n"
        f"손익: {pnl:+.2f}%",
        reply_markup=ReplyKeyboardRemove(),
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("취소됐습니다.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


def get_entry_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("entry", start_entry)],
        states={
            ENTRY_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, entry_select)],
            ENTRY_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, entry_price)],
            ENTRY_QTY: [MessageHandler(filters.TEXT & ~filters.COMMAND, entry_qty)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )


def get_close_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("exit", start_close)],
        states={
            CLOSE_SELECT: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_select)],
            CLOSE_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_price)],
            CLOSE_RETRO: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_retro)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
