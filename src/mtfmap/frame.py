"""
One timeframe's map, read at `now`.

A frame has three parts: a frozen snapshot, a live frontier over the bars that closed
after it, and the interpreter's reading of the last closed bar. It is the same
`boxes` / `livemap` machinery the 5m research map uses, handed weekly, daily or 15m bars.

## Freeze, then move only on your own closes

```
 ... | <-- lookback --> | freeze point | <-- live: previous period + this one --> | now
     [  build_snapshot(canvas): frozen  ] [  Frontier: one on_candle() per bar  ]
```

The freeze point is the start of the **previous** parent period:

```
15m   start of the previous session     re-frozen at the first 15m close of a session
1d    start of the previous ISO week    re-frozen at the first daily close of a week
1w    start of the previous month       re-frozen at the first weekly bar of a month
```

Why the previous period and not this one: at 09:15 no 15m bar of today exists yet. A
frontier frozen at today's start would have nothing to read, and the 15m map would go
blank at every open. Taking one period more keeps the reading continuous.

Between two freeze points a frame changes only when one of its own bars closes:
- the snapshot is never edited;
- every box the frontier mints keeps the edges it was born with (`LiveNode.low/high`).

## How far back: the flow-anchored lookback

```
weekly   as far back as lookback_max_bars allows      it has no parent
daily    back to where the weekly's latest structure began
15m      back to where the daily's latest structure began
         ... then clamped to [lookback_min_bars, lookback_max_bars] of the frame's bars
```

The "latest structure" is the box price is in, or else the one it most recently left.
If that box sits inside a bigger one in the parent's tree, the bigger one's start is
used. A child should see the whole parent box it is living in. Too short a canvas cannot
see that flow; too long a canvas maps years that no longer matter. Hence the clamp.

The parent is read **as it was at the child's freeze point**, not as it is now. So the
child's canvas is decided once per period. It cannot jump at 15:30 when the daily bar
closes on the session's last 15m bar.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from src.boxes.frontier import Frontier, run
from src.boxes.hierarchy import Node
from src.boxes.snapshot import MapSnapshot, build_snapshot
from src.domain.models import ZERO, Candle
from src.livemap.interpreter import Interpreter, MapState
from src.mtfmap.bars import FRAMES, PARENT, TAG, period_of, visible
from src.mtfmap.params import FrameSpec, MtfParams

READY = "READY"
INSUFFICIENT = "INSUFFICIENT_HISTORY"
NO_BARS = "NO_BARS"
FRAME_STATUSES = frozenset({READY, INSUFFICIENT, NO_BARS})

#: How the canvas length was decided. A closed vocabulary, so the panel can say it.
LOOKBACK_RULES = frozenset({
    "root",            # weekly: no parent, as far back as the max allows
    "flow",            # back to the parent's latest structure, inside the limits
    "raised_to_min",   # the parent's structure is recent; the min was applied
    "capped_at_max",   # the parent's structure is old; the max was applied
    "no_parent_map",   # the parent has no map at the freeze point; the max was applied
})


@dataclass(frozen=True, slots=True)
class Lookback:
    bars: int                          # canvas length actually used
    rule: str
    limit_min: int
    limit_max: int
    available: int                     # bars that existed before the freeze point
    wanted: int | None = None          # bars back to the parent's flow anchor
    anchor: str = ""                   # e.g. "W C04"
    anchor_time: datetime | None = None

    def __post_init__(self) -> None:
        if self.rule not in LOOKBACK_RULES:
            raise ValueError(f"unknown lookback rule {self.rule!r}")


@dataclass(frozen=True, slots=True)
class Box:
    """One structure of one timeframe, in clock time so frames can be compared."""

    tf: str
    id: str
    kind: str                          # cluster | range
    low: Decimal
    high: Decimal
    start: datetime                    # open of its first bar
    end: datetime                      # close of its last bar; `now`'s bar if current
    current: bool = False              # price's structure at this frame's last close
    parent: str | None = None          # its parent in the frame's own tree

    @property
    def label(self) -> str:
        return f"{TAG[self.tf]} {self.id}"

    @property
    def width(self) -> Decimal:
        return self.high - self.low

    @property
    def band(self) -> str:
        return f"{float(self.low):,.0f}-{float(self.high):,.0f}"

    def holds(self, price: Decimal, tol: Decimal = ZERO) -> bool:
        return self.low - tol <= price <= self.high + tol


@dataclass(frozen=True, slots=True)
class Break:
    """The last accepted break (two closes beyond an edge) inside the live window."""

    direction: str                     # up | down
    box_id: str | None
    edge: Decimal | None
    at: datetime


class Frame:
    """One timeframe at `now`. Built by `MtfMap.frame()`; nothing edits it afterwards."""

    def __init__(self, tf: str, now: datetime, status: str, *,
                 visible_bars: Sequence[Candle] = (),
                 canvas: Sequence[Candle] = (), live: Sequence[Candle] = (),
                 lookback: Lookback | None = None, snapshot: MapSnapshot | None = None,
                 frontier: Frontier | None = None, state: MapState | None = None,
                 note: str = "") -> None:
        if status not in FRAME_STATUSES:
            raise ValueError(f"unknown frame status {status!r}")
        self.tf = tf
        self.now = now
        self.status = status
        self.visible = tuple(visible_bars)
        self.canvas = tuple(canvas)
        self.live = tuple(live)
        self.lookback = lookback
        self.snapshot = snapshot
        self.frontier = frontier
        self.state = state
        self.note = note

    # ── facts ───────────────────────────────────────────────────────────────
    @property
    def ready(self) -> bool:
        return self.status == READY

    @property
    def tag(self) -> str:
        return TAG[self.tf]

    @property
    def candles(self) -> tuple[Candle, ...]:
        """The frontier's index space: canvas, then live. Node indices point here."""
        return self.canvas + self.live

    @property
    def freeze_time(self) -> datetime | None:
        return self.live[0].open_time if self.live else None

    @property
    def last_bar(self) -> Candle | None:
        return self.visible[-1] if self.visible else None

    # ── structures ──────────────────────────────────────────────────────────
    def boxes(self) -> list[Box]:
        """Every structure the frame knows at its last close: the frozen snapshot's,
        the ones the frontier has finalised, and the live current one."""
        if not self.ready or self.frontier is None or self.snapshot is None:
            return []
        candles = self.candles
        last = len(candles) - 1
        pool = Interpreter(self.snapshot, self.frontier).pool_at(last)
        cur = self.frontier.current
        out = [self._box(n, cur is not None and n.id == cur.id) for n in pool]
        if cur is not None and not any(b.id == cur.id for b in out):
            out.append(Box(self.tf, cur.id, cur.kind, cur.low, cur.high,
                           candles[max(0, cur.start)].open_time, candles[last].close_time,
                           current=True))
        return out

    def _box(self, n: Node, current: bool) -> Box:
        candles = self.candles
        last = len(candles) - 1
        end = last if current else min(max(n.end, 0), last)
        return Box(self.tf, n.id, n.kind, n.low, n.high,
                   candles[min(max(n.start, 0), last)].open_time, candles[end].close_time,
                   current=current, parent=n.parent)

    def current_box(self) -> Box | None:
        return next((b for b in self.boxes() if b.current), None)

    def last_break(self) -> Break | None:
        if self.frontier is None:
            return None
        for r in reversed(self.frontier.readings):
            if r.interaction in ("ACCEPTED_ABOVE", "ACCEPTED_BELOW"):
                return Break("up" if r.interaction == "ACCEPTED_ABOVE" else "down",
                             r.left_id, r.left_edge, self.candles[r.index].close_time)
        return None

    def flow_anchor(self) -> Box | None:
        """Where this frame's flow begins, for the child below it.

        The box price is in, or else the most recent one. If it has a parent in the
        frame's tree, use the outermost one instead.
        """
        boxes = self.boxes()
        if not boxes:
            return None
        latest = max(boxes, key=lambda b: (b.current, b.end, b.start))
        by_id = {b.id: b for b in boxes}
        seen = {latest.id}
        while latest.parent and latest.parent in by_id and latest.parent not in seen:
            latest = by_id[latest.parent]
            seen.add(latest.id)
        return latest


def freeze_index(bars: Sequence[Candle]) -> int | None:
    """Index of the first bar of the previous parent period, or `None` if there is none."""
    if not bars:
        return None
    i = len(bars) - 1
    current = period_of(bars[i])
    while i > 0 and period_of(bars[i - 1]) == current:
        i -= 1
    if i == 0:
        return None
    j = i - 1
    previous = period_of(bars[j])
    while j > 0 and period_of(bars[j - 1]) == previous:
        j -= 1
    return j


class MtfMap:
    """Three frames over one instrument. Frames are built on demand and memoised by
    `(tf, now)`, because a child reads its parent at its own freeze point."""

    def __init__(self, bars: Mapping[str, Sequence[Candle]], symbol: str,
                 params: MtfParams | None = None) -> None:
        self.params = params or MtfParams()
        self.symbol = symbol
        self.bars: dict[str, tuple[Candle, ...]] = {}
        for tf in FRAMES:
            series = tuple(sorted(bars.get(tf, ()), key=lambda k: k.open_time))
            wrong = {k.tf for k in series} - {tf}
            if wrong:
                raise ValueError(f"the {tf} series holds {sorted(wrong)} bars")
            self.bars[tf] = series
        self._cache: dict[tuple[str, datetime], Frame] = {}

    def latest_time(self) -> datetime:
        if not self.bars["15m"]:
            raise ValueError("no 15m bars: nothing to read")
        return self.bars["15m"][-1].close_time

    def frame(self, tf: str, now: datetime) -> Frame:
        key = (tf, now)
        if key not in self._cache:
            self._cache[key] = self._build(tf, now)
        return self._cache[key]

    def _build(self, tf: str, now: datetime) -> Frame:
        spec = self.params.spec(tf)
        vis = visible(self.bars[tf], now)
        if not vis:
            return Frame(tf, now, NO_BARS, note="no closed bars yet")
        at = freeze_index(vis)
        if at is None or at < spec.lookback_min_bars:
            have = 0 if at is None else at
            return Frame(tf, now, INSUFFICIENT, visible_bars=vis,
                         note=f"{have} bars before the freeze point, need "
                              f"{spec.lookback_min_bars}")
        lb = self._lookback(tf, spec, vis, at)
        canvas, live = vis[at - lb.bars:at], vis[at:]
        snapshot = build_snapshot(canvas, self.symbol,
                                  version=f"{TAG[tf]}@{canvas[-1].close_time:%Y-%m-%d}")
        frontier = run(snapshot, canvas, live)
        state = Interpreter(snapshot, frontier).read(frontier.readings[-1])
        return Frame(tf, now, READY, visible_bars=vis, canvas=canvas, live=live,
                     lookback=lb, snapshot=snapshot, frontier=frontier, state=state)

    def _lookback(self, tf: str, spec: FrameSpec, vis: Sequence[Candle],
                  at: int) -> Lookback:
        lo, hi = spec.lookback_min_bars, spec.lookback_max_bars
        parent_tf = PARENT[tf]
        if parent_tf is None:
            return Lookback(min(hi, at), "root", lo, hi, at)
        anchor = self.frame(parent_tf, vis[at].open_time).flow_anchor()
        if anchor is None:
            return Lookback(min(hi, at), "no_parent_map", lo, hi, at)
        wanted = sum(1 for b in vis[:at] if b.open_time >= anchor.start)
        rule = "flow" if lo <= wanted <= hi else (
            "raised_to_min" if wanted < lo else "capped_at_max")
        return Lookback(min(max(lo, min(hi, wanted)), at), rule, lo, hi, at, wanted,
                        anchor.label, anchor.start)
