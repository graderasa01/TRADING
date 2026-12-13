"""
A SYNTHETIC market for the multi-timeframe map: 15m bars with structure designed in at
three scales. **This is not Bank Nifty.**

It exists so `tools/mtfmap.py --synthetic` can show what the map draws when no market
data is available (the data is gitignored), and so `tests/test_mtfmap.py` has a
deterministic multi-month fixture. Nothing measured on it says anything about a market.

The design, top-down:

```
weekly   a long climb, then a wide multi-month range, a second climb, a second range
daily    inside the last range, a band price keeps returning to
15m      each session drifts, sits, and drifts; the last session sits, then leaves upward
```
"""

from __future__ import annotations

import math
import random
from datetime import date, datetime, timedelta
from decimal import Decimal

from src.domain.models import IST, Candle

SYMBOL = "SYNTHETIC"
BARS_PER_SESSION = 25          # 09:15 to 15:30 in 15m bars


def trading_days(end: date, n: int) -> list[date]:
    out: list[date] = []
    d = end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return out[::-1]


def daily_plan(n: int, rng: random.Random) -> list[float]:
    """Daily closes. Segments are (kind, sessions, a, b): a ramp from a to b, or a band
    a-b that price crosses back and forth with a period of a couple of weeks."""
    plan = [
        ("ramp", 110, 43000, 49800),
        ("band", 120, 48900, 52100),
        ("ramp", 25, 51900, 55300),
        ("band", 70, 54300, 55900),
        ("band", 30, 55050, 55650),
    ]
    closes: list[float] = []
    for kind, length, a, b in plan:
        for i in range(length):
            if kind == "ramp":
                base = a + (b - a) * (i + 1) / length
                wiggle = 0.35 * (b - a) / length * math.sin(i * 1.7)
            else:
                mid, half = (a + b) / 2, (b - a) / 2
                base = mid + 0.82 * half * math.sin(2 * math.pi * i / 11 + 0.6)
                wiggle = 0.0
            closes.append(base + wiggle + rng.gauss(0, 70))
    if len(closes) < n:
        raise ValueError(f"the plan holds {len(closes)} sessions, asked for {n}")
    return closes[-n:]


def session_path(prev: float, close: float, rng: random.Random,
                 *, last: bool = False) -> list[float]:
    """25 closes: drift, sit, drift. The last session is fixed rather than random: it
    sits through the morning, leaves upward after lunch, and sits again higher up, so
    the final 15m reading has a box, a break and a new box to describe."""
    open_ = prev + rng.gauss(0, 60)
    if last:
        low_sit, high_sit = open_ + 30, open_ + 150
        return ([open_ + (low_sit - open_) * (i + 1) / 4 for i in range(4)]
                + [low_sit + 20 * ((i % 4) - 1.5) for i in range(10)]
                + [low_sit + (high_sit - low_sit) * (i + 1) / 3 for i in range(3)]
                + [high_sit + 14 * ((i % 4) - 1.5) for i in range(8)])
    mid = open_ + (close - open_) * rng.uniform(0.3, 0.7)
    n1, n2 = rng.randint(5, 9), rng.randint(7, 11)
    n3 = BARS_PER_SESSION - n1 - n2
    width = rng.uniform(25, 45)
    first = [open_ + (mid - open_) * (i + 1) / n1 + rng.gauss(0, 12) for i in range(n1)]
    sit = [mid + width * ((i % 4) - 1.5) / 1.5 + rng.gauss(0, 6) for i in range(n2)]
    third = [mid + (close - mid) * (i + 1) / n3 + rng.gauss(0, 12) for i in range(n3)]
    return first + sit + third


def synthetic_15m(end: date = date(2026, 12, 10), sessions: int = 340,
                  seed: int = 11) -> list[Candle]:
    rng = random.Random(seed)
    days = trading_days(end, sessions)
    closes = daily_plan(sessions, rng)
    out: list[Candle] = []
    prev = closes[0] - 50
    for k, (day, close) in enumerate(zip(days, closes)):
        path = session_path(prev, close, rng, last=k == len(days) - 1)
        start = datetime.combine(day, datetime.min.time(), tzinfo=IST).replace(
            hour=9, minute=15)
        o = prev + rng.gauss(0, 40)
        for i, c in enumerate(path):
            hi = max(o, c) + abs(rng.gauss(0, 14)) + 4
            lo = min(o, c) - abs(rng.gauss(0, 14)) - 4
            t = start + timedelta(minutes=15 * i)
            out.append(Candle(SYMBOL, "15m", t, t + timedelta(minutes=15),
                              _d(o), _d(hi), _d(lo), _d(c)))
            o = c
        prev = path[-1]
    return out


def _d(x: float) -> Decimal:
    return Decimal(f"{x:.2f}")
