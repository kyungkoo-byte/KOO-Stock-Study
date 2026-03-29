from sqlalchemy.orm import Session
from .models import Watchlist, Checklist, Trade, Note, get_engine
from datetime import datetime


def get_watchlist() -> list:
    with Session(get_engine()) as s:
        items = s.query(Watchlist).filter(Watchlist.is_active == True).order_by(Watchlist.created_at).all()
        s.expunge_all()
        return items


def add_to_watchlist(ticker: str, name: str, track: str = "훈련") -> Watchlist:
    with Session(get_engine()) as s:
        existing = s.query(Watchlist).filter(Watchlist.ticker == ticker).first()
        if existing:
            existing.is_active = True
            s.commit()
            s.refresh(existing)
            s.expunge(existing)
            return existing
        item = Watchlist(ticker=ticker, name=name, track=track)
        s.add(item)
        s.commit()
        s.refresh(item)
        s.expunge(item)
        return item


def remove_from_watchlist(ticker: str):
    with Session(get_engine()) as s:
        item = s.query(Watchlist).filter(Watchlist.ticker == ticker).first()
        if item:
            item.is_active = False
            s.commit()


def save_checklist(data: dict) -> Checklist:
    with Session(get_engine()) as s:
        checklist = Checklist(**data)
        s.add(checklist)
        s.commit()
        s.refresh(checklist)
        s.expunge(checklist)
        return checklist


def save_trade(data: dict) -> Trade:
    with Session(get_engine()) as s:
        trade = Trade(**data)
        s.add(trade)
        s.commit()
        s.refresh(trade)
        s.expunge(trade)
        return trade


def close_trade(trade_id: int, exit_price: float, retrospective: str = None) -> Trade:
    with Session(get_engine()) as s:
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
        s.expunge(trade)
        return trade


def get_open_trades() -> list:
    with Session(get_engine()) as s:
        trades = s.query(Trade).filter(Trade.status == "open").all()
        s.expunge_all()
        return trades


def get_recent_trades(limit: int = 10) -> list:
    with Session(get_engine()) as s:
        trades = s.query(Trade).order_by(Trade.entry_at.desc()).limit(limit).all()
        s.expunge_all()
        return trades


def save_note(note_type: str, content: str, ticker: str = None, tags: str = None) -> Note:
    with Session(get_engine()) as s:
        note = Note(note_type=note_type, content=content, ticker=ticker, tags=tags)
        s.add(note)
        s.commit()
        s.expunge(note)
        return note
