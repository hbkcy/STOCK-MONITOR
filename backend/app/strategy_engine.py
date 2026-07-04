from operator import eq, ge, gt, le, lt, ne
from typing import Dict, List, Optional, Tuple

from .models import IndicatorPoint, Quote, Strategy


OPERATORS = {
    ">": gt,
    ">=": ge,
    "<": lt,
    "<=": le,
    "==": eq,
    "!=": ne,
}


def latest_context(quote: Quote, indicators: List[IndicatorPoint]) -> Dict[str, Optional[float]]:
    latest = indicators[-1] if indicators else None
    return {
        "price": quote.price,
        "change_pct": quote.change_pct,
        "volume": quote.volume,
        "ma5": latest.ma5 if latest else None,
        "ma10": latest.ma10 if latest else None,
        "ma20": latest.ma20 if latest else None,
        "macd": latest.macd if latest else None,
        "rsi": latest.rsi if latest else None,
    }


def evaluate_strategy(strategy: Strategy, quote: Quote, indicators: List[IndicatorPoint]) -> Tuple[bool, str]:
    context = latest_context(quote, indicators)
    results = []
    fragments = []
    for condition in strategy.conditions:
        actual = context.get(condition.metric)
        passed = actual is not None and OPERATORS[condition.operator](actual, condition.value)
        results.append(passed)
        actual_text = "N/A" if actual is None else f"{actual:.4f}"
        fragments.append(f"{condition.metric} {condition.operator} {condition.value}，当前 {actual_text}")

    matched = all(results) if strategy.joiner == "AND" else any(results)
    return matched, "；".join(fragments)
