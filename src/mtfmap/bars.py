"""
Bars for the multi-timeframe map: 15m from minutes, daily from sessions, weekly from days.

Every bar is an exact OHLC fold of the bars below it, so the three charts never disagree
about a price. Synthetic (forward-filled) bars are left out of a fold, because spec 02
excludes them from all detection. A session with no real bar has no daily bar.

## Visibility — the no-look-ahead rule for calendar bars

```
15m   visible once its close_time has passed
1d    visible once its session's SCHEDULED close has passed     today's bar at 15:30
1w    visible once a LATER ISO week has begun                   last week's on Monday
```

The daily rule reads the clock, not the data. A daily bar folded from a session still
in progress closes at the last 15m bar so far, say 11:00. By the 15m rule that bar
would count as closed at 11:00, and the daily map would treat half a day as a finished
day. `tests/test_mtfmap.py::test_no_look_ahead_by_truncation` catches exactly that: it
replays data cut off mid-session against the full data set.

The weekly rule is deliberately conservative. A week's last session is not known in
advance: a holiday Friday, or a special Saturday session, moves it. So "the week is
over" is decided by the calendar moving on, not by guessing which session was last.
The cost is that on a Friday evening the current week is not yet on the weekly map.
Nothing trades between Friday's close and Monday's open, so nothing is lost.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime, timedelta

from src.domain.models import TF_MINUTES, Candle
from src.feed.aggregator import aggregate_all
from src.feed.replay_feed import SESSION_LAST_CANDLE

#: Top-down order: the frame that says WHERE first.
FRAMES = ("1w", "1d", "15m")
#: Each frame's parent: the one whose structure decides how far back it looks.
PARENT = {"1w": None, "1d": "1w", "15m": "1d"}
#: Short tags for labels: `W C03`, `D C07`, `15m L02`. Ids repeat across frames.
TAG = {"1w": "W", "1d": "D", "15m": "15m"}


def fold(group: Sequence[Candle], tf: str) -> Candle | None:
    """The OHLC fold of `group` as one `tf` bar, or `None` if nothing in it is real."""
    real = sorted((k for k in group if not k.synthetic), key=lambda k: k.open_time)
    if not real:
        return None
    volumes = [k.volume for k in real]
    return Candle(real[0].symbol, tf, real[0].open_time, real[-1].close_time,
                  real[0].o, max(k.h for k in real), min(k.l for k in real), real[-1].c,
                  volume=sum(v for v in volumes if v is not None)
                  if all(v is not None for v in volumes) else None)


def fifteen_minute(minutes: Sequence[Candle]) -> list[Candle]:
    """Closed 15m bars from 1m candles, session by session, through the repo's own
    aggregator. One aggregator per session, so no bucket can straddle a night."""
    if any(k.tf != "1m" for k in minutes):
        raise ValueError("fifteen_minute() folds 1m candles only")
    by_day: dict[date, list[Candle]] = {}
    for k in minutes:
        by_day.setdefault(k.session_date, []).append(k)
    out: list[Candle] = []
    for day in sorted(by_day):
        out.extend(u.m15 for u in aggregate_all(by_day[day], htf=("15m",))
                   if u.m15 is not None)
    return out


def daily(intraday: Sequence[Candle]) -> list[Candle]:
    """One bar per session, folded from whatever intraday bars it is given."""
    groups: dict[date, list[Candle]] = {}
    for k in intraday:
        if k.tf not in TF_MINUTES:
            raise ValueError(f"daily() folds intraday bars, got {k.tf}")
        groups.setdefault(k.session_date, []).append(k)
    out = [fold(groups[d], "1d") for d in sorted(groups)]
    return [b for b in out if b is not None]


def weekly(days: Sequence[Candle]) -> list[Candle]:
    """One bar per ISO week, folded from daily bars."""
    groups: dict[tuple[int, int], list[Candle]] = {}
    for d in days:
        if d.tf != "1d":
            raise ValueError(f"weekly() folds daily bars, got {d.tf}")
        groups.setdefault(iso_week(d.open_time), []).append(d)
    out = [fold(groups[w], "1w") for w in sorted(groups)]
    return [b for b in out if b is not None]


def iso_week(t: datetime) -> tuple[int, int]:
    year, week, _ = t.isocalendar()
    return year, week


def visible(bars: Sequence[Candle], now: datetime) -> list[Candle]:
    """The bars of one timeframe that exist at `now`. The only visibility rule here."""
    if not bars:
        return []
    tfs = {b.tf for b in bars}
    if len(tfs) != 1:
        raise ValueError(f"visible() takes one timeframe at a time, got {sorted(tfs)}")
    if bars[0].tf == "1w":
        week = iso_week(now)
        return [b for b in bars if iso_week(b.open_time) < week and b.close_time <= now]
    if bars[0].tf == "1d":
        return [b for b in bars if b.close_time <= now and scheduled_close(b) <= now]
    return [b for b in bars if b.close_time <= now]


def scheduled_close(bar: Candle) -> datetime:
    """When the session a daily bar belongs to is over: the close of its 15:29 minute.

    Abbreviated sessions never reach the feed (D-018), so every session in the data is
    a full one and ends here.
    """
    last = datetime.combine(bar.session_date, SESSION_LAST_CANDLE, tzinfo=bar.open_time.tzinfo)
    return last + timedelta(minutes=1)


def period_of(bar: Candle) -> tuple[int, ...]:
    """The parent period a bar belongs to. A frame is re-frozen when a new one begins.

    ```
    15m   the session        the daily bar is its parent
    1d    the ISO week       the weekly bar is its parent
    1w    the calendar month (it has no parent; a month is the next unit up)
    ```
    """
    if bar.tf == "1w":
        return bar.open_time.year, bar.open_time.month
    if bar.tf == "1d":
        return iso_week(bar.open_time)
    d = bar.session_date
    return d.year, d.month, d.day
