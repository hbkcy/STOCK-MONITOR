from typing import List, Optional

from .models import HistoryPoint, IndicatorPoint


def average(values: List[float]) -> Optional[float]:
    if not values:
        return None
    return round(sum(values) / len(values), 4)


def ema(values: List[float], period: int) -> List[float]:
    if not values:
        return []
    alpha = 2 / (period + 1)
    result = [values[0]]
    for value in values[1:]:
        result.append(value * alpha + result[-1] * (1 - alpha))
    return result


def rsi(values: List[float], period: int = 14) -> List[Optional[float]]:
    output: List[Optional[float]] = [None] * len(values)
    for index in range(period, len(values)):
        gains = []
        losses = []
        for cursor in range(index - period + 1, index + 1):
            delta = values[cursor] - values[cursor - 1]
            gains.append(max(delta, 0))
            losses.append(abs(min(delta, 0)))
        avg_gain = sum(gains) / period
        avg_loss = sum(losses) / period
        if avg_loss == 0:
            output[index] = 100.0
        else:
            rs = avg_gain / avg_loss
            output[index] = round(100 - (100 / (1 + rs)), 4)
    return output


def compute_indicators(history: List[HistoryPoint]) -> List[IndicatorPoint]:
    closes = [point.close for point in history]
    ema12 = ema(closes, 12)
    ema26 = ema(closes, 26)
    macd = [round(short - long, 4) for short, long in zip(ema12, ema26)]
    rsi_values = rsi(closes)

    points: List[IndicatorPoint] = []
    for index, point in enumerate(history):
        points.append(
            IndicatorPoint(
                date=point.date,
                close=point.close,
                volume=point.volume,
                ma5=average(closes[max(0, index - 4) : index + 1]) if index >= 4 else None,
                ma10=average(closes[max(0, index - 9) : index + 1]) if index >= 9 else None,
                ma20=average(closes[max(0, index - 19) : index + 1]) if index >= 19 else None,
                macd=macd[index] if index < len(macd) else None,
                rsi=rsi_values[index] if index < len(rsi_values) else None,
            )
        )
    return points
