# KOO-Stock-Study Phase 1 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 매매 전 체크리스트 + 매매 일지를 Telegram 봇으로 기록하고 간단히 조회하는 핵심 루프 완성

**Architecture:** Telegram 봇(python-telegram-bot) + SQLite(SQLAlchemy) + FastAPI 대시보드. 봇은 ConversationHandler로 다단계 체크리스트 플로우 처리. ngrok으로 외부 접근.

**Tech Stack:** Python 3.11+, python-telegram-bot 20.x, SQLAlchemy 2.x, FastAPI, yfinance, ngrok

---

## Task 1: 프로젝트 기반 설정

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `src/__init__.py`

- [ ] **Step 1: requirements.txt 작성**

```
python-telegram-bot==20.7
sqlalchemy==2.0.25
fastapi==0.109.0
uvicorn==0.27.0
yfinance==0.2.36
python-dotenv==1.0.0
pyngrok==7.0.5
jinja2==3.1.3
aiohttp==3.9.3
```

- [ ] **Step 2: .env.example 작성**

```
TELEGRAM_BOT_TOKEN=여기에_봇_토큰_입력
TELEGRAM_CHAT_ID=여기에_내_채팅ID_입력
DATABASE_URL=sqlite:///data/koo_stock.db
NGROK_AUTHTOKEN=여기에_ngrok_토큰_입력
DASHBOARD_PORT=8000
```

- [ ] **Step 3: .gitignore 작성**

```
.env
data/
__pycache__/
*.pyc
.venv/
*.db
```

- [ ] **Step 4: 패키지 설치**

```bash
python -m venv .venv
source .venv/Scripts/activate  # Windows
pip install -r requirements.txt
```

- [ ] **Step 5: .env 파일 생성 (실제 토큰 입력)**

```bash
cp .env.example .env
# .env 파일에 TELEGRAM_BOT_TOKEN 입력
```

- [ ] **Step 6: Commit**

```bash
git add requirements.txt .env.example .gitignore
git commit -m "chore: 프로젝트 초기 설정"
```

---

## Task 2: DB 스키마 설계

**Files:**
- Create: `src/data/models.py`
- Create: `src/data/storage.py`
- Create: `src/data/__init__.py`

- [ ] **Step 1: models.py 작성**

```python
# src/data/models.py
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, JSON
from sqlalchemy.orm import DeclarativeBase, Session
from datetime import datetime
import os

class Base(DeclarativeBase):
    pass

class Trade(Base):
    """매매 일지"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=False)       # 종목코드 (예: 005930)
    name = Column(String(100))                         # 종목명 (예: 삼성전자)
    direction = Column(String(10))                     # 매수/매도
    entry_price = Column(Float)                        # 진입가
    quantity = Column(Integer)                         # 수량
    stop_loss = Column(Float)                          # 손절가
    target_price = Column(Float)                       # 목표가
    exit_price = Column(Float, nullable=True)          # 청산가
    pnl = Column(Float, nullable=True)                 # 실현 손익 (%)
    status = Column(String(20), default="open")        # open / closed
    entry_at = Column(DateTime, default=datetime.now)
    exit_at = Column(DateTime, nullable=True)
    retrospective = Column(Text, nullable=True)        # 회고

class Checklist(Base):
    """매매 전 체크리스트"""
    __tablename__ = "checklists"

    id = Column(Integer, primary_key=True)
    trade_id = Column(Integer, nullable=True)          # 연결된 매매 (nullable: 체크만 할 수도 있음)
    ticker = Column(String(20), nullable=False)
    # 기술적 분석
    trend = Column(String(20))                         # 상승/하락/횡보
    volume = Column(String(20))                        # 증가/보합/감소
    rsi = Column(Float, nullable=True)
    support_resistance = Column(Text, nullable=True)
    # 재무
    earnings_trend = Column(String(20))                # 개선/보합/악화
    valuation = Column(String(20))                     # 저평가/적정/고평가
    # 시장 맥락
    sector_mood = Column(Text, nullable=True)
    macro_context = Column(Text, nullable=True)
    # 촉매
    catalyst_type = Column(String(30))                 # 차트/뉴스/재료/기타
    catalyst_detail = Column(Text, nullable=True)
    # 심리
    emotion = Column(String(30))                       # 확신/기대/FOMO/두려움/기타
    created_at = Column(DateTime, default=datetime.now)

class Note(Base):
    """공부 노트 & 시장 메모"""
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True)
    note_type = Column(String(20))                     # study / market / retrospective
    ticker = Column(String(20), nullable=True)
    title = Column(String(200), nullable=True)
    content = Column(Text, nullable=False)
    tags = Column(String(200), nullable=True)          # 콤마 구분
    created_at = Column(DateTime, default=datetime.now)

def get_engine():
    os.makedirs("data", exist_ok=True)
    url = os.getenv("DATABASE_URL", "sqlite:///data/koo_stock.db")
    return create_engine(url)

def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    return engine
```

- [ ] **Step 2: storage.py 작성**

```python
# src/data/storage.py
from sqlalchemy.orm import Session
from .models import Trade, Checklist, Note, get_engine
from datetime import datetime

engine = get_engine()

def save_checklist(data: dict) -> Checklist:
    with Session(engine) as session:
        checklist = Checklist(**data)
        session.add(checklist)
        session.commit()
        session.refresh(checklist)
        return checklist

def save_trade(data: dict) -> Trade:
    with Session(engine) as session:
        trade = Trade(**data)
        session.add(trade)
        session.commit()
        session.refresh(trade)
        return trade

def close_trade(trade_id: int, exit_price: float, retrospective: str = None) -> Trade:
    with Session(engine) as session:
        trade = session.get(Trade, trade_id)
        if not trade:
            return None
        trade.exit_price = exit_price
        trade.exit_at = datetime.now()
        trade.status = "closed"
        if trade.entry_price:
            trade.pnl = round((exit_price - trade.entry_price) / trade.entry_price * 100, 2)
        if retrospective:
            trade.retrospective = retrospective
        session.commit()
        session.refresh(trade)
        return trade

def get_open_trades() -> list[Trade]:
    with Session(engine) as session:
        return session.query(Trade).filter(Trade.status == "open").all()

def get_recent_trades(limit: int = 10) -> list[Trade]:
    with Session(engine) as session:
        return session.query(Trade).order_by(Trade.entry_at.desc()).limit(limit).all()

def save_note(note_type: str, content: str, ticker: str = None, tags: str = None) -> Note:
    with Session(engine) as session:
        note = Note(note_type=note_type, content=content, ticker=ticker, tags=tags)
        session.add(note)
        session.commit()
        return note
```

- [ ] **Step 3: DB 초기화 확인**

```bash
python -c "from src.data.models import init_db; init_db(); print('DB OK')"
```

Expected: `DB OK` + `data/koo_stock.db` 파일 생성

- [ ] **Step 4: Commit**

```bash
git add src/
git commit -m "feat: DB 스키마 설계 (Trade, Checklist, Note)"
```

---

## Task 3: Telegram 봇 체크리스트 플로우

**Files:**
- Create: `src/bot/checklist.py`
- Create: `src/bot/__init__.py`

- [ ] **Step 1: checklist.py 작성**

```python
# src/bot/checklist.py
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    ContextTypes, ConversationHandler, CommandHandler,
    MessageHandler, filters
)
from src.data.storage import save_checklist

# 대화 상태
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

    # 저장
    data = {k: v for k, v in context.user_data.items()
            if k in ["ticker","trend","volume","rsi","support_resistance",
                     "earnings_trend","valuation","sector_mood","macro_context",
                     "catalyst_type","catalyst_detail","emotion","stop_loss","target_price"]}
    checklist = save_checklist(data)

    rr = round((data["target_price"] - data.get("stop_loss", 0)) /
               (data.get("stop_loss", 1) * 0.01), 2) if data.get("stop_loss") else "-"

    summary = f"""✅ 체크리스트 저장 완료 (ID: {checklist.id})

종목: {data['ticker']}
추세: {data['trend']} | 거래량: {data['volume']} | RSI: {data.get('rsi', '-')}
실적: {data['earnings_trend']} | 밸류: {data['valuation']}
진입이유: [{data['catalyst_type']}] {data['catalyst_detail']}
감정: {data['emotion']}
손절: {data['stop_loss']:,.0f} | 목표: {data['target_price']:,.0f}

👉 이제 /매매 로 진입 기록하세요"""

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
```

- [ ] **Step 2: Commit**

```bash
git add src/bot/
git commit -m "feat: Telegram 체크리스트 ConversationHandler"
```

---

## Task 4: 매매 진입/청산 명령어

**Files:**
- Create: `src/bot/journal.py`

- [ ] **Step 1: journal.py 작성**

```python
# src/bot/journal.py
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from src.data.storage import save_trade, close_trade, get_open_trades

ENTRY_TICKER, ENTRY_PRICE, ENTRY_QTY, CLOSE_SELECT, CLOSE_PRICE, CLOSE_RETRO = range(6)

# --- 진입 ---
async def start_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📥 매매 진입 기록\n\n종목 코드? (예: 005930)")
    return ENTRY_TICKER

async def entry_ticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["ticker"] = update.message.text.strip().upper()
    await update.message.reply_text("진입가? (숫자만)")
    return ENTRY_PRICE

async def entry_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["entry_price"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("수량?")
    return ENTRY_QTY

async def entry_qty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["quantity"] = int(update.message.text)
    trade = save_trade({
        "ticker": context.user_data["ticker"],
        "entry_price": context.user_data["entry_price"],
        "quantity": context.user_data["quantity"],
        "direction": "매수",
        "status": "open"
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
        await update.message.reply_text("열린 포지션이 없습니다.")
        return ConversationHandler.END
    msg = "청산할 매매 ID를 입력하세요:\n\n"
    for t in trades:
        msg += f"ID {t.id}: {t.ticker} | {t.entry_price:,.0f}원 × {t.quantity}주\n"
    await update.message.reply_text(msg)
    return CLOSE_SELECT

async def close_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["trade_id"] = int(update.message.text.strip())
    await update.message.reply_text("청산가? (숫자만)")
    return CLOSE_PRICE

async def close_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["exit_price"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("📝 회고: 이번 매매에서 배운 점은? (없으면 '없음')")
    return CLOSE_RETRO

async def close_retro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    retro = update.message.text if update.message.text != "없음" else None
    trade = close_trade(
        context.user_data["trade_id"],
        context.user_data["exit_price"],
        retro
    )
    emoji = "✅" if trade.pnl >= 0 else "❌"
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
    await update.message.reply_text("취소", reply_markup=ReplyKeyboardRemove())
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
            CLOSE_PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_price)],
            CLOSE_RETRO: [MessageHandler(filters.TEXT & ~filters.COMMAND, close_retro)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
```

- [ ] **Step 2: Commit**

```bash
git add src/bot/journal.py
git commit -m "feat: 매매 진입/청산 ConversationHandler"
```

---

## Task 5: 현황 조회 + 메인 봇 실행

**Files:**
- Create: `src/bot/commands.py`
- Create: `src/main.py`

- [ ] **Step 1: commands.py (현황 조회)**

```python
# src/bot/commands.py
from telegram import Update
from telegram.ext import ContextTypes
from src.data.storage import get_open_trades, get_recent_trades

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = """👋 KOO Stock Study Bot

📋 /체크 — 매매 전 체크리스트
📥 /매매 — 진입 기록
📤 /청산 — 청산 기록
📊 /현황 — 포지션 현황
📓 /메모 [내용] — 빠른 메모
❓ /도움말 — 명령어 목록"""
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
```

- [ ] **Step 2: main.py 작성**

```python
# src/main.py
import os
import asyncio
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters
from src.data.models import init_db
from src.bot.checklist import get_checklist_handler
from src.bot.journal import get_entry_handler, get_close_handler
from src.bot.commands import cmd_start, cmd_status, cmd_recent

load_dotenv()

def main():
    init_db()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    app = ApplicationBuilder().token(token).build()

    # 핸들러 등록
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
```

- [ ] **Step 3: 봇 실행 테스트**

```bash
python src/main.py
```

Expected: `🤖 KOO Stock Study Bot 시작` 출력, Telegram에서 /start 명령 응답 확인

- [ ] **Step 4: Commit**

```bash
git add src/bot/commands.py src/main.py
git commit -m "feat: Phase 1 완성 - 체크리스트+매매일지 봇"
```

---

## Phase 1 완료 후 확인 사항

- [ ] `/체크` → 14단계 체크리스트 완주 → DB 저장 확인
- [ ] `/매매` → 진입 기록 → DB 저장 확인
- [ ] `/청산` → 청산가 입력 → PnL 계산 확인
- [ ] `/현황` → 열린 포지션 조회 확인
- [ ] `data/koo_stock.db` 파일에 데이터 쌓이는 것 확인
