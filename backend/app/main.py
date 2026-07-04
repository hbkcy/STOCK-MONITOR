from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from . import database
from .indicators import compute_indicators
from .market_data import get_history, get_quote, lookup_name, search_stocks
from .models import (
    Alert,
    HistoryPoint,
    IndicatorPoint,
    Quote,
    StockSearchResult,
    Strategy,
    StrategyCreate,
    WatchlistCreate,
    WatchlistItem,
)
from .strategy_engine import evaluate_strategy


app = FastAPI(title="A-Share Stock Monitor API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    database.init_db()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/stocks/search", response_model=list[StockSearchResult])
def search(keyword: str = "") -> list[StockSearchResult]:
    return search_stocks(keyword)


@app.get("/api/watchlist", response_model=list[WatchlistItem])
def watchlist() -> list[WatchlistItem]:
    items = database.list_watchlist()
    if not items:
        for symbol in ["600519", "000001", "300750"]:
            database.add_watchlist(symbol, lookup_name(symbol))
        items = database.list_watchlist()
    return items


@app.post("/api/watchlist", response_model=WatchlistItem)
def add_to_watchlist(payload: WatchlistCreate) -> WatchlistItem:
    symbol = payload.symbol.zfill(6)
    name = payload.name or lookup_name(symbol)
    return database.add_watchlist(symbol, name)


@app.delete("/api/watchlist/{symbol}")
def remove_from_watchlist(symbol: str) -> dict:
    database.remove_watchlist(symbol.zfill(6))
    return {"status": "deleted"}


@app.get("/api/stocks/{symbol}/quote", response_model=Quote)
def quote(symbol: str) -> Quote:
    return get_quote(symbol)


@app.get("/api/stocks/{symbol}/history", response_model=list[HistoryPoint])
def history(symbol: str, days: int = 120) -> list[HistoryPoint]:
    return get_history(symbol, days=days)


@app.get("/api/indicators/{symbol}", response_model=list[IndicatorPoint])
def indicators(symbol: str, days: int = 120) -> list[IndicatorPoint]:
    return compute_indicators(get_history(symbol, days=days))


@app.get("/api/strategies", response_model=list[Strategy])
def strategies() -> list[Strategy]:
    return database.list_strategies()


@app.post("/api/strategies", response_model=Strategy)
def create_strategy(payload: StrategyCreate) -> Strategy:
    return database.create_strategy(
        payload.name,
        payload.symbol.zfill(6),
        payload.enabled,
        payload.joiner,
        payload.conditions,
    )


@app.patch("/api/strategies/{strategy_id}", response_model=Strategy)
def update_strategy(strategy_id: int, enabled: bool) -> Strategy:
    strategy = database.set_strategy_enabled(strategy_id, enabled)
    if strategy is None:
        raise HTTPException(status_code=404, detail="Strategy not found")
    return strategy


@app.delete("/api/strategies/{strategy_id}")
def delete_strategy(strategy_id: int) -> dict:
    database.delete_strategy(strategy_id)
    return {"status": "deleted"}


@app.post("/api/strategies/evaluate", response_model=list[Alert])
def evaluate_strategies() -> list[Alert]:
    created: list[Alert] = []
    for strategy in database.list_strategies():
        if not strategy.enabled:
            continue
        quote_data = get_quote(strategy.symbol)
        indicator_data = compute_indicators(get_history(strategy.symbol, days=120))
        matched, detail = evaluate_strategy(strategy, quote_data, indicator_data)
        if matched:
            message = f"{quote_data.name}({strategy.symbol}) 触发策略「{strategy.name}」：{detail}"
            created.append(
                database.create_alert(strategy.id, strategy.name, strategy.symbol, quote_data.name, message)
            )
    return created


@app.get("/api/alerts", response_model=list[Alert])
def alerts(limit: int = 50) -> list[Alert]:
    return database.list_alerts(limit=limit)
