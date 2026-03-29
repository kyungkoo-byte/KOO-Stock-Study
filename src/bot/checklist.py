from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ContextTypes, ConversationHandler, CommandHandler,
    MessageHandler, filters
)
from src.data.storage import save_checklist

(TICKER, TREND, VOLUME, RSI, SUPPORT,
 EARNINGS, VALUATION, SECTOR, MACRO,
 CATALYST_TYPE, CATALYST_DETAIL, EMOTION,
 STOP_LOSS, TARGET) = range(14)


async def start_checklist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 매매 전 체크리스트 시작\n\n종목 코드를 입력하세요 (예: 005930)\n/cancel 로 취소"
    )
    return TICKER


async def get_ticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ticker"] = update.message.text.strip().upper()
    keyboard = [["상승", "하락", "횡보"]]
    await update.message.reply_text(
        f"✅ 종목: {context.user_data['ticker']}\n\n📈 현재 추세는?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return TREND


async def get_trend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["trend"] = update.message.text
    keyboard = [["증가", "보합", "감소"]]
    await update.message.reply_text(
        "📊 거래량 (평균 대비)?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return VOLUME


async def get_volume(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["volume"] = update.message.text
    await update.message.reply_text(
        "🔢 RSI 값을 입력하세요 (모르면 '없음')",
        reply_markup=ReplyKeyboardRemove()
    )
    return RSI


async def get_rsi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    context.user_data["rsi"] = float(text) if text not in ["없음", "-"] else None
    await update.message.reply_text("📍 지지/저항 위치를 간단히 적어주세요 (예: 70,000원 지지)")
    return SUPPORT


async def get_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["support_resistance"] = update.message.text
    keyboard = [["개선", "보합", "악화"]]
    await update.message.reply_text(
        "💰 최근 실적 방향?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return EARNINGS


async def get_earnings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["earnings_trend"] = update.message.text
    keyboard = [["저평가", "적정", "고평가"]]
    await update.message.reply_text(
        "⚖️ 밸류에이션 체감?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return VALUATION


async def get_valuation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["valuation"] = update.message.text
    await update.message.reply_text(
        "🏭 섹터 분위기를 간단히 (예: 반도체 상승 사이클)",
        reply_markup=ReplyKeyboardRemove()
    )
    return SECTOR


async def get_sector(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["sector_mood"] = update.message.text
    await update.message.reply_text("🌍 거시 환경 메모 (예: 금리 동결, 원달러 1350)")
    return MACRO


async def get_macro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["macro_context"] = update.message.text
    keyboard = [["차트", "뉴스", "재료", "기타"]]
    await update.message.reply_text(
        "🎯 진입 이유 (카테고리)?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return CATALYST_TYPE


async def get_catalyst_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["catalyst_type"] = update.message.text
    await update.message.reply_text(
        "📝 진입 이유를 구체적으로 적어주세요",
        reply_markup=ReplyKeyboardRemove()
    )
    return CATALYST_DETAIL


async def get_catalyst_detail(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["catalyst_detail"] = update.message.text
    keyboard = [["확신", "기대", "FOMO", "두려움", "기타"]]
    await update.message.reply_text(
        "🧠 지금 내 감정 상태?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return EMOTION


async def get_emotion(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["emotion"] = update.message.text
    await update.message.reply_text(
        "🛑 손절가를 입력하세요 (숫자만, 예: 68000)",
        reply_markup=ReplyKeyboardRemove()
    )
    return STOP_LOSS


async def get_stop_loss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["stop_loss"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("🎯 목표가를 입력하세요 (숫자만, 예: 78000)")
    return TARGET


async def get_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["target_price"] = float(update.message.text.replace(",", ""))

    keys = ["ticker", "trend", "volume", "rsi", "support_resistance",
            "earnings_trend", "valuation", "sector_mood", "macro_context",
            "catalyst_type", "catalyst_detail", "emotion", "stop_loss", "target_price"]
    data = {k: context.user_data.get(k) for k in keys}
    checklist = save_checklist(data)

    sl = data.get("stop_loss", 0) or 0
    tp = data.get("target_price", 0) or 0
    rr = round((tp - sl) / (sl * 0.01), 2) if sl > 0 else "-"

    summary = (
        f"✅ 체크리스트 저장 완료 (ID: {checklist.id})\n\n"
        f"종목: {data['ticker']}\n"
        f"추세: {data['trend']} | 거래량: {data['volume']} | RSI: {data.get('rsi') or '-'}\n"
        f"실적: {data['earnings_trend']} | 밸류: {data['valuation']}\n"
        f"진입이유: [{data['catalyst_type']}] {data['catalyst_detail']}\n"
        f"감정: {data['emotion']}\n"
        f"손절: {sl:,.0f} | 목표: {tp:,.0f} | R:R ≈ {rr}\n\n"
        f"👉 /매매 로 진입 기록하세요"
    )
    await update.message.reply_text(summary, reply_markup=ReplyKeyboardRemove())
    context.user_data.clear()
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("❌ 체크리스트 취소", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


def get_checklist_handler():
    return ConversationHandler(
        entry_points=[CommandHandler("체크", start_checklist)],
        states={
            TICKER: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_ticker)],
            TREND: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_trend)],
            VOLUME: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_volume)],
            RSI: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_rsi)],
            SUPPORT: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_support)],
            EARNINGS: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_earnings)],
            VALUATION: [MessageHandler(filters.TEXT & ~filters.COMMAND, get_valuation)],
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
