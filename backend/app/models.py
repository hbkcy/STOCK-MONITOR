from typing import List, Literal, Optional

from pydantic import BaseModel, Field


Operator = Literal[">", ">=", "<", "<=", "==", "!="]
Metric = Literal["price", "change_pct", "volume", "ma5", "ma10", "ma20", "macd", "rsi"]
Joiner = Literal["AND", "OR"]


class StockSearchResult(BaseModel):
    symbol: str
    name: str
    market: str = "A股"


class WatchlistItem(BaseModel):
    symbol: str
    name: str
    added_at: str


class WatchlistCreate(BaseModel):
    symbol: str = Field(..., min_length=6, max_length=12)
    name: Optional[str] = None


class Quote(BaseModel):
    symbol: str
    name: str
    price: float
    change_pct: float
    change_amount: float
    volume: float
    amount: float
    high: float
    low: float
    open: float
    previous_close: float
    updated_at: str
    source: str


class HistoryPoint(BaseModel):
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float


class IndicatorPoint(BaseModel):
    date: str
    close: float
    volume: float
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    macd: Optional[float] = None
    rsi: Optional[float] = None


class StrategyCondition(BaseModel):
    metric: Metric
    operator: Operator
    value: float


class Strategy(BaseModel):
    id: int
    name: str
    symbol: str
    enabled: bool
    joiner: Joiner
    conditions: List[StrategyCondition]
    created_at: str


class StrategyCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=80)
    symbol: str = Field(..., min_length=6, max_length=12)
    enabled: bool = True
    joiner: Joiner = "AND"
    conditions: List[StrategyCondition] = Field(..., min_length=1)


class Alert(BaseModel):
    id: int
    strategy_id: int
    strategy_name: str
    symbol: str
    name: str
    message: str
    created_at: str
    acknowledged: bool
