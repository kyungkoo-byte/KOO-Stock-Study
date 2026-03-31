# KOO-Stock-Study Phase 1 구현 계획

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** KRX 종목 DB + yfinance 지표 계산 + Telegram 봇 핵심 루프 완성 (관심 종목 선택 → 자동 분석 → 체크리스트 → 진입/청산)

**Architecture:** SQLite(SQLAlchemy)로 종목/체크리스트/매매 저장. yfinance + pandas로 지표 계산. python-telegram-bot ConversationHandler로 다단계 플로우. FastAPI는 Phase 2에서 추가.

**Tech Stack:** Python 3.9+, python-telegram-bot 20.x, sqlalchemy 2.x, yfinance, pandas, numpy, python-dotenv

---

## 파일 구조 (Phase 1 완료 시)

```
KOO-Stock-Study/
├── src/
│   ├── __init__.py
│   ├── main.py                    # 봇 진입점
│   ├── data/
│   │   ├── __init__.py
│   │   ├── models.py              # DB 스키마
│   │   ├── storage.py             # CRUD
│   │   ├── collector.py           # yfinance + 지표 계산
│   │   └── krx.py                 # KRX 종목 리스트 관리
│   └── bot/
│       ├── __init__.py
│       ├── checklist.py           # 체크리스트 플로우
│       ├── journal.py             # 진입/청산 플로우
│       └── commands.py            # 단순 명령어 (현황, 도움말)
├── data/
│   ├── krx_stocks.db              # 종목 리스트 (자동 생성)
│   └── koo_stock.db               # 매매 데이터 (자동 생성)
├── docs/
│   └── superpowers/
│       ├── specs/
│       └── plans/
├── .env
├── .env.example
├── .gitignore
└── requirements.txt
```

---

## Task 1: 프로젝트 정리 및 기반 설정

**Files:**
- Modify: `requirements.txt`
- Modify: `.env.example`
- Modify: `.gitignore`

- [ ] **Step 1: requirements.txt 확정**

```
python-telegram-bot==20.7
sqlalchemy==2.0.25
yfinance==0.2.36
pandas>=2.0.0
numpy>=1.24.0
python-dotenv==1.0.0
fastapi==0.109.0
uvicorn==0.27.0
jinja2==3.1.3
requests==2.31.0
```

- [ ] **Step 2: .env.example 확정**

```
TELEGRAM_BOT_TOKEN=여기에_봇_토큰_입력
DATABASE_URL=sqlite:///data/koo_stock.db
KRX_DB_URL=sqlite:///data/krx_stocks.db
DASHBOARD_PORT=8000
```

- [ ] **Step 3: 기존 임시 코드 정리**

기존에 작성된 src/ 코드는 설계가 바뀌었으므로 전체 교체.
```bash
rm -rf src/
mkdir -p src/data src/bot
touch src/__init__.py src/data/__init__.py src/bot/__init__.py
```

- [ ] **Step 4: 패키지 설치 확인**

```bash
.venv/Scripts/pip install -r requirements.txt
```

Expected: 에러 없이 설치 완료

- [ ] **Step 5: Commit**

```bash
git add requirements.txt .env.example .gitignore
git commit -m "chore: Phase 1 기반 설정"
```

---

## Task 2: DB 스키마 (models.py)

**Files:**
- Create: `src/data/models.py`

- [ ] **Step 1: models.py 작성**

```python
# src/data/models.py
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.orm import DeclarativeBase, Session
from datetime import datetime
import os


class Base(DeclarativeBase):
    pass


class Watchlist(Base):
    """관심 종목"""
    __tablename__ = "watchlist"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=False, unique=True)  # 005930.KS
    name = Column(String(100), nullable=False)                 # 삼성전자
    track = Column(String(20), default="훈련")                 # 훈련 / 리서치
    created_at = Column(DateTime, default=datetime.now)
    is_active = Column(Boolean, default=True)


class Checklist(Base):
    """매매 전 체크리스트"""
    __tablename__ = "checklists"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=False)
    name = Column(String(100))
    created_at = Column(DateTime, default=datetime.now)
    # 자동 수집
    current_price = Column(Float)
    change_pct = Column(Float)
    trend = Column(String(20))          # 상승/하락/횡보
    ema20 = Column(Float)
    ema50 = Column(Float)
    macd_signal = Column(String(20))    # 양전환/음전환/중립
    rsi = Column(Float)
    rsi_status = Column(String(20))     # 과매수/과매도/중립
    bb_position = Column(String(20))    # 상단/중단/하단
    atr = Column(Float)
    vol_ratio = Column(Float)
    vol_status = Column(String(20))     # 급증/증가/보합/감소
    candle_pattern = Column(String(50)) # 망치형/장악형/도지/없음
    adx = Column(Float)
    is_sideways = Column(Boolean)
    golden_cross = Column(Boolean)
    death_cross = Column(Boolean)
    # 사용자 입력
    earnings_trend = Column(String(20))
    sector_mood = Column(Text)
    macro_context = Column(Text)
    catalyst_type = Column(String(30))
    catalyst_detail = Column(Text)
    emotion = Column(String(30))
    stop_loss = Column(Float)
    target_price = Column(Float)


class Trade(Base):
    """매매 일지"""
    __tablename__ = "trades"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=False)
    name = Column(String(100))
    direction = Column(String(10), default="매수")
    entry_price = Column(Float)
    quantity = Column(Integer)
    stop_loss = Column(Float)
    target_price = Column(Float)
    exit_price = Column(Float, nullable=True)
    pnl = Column(Float, nullable=True)
    status = Column(String(20), default="open")  # open / closed
    entry_at = Column(DateTime, default=datetime.now)
    exit_at = Column(DateTime, nullable=True)
    retrospective = Column(Text, nullable=True)


class Note(Base):
    """리서치 노트"""
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=True)
    note_type = Column(String(20))  # study / market / research
    content = Column(Text, nullable=False)
    tags = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.now)


def get_engine(url: str = None):
    os.makedirs("data", exist_ok=True)
    url = url or os.getenv("DATABASE_URL", "sqlite:///data/koo_stock.db")
    return create_engine(url)


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    return engine
```

- [ ] **Step 2: DB 초기화 테스트**

```bash
cd C:\Users\user\Desktop\KOO-Stock-Study
.venv/Scripts/python -c "from src.data.models import init_db; init_db(); print('DB OK')"
```

Expected: `DB OK` + `data/koo_stock.db` 생성

- [ ] **Step 3: Commit**

```bash
git add src/data/models.py src/data/__init__.py
git commit -m "feat: DB 스키마 (Watchlist, Checklist, Trade, Note)"
```

---

## Task 3: KRX 종목 리스트 구축 (krx.py)

**Files:**
- Create: `src/data/krx.py`

- [ ] **Step 1: krx.py 작성**

KRX에서 종목 리스트를 HTTP로 가져와 로컬 SQLite에 저장.

```python
# src/data/krx.py
import requests
import pandas as pd
from sqlalchemy import create_engine, Column, Integer, String, text
from sqlalchemy.orm import DeclarativeBase, Session
import os


class KRXBase(DeclarativeBase):
    pass


class KRXStock(KRXBase):
    __tablename__ = "krx_stocks"
    id = Column(Integer, primary_key=True)
    code = Column(String(10), nullable=False)      # 005930
    name = Column(String(100), nullable=False)     # 삼성전자
    market = Column(String(10))                    # KOSPI / KOSDAQ
    ticker = Column(String(20))                    # 005930.KS


def get_krx_engine():
    os.makedirs("data", exist_ok=True)
    url = os.getenv("KRX_DB_URL", "sqlite:///data/krx_stocks.db")
    return create_engine(url)


def fetch_krx_stocks() -> pd.DataFrame:
    """KRX에서 전체 종목 리스트 가져오기"""
    # KOSPI
    kospi_url = "https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13&marketType=stockMkt"
    # KOSDAQ
    kosdaq_url = "https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13&marketType=kosdaqMkt"

    headers = {"User-Agent": "Mozilla/5.0"}
    dfs = []

    for url, market in [(kospi_url, "KOSPI"), (kosdaq_url, "KOSDAQ")]:
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            df = pd.read_html(resp.text, header=0)[0]
            df = df[["회사명", "종목코드"]].copy()
            df.columns = ["name", "code"]
            df["code"] = df["code"].astype(str).str.zfill(6)
            df["market"] = market
            df["ticker"] = df["code"] + (".KS" if market == "KOSPI" else ".KQ")
            dfs.append(df)
        except Exception as e:
            print(f"[KRX] {market} 로드 실패: {e}")

    if not dfs:
        return pd.DataFrame()
    return pd.concat(dfs, ignore_index=True)


def init_krx_db(force_refresh: bool = False):
    """KRX 종목 리스트를 DB에 저장. 이미 있으면 스킵."""
    engine = get_krx_engine()
    KRXBase.metadata.create_all(engine)

    with Session(engine) as session:
        count = session.execute(text("SELECT COUNT(*) FROM krx_stocks")).scalar()
        if count > 0 and not force_refresh:
            print(f"[KRX] 종목 리스트 이미 있음 ({count}개). 스킵.")
            return

    print("[KRX] 종목 리스트 다운로드 중...")
    df = fetch_krx_stocks()
    if df.empty:
        print("[KRX] 다운로드 실패. 오프라인 상태일 수 있습니다.")
        return

    with Session(engine) as session:
        session.execute(text("DELETE FROM krx_stocks"))
        for _, row in df.iterrows():
            session.add(KRXStock(
                code=row["code"], name=row["name"],
                market=row["market"], ticker=row["ticker"]
            ))
        session.commit()
    print(f"[KRX] {len(df)}개 종목 저장 완료")


def search_stocks(query: str, limit: int = 10) -> list[dict]:
    """종목명 또는 코드로 검색"""
    engine = get_krx_engine()
    with Session(engine) as session:
        results = session.execute(
            text("SELECT code, name, market, ticker FROM krx_stocks WHERE name LIKE :q OR code LIKE :q LIMIT :limit"),
            {"q": f"%{query}%", "limit": limit}
        ).fetchall()
    return [{"code": r[0], "name": r[1], "market": r[2], "ticker": r[3]} for r in results]


def get_stock_by_ticker(ticker: str) -> dict | None:
    """ticker로 종목 정보 조회"""
    engine = get_krx_engine()
    with Session(engine) as session:
        result = session.execute(
            text("SELECT code, name, market, ticker FROM krx_stocks WHERE ticker = :ticker"),
            {"ticker": ticker}
        ).fetchone()
    if not result:
        return None
    return {"code": result[0], "name": result[1], "market": result[2], "ticker": result[3]}
```

- [ ] **Step 2: KRX DB 초기화 테스트**

```bash
.venv/Scripts/python -c "
from src.data.krx import init_krx_db, search_stocks
init_krx_db()
results = search_stocks('삼성전자')
print(results)
"
```

Expected: `[{'code': '005930', 'name': '삼성전자', 'market': 'KOSPI', 'ticker': '005930.KS'}]`

- [ ] **Step 3: Commit**

```bash
git add src/data/krx.py
git commit -m "feat: KRX 종목 리스트 DB 구축"
```

---

## Task 4: yfinance 지표 계산 모듈 (collector.py)

**Files:**
- Create: `src/data/collector.py`

- [ ] **Step 1: collector.py 작성**

```python
# src/data/collector.py
import yfinance as yf
import pandas as pd
import numpy as np


def fetch_ohlcv(ticker: str, period: str = "60d") -> pd.DataFrame | None:
    """yfinance에서 OHLCV 데이터 가져오기"""
    try:
        t = yf.Ticker(ticker)
        df = t.history(period=period)
        if df.empty:
            return None
        df.columns = [c.lower() for c in df.columns]
        return df
    except Exception as e:
        print(f"[collector] {ticker} 데이터 오류: {e}")
        return None


def calc_indicators(df: pd.DataFrame) -> dict:
    """OHLCV DataFrame → 지표 딕셔너리"""
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    # 현재가
    current_price = round(close.iloc[-1])
    prev_price = close.iloc[-2]
    change_pct = round((current_price - prev_price) / prev_price * 100, 2)

    # EMA
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()
    if ema20.iloc[-1] > ema50.iloc[-1]:
        trend = "상승"
    elif ema20.iloc[-1] < ema50.iloc[-1]:
        trend = "하락"
    else:
        trend = "횡보"

    # 골든/데드크로스
    golden_cross = bool((ema20.iloc[-2] <= ema50.iloc[-2]) and (ema20.iloc[-1] > ema50.iloc[-1]))
    death_cross = bool((ema20.iloc[-2] >= ema50.iloc[-2]) and (ema20.iloc[-1] < ema50.iloc[-1]))

    # RSI
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain.iloc[-1] / loss.iloc[-1] if loss.iloc[-1] != 0 else 0
    rsi = round(100 - 100 / (1 + rs), 1)
    if rsi >= 70:
        rsi_status = "과매수"
    elif rsi <= 30:
        rsi_status = "과매도"
    else:
        rsi_status = "중립"

    # MACD
    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    macd_signal_line = macd.ewm(span=9, adjust=False).mean()
    hist = macd - macd_signal_line
    if hist.iloc[-2] < 0 and hist.iloc[-1] >= 0:
        macd_signal = "양전환"
    elif hist.iloc[-2] > 0 and hist.iloc[-1] <= 0:
        macd_signal = "음전환"
    else:
        macd_signal = "상승중" if hist.iloc[-1] > 0 else "하락중"

    # 볼린저밴드
    sma20 = close.rolling(20).mean()
    std20 = close.rolling(20).std()
    bb_upper = sma20 + 2 * std20
    bb_lower = sma20 - 2 * std20
    cp = close.iloc[-1]
    if cp >= bb_upper.iloc[-1]:
        bb_position = "상단돌파"
    elif cp <= bb_lower.iloc[-1]:
        bb_position = "하단돌파"
    elif cp > sma20.iloc[-1]:
        bb_position = "중단위"
    else:
        bb_position = "중단아래"

    # ATR
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = round(tr.rolling(14).mean().iloc[-1])

    # 거래량
    vol_avg = volume.rolling(20).mean().iloc[-1]
    vol_ratio = round(volume.iloc[-1] / vol_avg * 100, 1)
    if vol_ratio >= 200:
        vol_status = "급증"
    elif vol_ratio >= 120:
        vol_status = "증가"
    elif vol_ratio >= 80:
        vol_status = "보합"
    else:
        vol_status = "감소"

    # ADX
    up_move = high - high.shift(1)
    down_move = low.shift(1) - low
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index)
    atr_s = tr.rolling(14).mean()
    plus_di = 100 * (plus_dm.rolling(14).mean() / atr_s)
    minus_di = 100 * (minus_dm.rolling(14).mean() / atr_s)
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan))
    adx_val = round(dx.rolling(14).mean().iloc[-1], 1)
    atr_q25 = tr.rolling(20).quantile(0.25).iloc[-1]
    is_sideways = bool(adx_val < 15 and tr.iloc[-1] <= atr_q25)

    # 캔들 패턴
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    body = (c - o).abs()
    upper_shadow = h - pd.concat([o, c], axis=1).max(axis=1)
    lower_shadow = pd.concat([o, c], axis=1).min(axis=1) - l
    total_range = h - l

    patterns = []
    i = -1
    if (lower_shadow.iloc[i] >= body.iloc[i] * 2 and
            upper_shadow.iloc[i] <= body.iloc[i] * 0.5 and
            total_range.iloc[i] > 0):
        patterns.append("망치형")
    if (c.iloc[i] > o.iloc[i] and c.iloc[i-1] < o.iloc[i-1] and
            c.iloc[i] >= o.iloc[i-1] and o.iloc[i] <= c.iloc[i-1]):
        patterns.append("상승장악형")
    if (c.iloc[i] < o.iloc[i] and c.iloc[i-1] > o.iloc[i-1] and
            o.iloc[i] >= c.iloc[i-1] and c.iloc[i] <= o.iloc[i-1]):
        patterns.append("하락장악형")
    if body.iloc[i] <= total_range.iloc[i] * 0.05 and total_range.iloc[i] > 0:
        patterns.append("도지")
    candle_pattern = ", ".join(patterns) if patterns else "없음"

    return {
        "current_price": current_price,
        "change_pct": change_pct,
        "trend": trend,
        "ema20": round(ema20.iloc[-1]),
        "ema50": round(ema50.iloc[-1]),
        "golden_cross": golden_cross,
        "death_cross": death_cross,
        "macd_signal": macd_signal,
        "rsi": rsi,
        "rsi_status": rsi_status,
        "bb_position": bb_position,
        "atr": atr,
        "vol_ratio": vol_ratio,
        "vol_status": vol_status,
        "adx": adx_val,
        "is_sideways": is_sideways,
        "candle_pattern": candle_pattern,
    }


def analyze_stock(ticker: str, name: str = "") -> dict | None:
    """종목 분석 통합 함수"""
    df = fetch_ohlcv(ticker)
    if df is None or len(df) < 30:
        return None
    indicators = calc_indicators(df)
    indicators["ticker"] = ticker
    indicators["name"] = name
    return indicators


def format_bot_summary(data: dict) -> str:
    """봇용 짧은 요약 메시지"""
    change_emoji = "📈" if data["change_pct"] >= 0 else "📉"
    trend_icon = {"상승": "✅", "하락": "❌", "횡보": "➡️"}.get(data["trend"], "➡️")
    vol_icon = "⚠️" if data["vol_status"] in ["급증"] else "✅" if data["vol_status"] == "증가" else "➡️"
    rsi_icon = "⚠️" if data["rsi_status"] == "과매수" else "✅" if data["rsi_status"] == "과매도" else "➡️"
    macd_icon = "✅" if data["macd_signal"] == "양전환" else "❌" if data["macd_signal"] == "음전환" else "➡️"
    sideways_warn = "\n⚠️ 횡보장 — 진입 주의" if data["is_sideways"] else ""
    cross_note = "\n🔔 골든크로스 발생!" if data["golden_cross"] else "\n🔔 데드크로스 발생!" if data["death_cross"] else ""

    return (
        f"📊 {data['name']} ({data['ticker'].replace('.KS','').replace('.KQ','')})"
        f"  {change_emoji} {data['current_price']:,}원 ({data['change_pct']:+.1f}%)\n\n"
        f"추세 {trend_icon} {data['trend']}  |  RSI {rsi_icon} {data['rsi']} {data['rsi_status']}\n"
        f"거래량 {vol_icon} {data['vol_status']}  |  MACD {macd_icon} {data['macd_signal']}\n"
        f"캔들: {data['candle_pattern']}"
        f"{sideways_warn}{cross_note}\n\n"
        f"👉 상세 해설은 대시보드에서 확인\n"
        f"손절 권장폭: ±{data['atr']:,}원 (ATR 기준)"
    )
```

- [ ] **Step 2: 지표 계산 테스트**

```bash
.venv/Scripts/python -c "
from src.data.collector import analyze_stock, format_bot_summary
data = analyze_stock('005930.KS', '삼성전자')
print(format_bot_summary(data))
"
```

Expected: 삼성전자 분석 요약 출력

- [ ] **Step 3: Commit**

```bash
git add src/data/collector.py
git commit -m "feat: yfinance 지표 계산 모듈 (ATR/ADX/RSI/MACD/볼린저/캔들)"
```

---

## Task 5: storage.py (CRUD)

**Files:**
- Create: `src/data/storage.py`

- [ ] **Step 1: storage.py 작성**

```python
# src/data/storage.py
from sqlalchemy.orm import Session
from .models import Watchlist, Checklist, Trade, Note, get_engine
from datetime import datetime

_engine = None

def get_session_engine():
    global _engine
    if _engine is None:
        _engine = get_engine()
    return _engine


def get_watchlist() -> list[Watchlist]:
    with Session(get_session_engine()) as s:
        items = s.query(Watchlist).filter(Watchlist.is_active == True).order_by(Watchlist.created_at).all()
        s.expunge_all()
        return items


def add_to_watchlist(ticker: str, name: str, track: str = "훈련") -> Watchlist:
    with Session(get_session_engine()) as s:
        existing = s.query(Watchlist).filter(Watchlist.ticker == ticker).first()
        if existing:
            existing.is_active = True
            s.commit()
            s.refresh(existing)
            return existing
        item = Watchlist(ticker=ticker, name=name, track=track)
        s.add(item)
        s.commit()
        s.refresh(item)
        return item


def remove_from_watchlist(ticker: str):
    with Session(get_session_engine()) as s:
        item = s.query(Watchlist).filter(Watchlist.ticker == ticker).first()
        if item:
            item.is_active = False
            s.commit()


def save_checklist(data: dict) -> Checklist:
    with Session(get_session_engine()) as s:
        checklist = Checklist(**data)
        s.add(checklist)
        s.commit()
        s.refresh(checklist)
        return checklist


def save_trade(data: dict) -> Trade:
    with Session(get_session_engine()) as s:
        trade = Trade(**data)
        s.add(trade)
        s.commit()
        s.refresh(trade)
        return trade


def close_trade(trade_id: int, exit_price: float, retrospective: str = None) -> Trade | None:
    with Session(get_session_engine()) as s:
        trade = s.get(Trade, trade_id)
        if not trade:
            return None
        trade.exit_price = exit_price
        trade.exit_at = datetime.now()
        trade.status = "closed"
        if trade.entry_price:
            trade.pnl = round((exit_price - trade.entry_price) / trade.entry_price * 100, 2)
        if retrospective:
            trade.retrospective = retrospective
        s.commit()
        s.refresh(trade)
        return trade


def get_open_trades() -> list[Trade]:
    with Session(get_session_engine()) as s:
        trades = s.query(Trade).filter(Trade.status == "open").all()
        s.expunge_all()
        return trades


def get_recent_trades(limit: int = 10) -> list[Trade]:
    with Session(get_session_engine()) as s:
        trades = s.query(Trade).order_by(Trade.entry_at.desc()).limit(limit).all()
        s.expunge_all()
        return trades


def save_note(note_type: str, content: str, ticker: str = None, tags: str = None) -> Note:
    with Session(get_session_engine()) as s:
        note = Note(note_type=note_type, content=content, ticker=ticker, tags=tags)
        s.add(note)
        s.commit()
        return note
```

- [ ] **Step 2: Commit**

```bash
git add src/data/storage.py
git commit -m "feat: CRUD storage 모듈"
```

---

## Task 6: Telegram 봇 — 체크리스트 플로우 (checklist.py)

**Files:**
- Create: `src/bot/checklist.py`

- [ ] **Step 1: checklist.py 작성**

```python
# src/bot/checklist.py
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, CallbackQueryHandler, filters
from src.data.storage import get_watchlist, save_checklist
from src.data.collector import analyze_stock, format_bot_summary

SELECT_STOCK, CONFIRM_DATA, EARNINGS, SECTOR, MACRO, CATALYST_TYPE, CATALYST_DETAIL, EMOTION, STOP_LOSS, TARGET = range(10)


async def start_checklist(update: Update, context: ContextTypes.DEFAULT_TYPE):
    watchlist = get_watchlist()
    if not watchlist:
        await update.message.reply_text(
            "관심 종목이 없습니다.\n웹 대시보드에서 종목을 먼저 추가해주세요.\n\n또는 /watch 종목코드 로 추가하세요.\n예) /watch 005930"
        )
        return ConversationHandler.END

    msg = "📋 체크리스트를 시작할 종목을 선택하세요:\n\n"
    keyboard = []
    for i, item in enumerate(watchlist, 1):
        msg += f"{i}. {item.name} ({item.ticker.replace('.KS','').replace('.KQ','')})\n"
        keyboard.append([f"{i}. {item.name}"])

    context.user_data["watchlist"] = watchlist
    await update.message.reply_text(
        msg + "\n번호를 입력하세요 (예: 1)\n/cancel 로 취소",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return SELECT_STOCK


async def select_stock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    # 번호 또는 "1. 삼성전자" 형태 모두 처리
    try:
        idx = int(text.split(".")[0].strip()) - 1
        watchlist = context.user_data["watchlist"]
        selected = watchlist[idx]
    except (ValueError, IndexError):
        await update.message.reply_text("올바른 번호를 입력해주세요.")
        return SELECT_STOCK

    await update.message.reply_text(
        f"🔍 {selected.name} 데이터 조회 중...",
        reply_markup=ReplyKeyboardRemove()
    )
    data = analyze_stock(selected.ticker, selected.name)
    if not data:
        await update.message.reply_text("❌ 데이터를 가져올 수 없습니다. 잠시 후 다시 시도해주세요.")
        return ConversationHandler.END

    context.user_data["analysis"] = data
    summary = format_bot_summary(data)
    keyboard = [["✅ 체크리스트 진행", "❌ 취소"]]
    await update.message.reply_text(
        summary,
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return CONFIRM_DATA


async def confirm_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if "취소" in update.message.text:
        return await cancel(update, context)
    keyboard = [["개선", "보합", "악화"]]
    await update.message.reply_text(
        "💰 최근 실적 방향?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return EARNINGS


async def get_earnings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["earnings_trend"] = update.message.text
    await update.message.reply_text(
        "🏭 섹터 분위기를 간단히\n(예: 반도체 상승 사이클, 없으면 '-')",
        reply_markup=ReplyKeyboardRemove()
    )
    return SECTOR


async def get_sector(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["sector_mood"] = update.message.text
    await update.message.reply_text("🌍 거시 환경 메모\n(예: 금리 동결, 원달러 1350, 없으면 '-')")
    return MACRO


async def get_macro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["macro_context"] = update.message.text
    keyboard = [["차트", "뉴스", "재료", "기타"]]
    await update.message.reply_text(
        "🎯 진입 이유 카테고리?",
        reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True)
    )
    return CATALYST_TYPE


async def get_catalyst_type(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["catalyst_type"] = update.message.text
    await update.message.reply_text(
        "📝 진입 이유를 구체적으로",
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
    d = context.user_data["analysis"]
    await update.message.reply_text(
        f"🛑 손절가? (숫자만)\nATR 기준 권장: {d['current_price'] - d['atr']:,}원",
        reply_markup=ReplyKeyboardRemove()
    )
    return STOP_LOSS


async def get_stop_loss(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["stop_loss"] = float(update.message.text.replace(",", ""))
    d = context.user_data["analysis"]
    await update.message.reply_text(
        f"🎯 목표가? (숫자만)\nATR 기준 권장: {d['current_price'] + d['atr'] * 2:,}원"
    )
    return TARGET


async def get_target(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["target_price"] = float(update.message.text.replace(",", ""))

    d = context.user_data["analysis"]
    ud = context.user_data
    sl = ud["stop_loss"]
    tp = ud["target_price"]
    cp = d["current_price"]
    rr = round((tp - cp) / (cp - sl), 2) if cp > sl > 0 else "-"

    checklist_data = {
        "ticker": d["ticker"], "name": d["name"],
        "current_price": cp, "change_pct": d["change_pct"],
        "trend": d["trend"], "ema20": d["ema20"], "ema50": d["ema50"],
        "macd_signal": d["macd_signal"], "rsi": d["rsi"], "rsi_status": d["rsi_status"],
        "bb_position": d["bb_position"], "atr": d["atr"],
        "vol_ratio": d["vol_ratio"], "vol_status": d["vol_status"],
        "candle_pattern": d["candle_pattern"], "adx": d["adx"],
        "is_sideways": d["is_sideways"], "golden_cross": d["golden_cross"],
        "death_cross": d["death_cross"],
        "earnings_trend": ud["earnings_trend"],
        "sector_mood": ud["sector_mood"], "macro_context": ud["macro_context"],
        "catalyst_type": ud["catalyst_type"], "catalyst_detail": ud["catalyst_detail"],
        "emotion": ud["emotion"], "stop_loss": sl, "target_price": tp,
    }
    save_checklist(checklist_data)

    await update.message.reply_text(
        f"✅ 체크리스트 완료!\n\n"
        f"{d['name']} | {cp:,}원\n"
        f"감정: {ud['emotion']} | 진입이유: [{ud['catalyst_type']}]\n"
        f"손절: {sl:,} | 목표: {tp:,} | R:R ≈ {rr}\n\n"
        f"👉 /entry 로 진입을 기록하세요",
        reply_markup=ReplyKeyboardRemove()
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
```

- [ ] **Step 2: Commit**

```bash
git add src/bot/checklist.py src/bot/__init__.py
git commit -m "feat: 체크리스트 봇 플로우 (관심 종목 선택 → 자동 분석 → 판단 입력)"
```

---

## Task 7: Telegram 봇 — 진입/청산/현황 (journal.py, commands.py)

**Files:**
- Create: `src/bot/journal.py`
- Create: `src/bot/commands.py`

- [ ] **Step 1: journal.py 작성**

```python
# src/bot/journal.py
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes, ConversationHandler, CommandHandler, MessageHandler, filters
from src.data.storage import get_watchlist, save_trade, close_trade, get_open_trades

ENTRY_SELECT, ENTRY_PRICE, ENTRY_QTY = range(3)
CLOSE_SELECT, CLOSE_PRICE, CLOSE_RETRO = range(3, 6)


async def start_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    watchlist = get_watchlist()
    if not watchlist:
        await update.message.reply_text("관심 종목이 없습니다. 웹 대시보드에서 종목을 추가해주세요.")
        return ConversationHandler.END
    msg = "📥 진입할 종목을 선택하세요:\n\n"
    keyboard = []
    for i, item in enumerate(watchlist, 1):
        msg += f"{i}. {item.name}\n"
        keyboard.append([f"{i}. {item.name}"])
    context.user_data["watchlist"] = watchlist
    await update.message.reply_text(msg, reply_markup=ReplyKeyboardMarkup(keyboard, one_time_keyboard=True))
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
    await update.message.reply_text(f"진입가? (숫자만)", reply_markup=ReplyKeyboardRemove())
    return ENTRY_PRICE


async def entry_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["entry_price"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("수량? (주)")
    return ENTRY_QTY


async def entry_qty(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["quantity"] = int(update.message.text.replace(",", ""))
    trade = save_trade({
        "ticker": context.user_data["ticker"],
        "name": context.user_data["name"],
        "entry_price": context.user_data["entry_price"],
        "quantity": context.user_data["quantity"],
        "direction": "매수", "status": "open",
    })
    await update.message.reply_text(
        f"✅ 진입 기록 완료 (ID: {trade.id})\n"
        f"{trade.name} | {trade.entry_price:,.0f}원 × {trade.quantity}주\n\n"
        f"/exit 으로 청산 기록하세요",
        reply_markup=ReplyKeyboardRemove()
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
    await update.message.reply_text(msg)
    return CLOSE_SELECT


async def close_select(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["trade_id"] = int(update.message.text.strip())
    await update.message.reply_text("청산가? (숫자만)")
    return CLOSE_PRICE


async def close_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["exit_price"] = float(update.message.text.replace(",", ""))
    await update.message.reply_text("📝 회고: 이번 매매에서 배운 점은? (없으면 '-')")
    return CLOSE_RETRO


async def close_retro(update: Update, context: ContextTypes.DEFAULT_TYPE):
    retro = update.message.text if update.message.text.strip() != "-" else None
    trade = close_trade(context.user_data["trade_id"], context.user_data["exit_price"], retro)
    if not trade:
        await update.message.reply_text("❌ 해당 ID를 찾을 수 없습니다.")
        return ConversationHandler.END
    emoji = "✅" if (trade.pnl or 0) >= 0 else "❌"
    await update.message.reply_text(
        f"{emoji} 청산 완료\n{trade.name} | {trade.entry_price:,.0f} → {trade.exit_price:,.0f}\n손익: {trade.pnl:+.2f}%",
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
```

- [ ] **Step 2: commands.py 작성**

```python
# src/bot/commands.py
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
        await update.message.reply_text("관심 종목이 없습니다.\n/watch 종목명 으로 추가하세요.")
        return
    msg = "👀 관심 종목\n\n"
    for i, item in enumerate(items, 1):
        msg += f"{i}. {item.name} ({item.ticker.replace('.KS','').replace('.KQ','')})\n"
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
        await update.message.reply_text(f"✅ {r['name']} ({r['code']}) 관심 종목 추가 완료")
        return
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
```

- [ ] **Step 3: Commit**

```bash
git add src/bot/journal.py src/bot/commands.py
git commit -m "feat: 진입/청산/현황/관심종목 봇 명령어"
```

---

## Task 8: main.py 및 최종 통합 테스트

**Files:**
- Create: `src/main.py`

- [ ] **Step 1: main.py 작성**

```python
# src/main.py
import os
from dotenv import load_dotenv
from telegram.ext import ApplicationBuilder
from src.data.models import init_db
from src.data.krx import init_krx_db
from src.bot.checklist import get_checklist_handler
from src.bot.journal import get_entry_handler, get_close_handler
from src.bot.commands import get_command_handlers

load_dotenv()


def main():
    print("🔧 DB 초기화 중...")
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

    print("🤖 KOO Stock Study Bot 시작!")
    print("Telegram에서 /start 를 눌러보세요.")
    app.run_polling()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: 전체 실행 테스트**

```bash
python -m src.main
```

Expected 출력:
```
🔧 DB 초기화 중...
[KRX] 종목 리스트 다운로드 중...
[KRX] 2500개 종목 저장 완료
🤖 KOO Stock Study Bot 시작!
```

- [ ] **Step 3: Telegram 기능 테스트 체크리스트**
  - [ ] `/start` → 명령어 목록 응답
  - [ ] `/watch 삼성전자` → 관심 종목 추가
  - [ ] `/watchlist` → 목록 확인
  - [ ] `/check` → 종목 선택 → 분석 결과 표시 → 체크리스트 완주
  - [ ] `/entry` → 진입 기록
  - [ ] `/status` → 포지션 확인
  - [ ] `/exit` → 청산 기록

- [ ] **Step 4: 최종 커밋**

```bash
git add src/main.py
git commit -m "feat: Phase 1 완성 - KRX + 지표 분석 + Telegram 봇 핵심 루프"
```

---

## Phase 1 완료 기준

- [ ] KRX 종목 DB에 2000개+ 종목 저장
- [ ] `/watch 삼성전자` 로 종목 추가 가능
- [ ] `/check` → 목록 선택 → yfinance 자동 분석 → 체크리스트 저장
- [ ] `/entry` / `/exit` 으로 매매 기록
- [ ] `data/koo_stock.db` 에 데이터 누적 확인
