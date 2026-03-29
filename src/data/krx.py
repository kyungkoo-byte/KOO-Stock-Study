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
    code = Column(String(10), nullable=False)
    name = Column(String(100), nullable=False)
    market = Column(String(10))
    ticker = Column(String(20))


def get_krx_engine():
    os.makedirs("data", exist_ok=True)
    url = os.getenv("KRX_DB_URL", "sqlite:///data/krx_stocks.db")
    return create_engine(url)


def fetch_krx_stocks() -> pd.DataFrame:
    kospi_url = "https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13&marketType=stockMkt"
    kosdaq_url = "https://kind.krx.co.kr/corpgeneral/corpList.do?method=download&searchType=13&marketType=kosdaqMkt"
    headers = {"User-Agent": "Mozilla/5.0"}
    dfs = []
    for url, market in [(kospi_url, "KOSPI"), (kosdaq_url, "KOSDAQ")]:
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            resp.encoding = "euc-kr"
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
        print("[KRX] 다운로드 실패.")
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


def search_stocks(query: str, limit: int = 10) -> list:
    engine = get_krx_engine()
    with Session(engine) as session:
        results = session.execute(
            text("SELECT code, name, market, ticker FROM krx_stocks WHERE name LIKE :q OR code LIKE :q LIMIT :limit"),
            {"q": f"%{query}%", "limit": limit}
        ).fetchall()
    return [{"code": r[0], "name": r[1], "market": r[2], "ticker": r[3]} for r in results]


def get_stock_by_ticker(ticker: str) -> dict:
    engine = get_krx_engine()
    with Session(engine) as session:
        result = session.execute(
            text("SELECT code, name, market, ticker FROM krx_stocks WHERE ticker = :ticker"),
            {"ticker": ticker}
        ).fetchone()
    if not result:
        return None
    return {"code": result[0], "name": result[1], "market": result[2], "ticker": result[3]}
