import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pykrx import stock as krx_stock


def fetch_ohlcv(ticker: str, period: str = "60d") -> pd.DataFrame:
    """pykrx로 KRX 종목 OHLCV 조회. ticker 형식: 005930.KS 또는 035720.KQ"""
    try:
        code = ticker.replace(".KS", "").replace(".KQ", "")
        days = int(period.replace("d", ""))
        end = datetime.today()
        start = end - timedelta(days=days + 30)  # 휴장일 여유분 포함
        from_date = start.strftime("%Y%m%d")
        to_date = end.strftime("%Y%m%d")

        df = krx_stock.get_market_ohlcv(from_date, to_date, code)
        if df is None or df.empty:
            return None

        # pykrx 컬럼 → 표준 컬럼명 변환
        df = df.rename(columns={
            "시가": "open", "고가": "high", "저가": "low",
            "종가": "close", "거래량": "volume"
        })
        df = df[["open", "high", "low", "close", "volume"]].copy()
        df = df[df["volume"] > 0]  # 휴장일 제거

        if len(df) < 30:
            return None
        return df
    except Exception as e:
        print(f"[collector] {ticker} 데이터 오류: {e}")
        return None


def calc_indicators(df: pd.DataFrame) -> dict:
    close = df["close"]
    high = df["high"]
    low = df["low"]
    volume = df["volume"]

    current_price = round(close.iloc[-1])
    prev_price = close.iloc[-2]
    change_pct = round((current_price - prev_price) / prev_price * 100, 2)

    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()
    if ema20.iloc[-1] > ema50.iloc[-1]:
        trend = "상승"
    elif ema20.iloc[-1] < ema50.iloc[-1]:
        trend = "하락"
    else:
        trend = "횡보"

    golden_cross = bool((ema20.iloc[-2] <= ema50.iloc[-2]) and (ema20.iloc[-1] > ema50.iloc[-1]))
    death_cross = bool((ema20.iloc[-2] >= ema50.iloc[-2]) and (ema20.iloc[-1] < ema50.iloc[-1]))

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

    ema12 = close.ewm(span=12, adjust=False).mean()
    ema26 = close.ewm(span=26, adjust=False).mean()
    macd = ema12 - ema26
    macd_sig = macd.ewm(span=9, adjust=False).mean()
    hist = macd - macd_sig
    if hist.iloc[-2] < 0 and hist.iloc[-1] >= 0:
        macd_signal = "양전환"
    elif hist.iloc[-2] > 0 and hist.iloc[-1] <= 0:
        macd_signal = "음전환"
    else:
        macd_signal = "상승중" if hist.iloc[-1] > 0 else "하락중"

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

    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = round(tr.rolling(14).mean().iloc[-1])

    vol_avg = volume.rolling(20).mean().iloc[-1]
    vol_ratio = round(volume.iloc[-1] / vol_avg * 100, 1) if vol_avg > 0 else 0
    if vol_ratio >= 200:
        vol_status = "급증"
    elif vol_ratio >= 120:
        vol_status = "증가"
    elif vol_ratio >= 80:
        vol_status = "보합"
    else:
        vol_status = "감소"

    up_move = high - high.shift(1)
    down_move = low.shift(1) - low
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index)
    atr_s = tr.rolling(14).mean()
    plus_di = 100 * (plus_dm.rolling(14).mean() / atr_s.replace(0, np.nan))
    minus_di = 100 * (minus_dm.rolling(14).mean() / atr_s.replace(0, np.nan))
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan))
    adx_val = round(dx.rolling(14).mean().iloc[-1], 1)
    atr_q25 = tr.rolling(20).quantile(0.25).iloc[-1]
    is_sideways = bool(adx_val < 15 and tr.iloc[-1] <= atr_q25)

    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    body = (c - o).abs()
    upper_shadow = h - pd.concat([o, c], axis=1).max(axis=1)
    lower_shadow = pd.concat([o, c], axis=1).min(axis=1) - l
    total_range = h - l
    patterns = []
    if (lower_shadow.iloc[-1] >= body.iloc[-1] * 2 and
            upper_shadow.iloc[-1] <= body.iloc[-1] * 0.5 and total_range.iloc[-1] > 0):
        patterns.append("망치형")
    if (c.iloc[-1] > o.iloc[-1] and c.iloc[-2] < o.iloc[-2] and
            c.iloc[-1] >= o.iloc[-2] and o.iloc[-1] <= c.iloc[-2]):
        patterns.append("상승장악형")
    if (c.iloc[-1] < o.iloc[-1] and c.iloc[-2] > o.iloc[-2] and
            o.iloc[-1] >= c.iloc[-2] and c.iloc[-1] <= o.iloc[-2]):
        patterns.append("하락장악형")
    if body.iloc[-1] <= total_range.iloc[-1] * 0.05 and total_range.iloc[-1] > 0:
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


def analyze_stock(ticker: str, name: str = "") -> dict:
    df = fetch_ohlcv(ticker)
    if df is None or len(df) < 30:
        return None
    indicators = calc_indicators(df)
    indicators["ticker"] = ticker
    indicators["name"] = name
    return indicators


def format_bot_summary(data: dict) -> str:
    change_emoji = "📈" if data["change_pct"] >= 0 else "📉"
    trend_icon = {"상승": "✅", "하락": "❌", "횡보": "➡️"}.get(data["trend"], "➡️")
    vol_icon = "⚠️" if data["vol_status"] == "급증" else "✅" if data["vol_status"] == "증가" else "➡️"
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
