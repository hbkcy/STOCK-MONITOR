from __future__ import annotations

from datetime import datetime, timedelta
from functools import lru_cache
from typing import List

import pandas as pd

from .models import HistoryPoint, Quote, StockSearchResult


DEMO_STOCKS = [
    StockSearchResult(symbol="600519", name="贵州茅台"),
    StockSearchResult(symbol="000001", name="平安银行"),
    StockSearchResult(symbol="300750", name="宁德时代"),
    StockSearchResult(symbol="601318", name="中国平安"),
    StockSearchResult(symbol="000858", name="五粮液"),
]


def _akshare():
    try:
        import akshare as ak

        return ak
    except Exception:
        return None


def _number(value, default: float = 0.0) -> float:
    try:
        if pd.isna(value):
            return default
        return float(value)
    except Exception:
        return default


@lru_cache(maxsize=1)
def stock_catalog() -> List[StockSearchResult]:
    ak = _akshare()
    if ak is None:
        return DEMO_STOCKS
    try:
        df = ak.stock_info_a_code_name()
        return [
            StockSearchResult(symbol=str(row["code"]).zfill(6), name=str(row["name"]))
            for _, row in df.iterrows()
        ]
    except Exception:
        return DEMO_STOCKS


def search_stocks(keyword: str) -> List[StockSearchResult]:
    keyword = keyword.strip()
    if not keyword:
        return DEMO_STOCKS
    return [
        item
        for item in stock_catalog()
        if keyword in item.symbol or keyword.lower() in item.name.lower()
    ][:20]


def lookup_name(symbol: str) -> str:
    normalized = symbol.zfill(6)
    for item in stock_catalog():
        if item.symbol == normalized:
            return item.name
    return normalized


def get_quote(symbol: str) -> Quote:
    symbol = symbol.zfill(6)
    ak = _akshare()
    if ak is not None:
        try:
            df = ak.stock_zh_a_spot_em()
            row = df[df["代码"].astype(str).str.zfill(6) == symbol].iloc[0]
            return Quote(
                symbol=symbol,
                name=str(row["名称"]),
                price=_number(row["最新价"]),
                change_pct=_number(row["涨跌幅"]),
                change_amount=_number(row["涨跌额"]),
                volume=_number(row["成交量"]),
                amount=_number(row["成交额"]),
                high=_number(row["最高"]),
                low=_number(row["最低"]),
                open=_number(row["今开"]),
                previous_close=_number(row["昨收"]),
                updated_at=datetime.now().isoformat(timespec="seconds"),
                source="AKShare",
            )
        except Exception:
            pass
    return _demo_quote(symbol)


def get_history(symbol: str, days: int = 120) -> List[HistoryPoint]:
    symbol = symbol.zfill(6)
    ak = _akshare()
    if ak is not None:
        try:
            end = datetime.now().strftime("%Y%m%d")
            start = (datetime.now() - timedelta(days=max(days * 2, 90))).strftime("%Y%m%d")
            df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start, end_date=end, adjust="")
            df = df.tail(days)
            return [
                HistoryPoint(
                    date=str(row["日期"]),
                    open=_number(row["开盘"]),
                    close=_number(row["收盘"]),
                    high=_number(row["最高"]),
                    low=_number(row["最低"]),
                    volume=_number(row["成交量"]),
                )
                for _, row in df.iterrows()
            ]
        except Exception:
            pass
    return _demo_history(symbol, days)


def _demo_quote(symbol: str) -> Quote:
    history = _demo_history(symbol, 2)
    last = history[-1]
    previous = history[-2]
    change = last.close - previous.close
    return Quote(
        symbol=symbol,
        name=lookup_name(symbol),
        price=round(last.close, 2),
        change_pct=round(change / previous.close * 100, 2),
        change_amount=round(change, 2),
        volume=last.volume,
        amount=round(last.volume * last.close, 2),
        high=last.high,
        low=last.low,
        open=last.open,
        previous_close=previous.close,
        updated_at=datetime.now().isoformat(timespec="seconds"),
        source="Demo",
    )


def _demo_history(symbol: str, days: int) -> List[HistoryPoint]:
    seed = sum(ord(ch) for ch in symbol)
    base = 20 + seed % 90
    points: List[HistoryPoint] = []
    today = datetime.now()
    for index in range(days):
        date = today - timedelta(days=days - index)
        wave = ((index % 13) - 6) * 0.18
        drift = index * 0.035
        close = base + wave + drift
        open_price = close - ((index % 5) - 2) * 0.11
        high = max(open_price, close) + 0.45
        low = min(open_price, close) - 0.38
        volume = 80000 + (seed % 40000) + index * 450
        points.append(
            HistoryPoint(
                date=date.strftime("%Y-%m-%d"),
                open=round(open_price, 2),
                close=round(close, 2),
                high=round(high, 2),
                low=round(low, 2),
                volume=float(volume),
            )
        )
    return points
