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
    trend = Column(String(20))
    ema20 = Column(Float)
    ema50 = Column(Float)
    macd_signal = Column(String(20))
    rsi = Column(Float)
    rsi_status = Column(String(20))
    bb_position = Column(String(20))
    atr = Column(Float)
    vol_ratio = Column(Float)
    vol_status = Column(String(20))
    candle_pattern = Column(String(50))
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
    status = Column(String(20), default="open")
    entry_at = Column(DateTime, default=datetime.now)
    exit_at = Column(DateTime, nullable=True)
    retrospective = Column(Text, nullable=True)


class Note(Base):
    """리서치 노트"""
    __tablename__ = "notes"
    id = Column(Integer, primary_key=True)
    ticker = Column(String(20), nullable=True)
    note_type = Column(String(20))
    content = Column(Text, nullable=False)
    tags = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.now)


_engine = None


def get_engine(url: str = None):
    global _engine
    if _engine is None:
        os.makedirs("data", exist_ok=True)
        _url = url or os.getenv("DATABASE_URL", "sqlite:///data/koo_stock.db")
        _engine = create_engine(_url)
    return _engine


def init_db():
    engine = get_engine()
    Base.metadata.create_all(engine)
    return engine
