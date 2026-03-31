import asyncio
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from src.data.storage import get_watchlist, save_checklist
from src.data.collector import analyze_stock, format_bot_summary

SELECT_STOCK, CONFIRM_DATA, EARNINGS, SECTOR, MACRO, CATALYST_TYPE, CATALYST_DETAIL, EMOTION, STOP_LOSS, TARGET = range(10)


async def start_checklist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    watchlist = get_watchlist()
    if not watchlist:
        await update.message.reply_text(
            "관심 종목이 없습니다.\n\n"
            "/watch 삼성전자  으로 추가하세요.\n"
            "또는 웹 대시보드에서 종목을 추가해주세요."
        )
        return ConversationHandler.END

    msg = "📋 체크리스트를 시작할 종목을 선택하세요:\n\n"
    keyboard = []
    for i, item in enumerate(watchlist, 1):
        code = item.ticker.replace(".KS", "").replace(".KQ", "")
        msg += f"{i}. {item.name} ({code})\n"
        keyboard.append([f"{i}. {item.name}"])

    context.user_data["watchlist"] = watchlist
    await update.message.reply_text(
        msg + "\n번호를 입력하세요  (예: 1)\n/cancel 로 취소",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return SELECT_STOCK


async def select_stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    try:
        idx = int(text.split(".")[0].strip()) - 1
        watchlist = context.user_data["watchlist"]
        selected = watchlist[idx]
    except (ValueError, IndexError):
        await update.message.reply_text("올바른 번호를 입력해주세요.")
        return SELECT_STOCK

    await update.message.reply_text(
        f"🔍 {selected.name} 데이터 조회 중...",
        reply_markup=ReplyKeyboardRemove(),
    )
    loop = asyncio.get_event_loop()
    data = await loop.run_in_executor(None, analyze_stock, selected.ticker, selected.name)
    if not data:
        await update.message.reply_text(
            "❌ 데이터를 가져올 수 없습니다. 잠시 후 다시 시도해주세요."
        )
        return ConversationHandler.END

    context.user_data["analysis"] = data
    summary = format_bot_summary(data)
    keyboard = [["✅ 체크리스트 진행", "❌ 취소"]]
    await update.message.reply_text(
        summary,
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return CONFIRM_DATA


async def confirm_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if "취소" in update.message.text:
        return await cancel(update, context)
    keyboard = [["개선", "보합", "악화"]]
    await update.message.reply_text(
        "💰 최근 실적 방향?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return EARNINGS


async def get_earnings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["earnings_trend"] = update.message.text
    await update.message.reply_text(
        "🏭 섹터 분위기를 간단히\n(예: 반도체 상승 사이클 / 없으면 -)",
        reply_markup=ReplyKeyboardRemove(),
    )
    return SECTOR


async def get_sector(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["sector_mood"] = update.message.text
    await update.message.reply_text("🌍 거시 환경 메모\n(예: 금리 동결, 원달러 1350 / 없으면 -)")
    return MACRO


async def get_macro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["macro_context"] = update.message.text
    keyboard = [["차트", "뉴스", "재료", "기타"]]
    await update.message.reply_text(
        "🎯 진입 이유 카테고리?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return CATALYST_TYPE


async def get_catalyst_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["catalyst_type"] = update.message.text
    await update.message.reply_text(
        "📝 진입 이유를 구체적으로",
        reply_markup=ReplyKeyboardRemove(),
    )
    return CATALYST_DETAIL


async def get_catalyst_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["catalyst_detail"] = update.message.text
    keyboard = [["확신", "기대", "FOMO", "두려움", "기타"]]
    await update.message.reply_text(
        "🧠 지금 내 감정 상태?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True, resize_keyboard=True),
    )
    return EMOTION


async def get_emotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["emotion"] = update.message.text
    d = context.user_data["analysis"]
    suggested_sl = d["current_price"] - d["atr"]
    await update.message.reply_text(
        f"🛑 손절가? (숫자만)\nATR 기준 권장: {suggested_sl:,}원",
        reply_markup=ReplyKeyboardRemove(),
    )
    return STOP_LOSS


async def get_stop_loss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["stop_loss"] = float(update.message.text.replace(",", ""))
    except ValueError:
        await update.message.reply_text("숫자만 입력해주세요.")
        return STOP_LOSS
    d = context.user_data["analysis"]
    suggested_tp = d["current_price"] + d["atr"] * 2
    await update.message.reply_text(
        f"🎯 목표가? (숫자만)\nATR 기준 권장: {suggested_tp:,}원"
    )
    return TARGET


async def get_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        context.user_data["target_price"] = float(update.message.text.replace(",", ""))
    except ValueError:
        await update.message.reply_text("숫자만 입력해주세요.")
        return TARGET

    d = context.user_data["analysis"]
    ud = context.user_data
    sl = ud["stop_loss"]
    tp = ud["target_price"]
    cp = d["current_price"]
    risk = cp - sl
    rr = round((tp - cp) / risk, 2) if risk > 0 else "-"

    checklist_data = {
        "ticker": d["ticker"],
        "name": d["name"],
        "current_price": cp,
        "change_pct": d["change_pct"],
        "trend": d["trend"],
        "ema20": d["ema20"],
        "ema50": d["ema50"],
        "macd_signal": d["macd_signal"],
        "rsi": d["rsi"],
        "rsi_status": d["rsi_status"],
        "bb_position": d["bb_position"],
        "atr": d["atr"],
        "vol_ratio": d["vol_ratio"],
        "vol_status": d["vol_status"],
        "candle_pattern": d["candle_pattern"],
        "adx": d["adx"],
        "is_sideways": d["is_sideways"],
        "golden_cross": d["golden_cross"],
        "death_cross": d["death_cross"],
        "earnings_trend": ud["earnings_trend"],
        "sector_mood": ud["sector_mood"],
        "macro_context": ud["macro_context"],
        "catalyst_type": ud["catalyst_type"],
        "catalyst_detail": ud["catalyst_detail"],
        "emotion": ud["emotion"],
        "stop_loss": sl,
        "target_price": tp,
    }
    save_checklist(checklist_data)

    await update.message.reply_text(
        f"✅ 체크리스트 완료!\n\n"
        f"{d['name']} | {cp:,}원\n"
        f"감정: {ud['emotion']}  |  진입이유: [{ud['catalyst_type']}]\n"
        f"손절: {sl:,}  |  목표: {tp:,}  |  R:R ≈ {rr}\n\n"
        f"👉 /entry 로 진입을 기록하세요",
        reply_markup=ReplyKeyboardRemove(),
    )
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ 취소됐습니다.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


def get_checklist_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("check", start_checklist)],
        states={
            SELECT_STOCK: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_stock)],
            CONFIRM_DATA: [MessageHandler(filters.TEXT & ~filters.COMMAND, confirm_data)],
            EARNINGS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_earnings)],
            SECTOR: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_sector)],
            MACRO: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_macro)],
            CATALYST_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_catalyst_type)],
            CATALYST_DETAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_catalyst_detail)],
            EMOTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_emotion)],
            STOP_LOSS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_stop_loss)],
            TARGET: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_target)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
