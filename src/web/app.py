import os
from datetime import datetime
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from src.data.storage import (
    get_open_trades, get_watchlist,
    add_to_watchlist, remove_from_watchlist, save_note,
)
from src.data.models import get_engine, Trade, Note, Checklist
from src.data.collector import analyze_stock
from src.data.krx import search_stocks

app = FastAPI(title="KOO Stock Study Dashboard")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))


# ── 헬퍼 ─────────────────────────────────────────────────────────────────────

def _calc_monthly_stats() -> dict:
    now = datetime.now()
    with Session(get_engine()) as s:
        trades = s.query(Trade).filter(Trade.status == "closed", Trade.exit_at != None).all()
        monthly = [
            t for t in trades
            if t.exit_at and t.exit_at.year == now.year and t.exit_at.month == now.month
        ]
        s.expunge_all()
    total = len(monthly)
    if total == 0:
        return {"total": 0, "win_rate": 0.0, "avg_pnl": 0.0}
    wins = sum(1 for t in monthly if t.pnl and t.pnl > 0)
    avg_pnl = round(sum(t.pnl for t in monthly if t.pnl is not None) / total, 2)
    win_rate = round(wins / total * 100, 1)
    return {"total": total, "win_rate": win_rate, "avg_pnl": avg_pnl}


def _calc_signal(indicators: dict) -> str:
    if indicators is None:
        return "yellow"
    score = 0
    if indicators.get("trend") == "상승":
        score += 1
    if indicators.get("trend") == "하락":
        score -= 1
    if indicators.get("rsi_status") == "과매도":
        score += 1
    if indicators.get("rsi_status") == "과매수":
        score -= 1
    if indicators.get("macd_signal") in ("양전환", "상승중"):
        score += 1
    if indicators.get("macd_signal") in ("음전환", "하락중"):
        score -= 1
    if indicators.get("golden_cross"):
        score += 1
    if indicators.get("death_cross"):
        score -= 1
    if indicators.get("is_sideways"):
        score -= 1
    if score >= 2:
        return "green"
    elif score <= -1:
        return "red"
    return "yellow"


SIGNAL_EMOJI = {"green": "✅", "yellow": "⚠️", "red": "❌"}


# ── 라우터 ────────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    open_trades = get_open_trades()
    monthly = _calc_monthly_stats()
    return templates.TemplateResponse("home.html", {
        "request": request,
        "active_page": "home",
        "open_trades": open_trades,
        "monthly": monthly,
    })


@app.get("/stocks", response_class=HTMLResponse)
async def stocks_list(request: Request, q: str = ""):
    watchlist = get_watchlist()
    watchlist_with_signal = []
    for item in watchlist:
        indicators = analyze_stock(item.ticker, item.name)
        signal = _calc_signal(indicators)
        watchlist_with_signal.append({
            "item": item,
            "signal": signal,
            "signal_emoji": SIGNAL_EMOJI[signal],
            "current_price": indicators["current_price"] if indicators else None,
            "change_pct": indicators["change_pct"] if indicators else None,
        })
    search_results = search_stocks(q, limit=10) if q else []
    return templates.TemplateResponse("stocks.html", {
        "request": request,
        "active_page": "stocks",
        "watchlist_with_signal": watchlist_with_signal,
        "search_results": search_results,
        "q": q,
    })


@app.post("/stocks/add")
async def stocks_add(ticker: str = Form(...), name: str = Form(...)):
    add_to_watchlist(ticker, name)
    return RedirectResponse(url="/stocks", status_code=303)


@app.post("/stocks/remove")
async def stocks_remove(ticker: str = Form(...)):
    remove_from_watchlist(ticker)
    return RedirectResponse(url="/stocks", status_code=303)


@app.get("/stocks/{ticker:path}", response_class=HTMLResponse)
async def stock_detail(request: Request, ticker: str):
    real_ticker = ticker.replace("_", ".")
    indicators = analyze_stock(real_ticker)
    if indicators is None:
        # name 없이 다시 시도 (watchlist에서 이름 찾기)
        watchlist = get_watchlist()
        name = next((w.name for w in watchlist if w.ticker == real_ticker), "")
        indicators = analyze_stock(real_ticker, name)
    signal = _calc_signal(indicators)
    stop_loss_suggestion = None
    if indicators and indicators.get("current_price") and indicators.get("atr"):
        stop_loss_suggestion = indicators["current_price"] - indicators["atr"]
    return templates.TemplateResponse("stock_detail.html", {
        "request": request,
        "active_page": "stocks",
        "ticker": real_ticker,
        "indicators": indicators,
        "signal": signal,
        "signal_emoji": SIGNAL_EMOJI[signal],
        "stop_loss_suggestion": stop_loss_suggestion,
    })


@app.get("/research", response_class=HTMLResponse)
async def research(request: Request, ticker_filter: str = ""):
    with Session(get_engine()) as s:
        query = s.query(Note).order_by(Note.created_at.desc())
        if ticker_filter:
            query = query.filter(Note.ticker.ilike(f"%{ticker_filter}%"))
        notes = query.limit(100).all()
        s.expunge_all()
    return templates.TemplateResponse("research.html", {
        "request": request,
        "active_page": "research",
        "notes": notes,
        "ticker_filter": ticker_filter,
    })


@app.post("/research/add")
async def research_add(
    ticker: str = Form(default=""),
    note_type: str = Form(...),
    content: str = Form(...),
    tags: str = Form(default=""),
):
    save_note(
        note_type=note_type,
        content=content,
        ticker=ticker.strip() if ticker.strip() else None,
        tags=tags.strip() if tags.strip() else None,
    )
    return RedirectResponse(url="/research", status_code=303)


# ── 패턴 분석 ─────────────────────────────────────────────────────────────────

def _patterns_data() -> dict:
    """체크리스트 + 매매 데이터를 분석해 패턴 통계 반환"""
    with Session(get_engine()) as s:
        checklists = s.query(Checklist).all()
        closed_trades = s.query(Trade).filter(Trade.status == "closed").all()
        s.expunge_all()

    # ── 월별 PnL ──────────────────────────────────────────────────────────────
    monthly_pnl: dict[str, list[float]] = {}
    for t in closed_trades:
        if t.exit_at and t.pnl is not None:
            key = t.exit_at.strftime("%Y-%m")
            monthly_pnl.setdefault(key, []).append(t.pnl)
    monthly_labels = sorted(monthly_pnl.keys())
    monthly_avg = [round(sum(monthly_pnl[k]) / len(monthly_pnl[k]), 2) for k in monthly_labels]
    monthly_counts = [len(monthly_pnl[k]) for k in monthly_labels]

    # ── 체크리스트와 매매 연결 (ticker + 날짜 근접 매칭) ─────────────────────
    # 체크리스트 created_at 기준으로 같은 날 진입한 trade와 연결
    trade_map: dict[tuple, float] = {}
    for t in closed_trades:
        if t.entry_at and t.pnl is not None:
            key = (t.ticker, t.entry_at.strftime("%Y-%m-%d"))
            trade_map[key] = t.pnl

    def get_pnl(cl: Checklist):
        if not cl.created_at:
            return None
        key = (cl.ticker, cl.created_at.strftime("%Y-%m-%d"))
        return trade_map.get(key)

    # ── 감정별 통계 ───────────────────────────────────────────────────────────
    emotion_stats: dict[str, dict] = {}
    for cl in checklists:
        emotion = cl.emotion or "미입력"
        pnl = get_pnl(cl)
        if emotion not in emotion_stats:
            emotion_stats[emotion] = {"count": 0, "pnls": []}
        emotion_stats[emotion]["count"] += 1
        if pnl is not None:
            emotion_stats[emotion]["pnls"].append(pnl)

    emotion_labels = list(emotion_stats.keys())
    emotion_counts = [emotion_stats[e]["count"] for e in emotion_labels]
    emotion_avg_pnl = [
        round(sum(emotion_stats[e]["pnls"]) / len(emotion_stats[e]["pnls"]), 2)
        if emotion_stats[e]["pnls"] else None
        for e in emotion_labels
    ]
    emotion_win_rate = [
        round(sum(1 for p in emotion_stats[e]["pnls"] if p > 0) / len(emotion_stats[e]["pnls"]) * 100, 1)
        if emotion_stats[e]["pnls"] else None
        for e in emotion_labels
    ]

    # ── 진입이유(catalyst)별 통계 ────────────────────────────────────────────
    catalyst_stats: dict[str, dict] = {}
    for cl in checklists:
        cat = cl.catalyst_type or "미입력"
        pnl = get_pnl(cl)
        if cat not in catalyst_stats:
            catalyst_stats[cat] = {"count": 0, "pnls": []}
        catalyst_stats[cat]["count"] += 1
        if pnl is not None:
            catalyst_stats[cat]["pnls"].append(pnl)

    catalyst_labels = list(catalyst_stats.keys())
    catalyst_counts = [catalyst_stats[c]["count"] for c in catalyst_labels]
    catalyst_avg_pnl = [
        round(sum(catalyst_stats[c]["pnls"]) / len(catalyst_stats[c]["pnls"]), 2)
        if catalyst_stats[c]["pnls"] else None
        for c in catalyst_labels
    ]

    # ── RSI 구간별 통계 ───────────────────────────────────────────────────────
    rsi_buckets = {"0-30 (과매도)": [], "30-50": [], "50-70": [], "70-100 (과매수)": []}
    for cl in checklists:
        if cl.rsi is None:
            continue
        pnl = get_pnl(cl)
        if cl.rsi < 30:
            rsi_buckets["0-30 (과매도)"].append(pnl)
        elif cl.rsi < 50:
            rsi_buckets["30-50"].append(pnl)
        elif cl.rsi < 70:
            rsi_buckets["50-70"].append(pnl)
        else:
            rsi_buckets["70-100 (과매수)"].append(pnl)

    rsi_labels = list(rsi_buckets.keys())
    rsi_counts = [len(rsi_buckets[k]) for k in rsi_labels]
    rsi_win_rate = [
        round(sum(1 for p in rsi_buckets[k] if p is not None and p > 0)
              / max(sum(1 for p in rsi_buckets[k] if p is not None), 1) * 100, 1)
        if any(p is not None for p in rsi_buckets[k]) else None
        for k in rsi_labels
    ]

    return {
        "total_checklists": len(checklists),
        "total_closed_trades": len(closed_trades),
        # 월별 PnL
        "monthly_labels": monthly_labels,
        "monthly_avg": monthly_avg,
        "monthly_counts": monthly_counts,
        # 감정별
        "emotion_labels": emotion_labels,
        "emotion_counts": emotion_counts,
        "emotion_avg_pnl": emotion_avg_pnl,
        "emotion_win_rate": emotion_win_rate,
        # 진입이유별
        "catalyst_labels": catalyst_labels,
        "catalyst_counts": catalyst_counts,
        "catalyst_avg_pnl": catalyst_avg_pnl,
        # RSI 구간별
        "rsi_labels": rsi_labels,
        "rsi_counts": rsi_counts,
        "rsi_win_rate": rsi_win_rate,
    }


@app.get("/patterns", response_class=HTMLResponse)
async def patterns(request: Request):
    data = _patterns_data()
    return templates.TemplateResponse("patterns.html", {
        "request": request,
        "active_page": "patterns",
        **data,
    })
