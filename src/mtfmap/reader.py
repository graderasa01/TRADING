"""
The three frames read together. For every frame it says where price is, what price
last did, and what lies above and below, with each edge tagged by its timeframe.

## Top-down location, bottom-up events

```
W, D    WHERE   which box price is in at the two big scales, and where inside it
15m     WHAT    the box it is in now, and the last break it accepted
```

The big frames never veto anything (BOX-MODEL §7). They give the small one its place:
a 15m box near the top of a daily box that sits at the bottom of a weekly box is a
different place from the same 15m box with nothing around it.

## Each frame at its own time

The daily box is what the daily map saw at its last close, which was yesterday at 15:30.
Price now is the last 15m close. So for every frame the reading compares *today's*
price with *that frame's* current box and reports INSIDE, ABOVE or BELOW, and by how
much.

Say price has already left the daily box on 15m. The daily box is still the daily box
until a daily bar closes, and the reading shows both facts. It does not pretend the
daily has moved.

## The ladder

The ladder holds every edge of every box in view, on its own side of price: CEILING
above, FLOOR below. The two sides are never one mixed list.

Edges of different frames closer than `confluence_tol_atr × 15m ATR20` form one rung.
A rung that holds more than one frame is a CONFLUENCE. Whether a confluence rung
behaves any differently from a single edge is **unmeasured**.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from src.boxes.structure import atr_at
from src.domain.models import ZERO
from src.livemap.interpreter import FORBIDDEN
from src.mtfmap.bars import FRAMES, TAG
from src.mtfmap.frame import Box, Break, Frame, Lookback, MtfMap

WHERE = frozenset({"INSIDE", "ABOVE", "BELOW", "NO_BOX", "NO_MAP"})
#: Which way the 15m last went, and whether it is still there. Descriptive only.
SIDES = frozenset({
    "UP",              # last accepted break was upward, price still above that edge
    "DOWN",            # last accepted break was downward, price still below that edge
    "BACK_INSIDE",     # there was a break, and price has come back through its edge
    "NO_BREAK",        # no accepted break inside the live window
    "NO_MAP",
})
_FORBIDDEN_RE = re.compile(r"\b(" + "|".join(FORBIDDEN) + r")\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class FrameView:
    """One frame, as the reading presents it."""

    tf: str
    status: str                        # READY | INSUFFICIENT_HISTORY | NO_BARS
    note: str
    box: Box | None                    # the frame's current box at its last close
    where: str                         # today's price against that box
    gap: Decimal | None                # signed distance outside the box; None inside
    position: Decimal | None           # 0 at the box low, 1 at its high; None outside
    map_status: str                    # interpreter status at the frame's last close
    market_state: str
    last_break: Break | None
    holding: bool | None               # is price still beyond that break's edge
    arrival: str
    as_of: datetime | None             # the frame's last closed bar
    lookback: Lookback | None
    canvas_bars: int
    live_bars: int
    freeze_time: datetime | None

    def __post_init__(self) -> None:
        if self.where not in WHERE:
            raise ValueError(f"unknown location {self.where!r}")

    @property
    def tag(self) -> str:
        return TAG[self.tf]


@dataclass(frozen=True, slots=True)
class Edge:
    tf: str
    box_id: str
    kind: str
    side: str                          # high | low: which edge of its box
    price: Decimal
    current: bool                      # belongs to that frame's current box

    @property
    def label(self) -> str:
        return f"{TAG[self.tf]} {self.box_id} {'top' if self.side == 'high' else 'bottom'}"


@dataclass(frozen=True, slots=True)
class Rung:
    """Edges that sit at one price, possibly from several frames."""

    price: Decimal                     # the nearest edge in the rung
    edges: tuple[Edge, ...]
    distance: Decimal                  # magnitude, from price
    distance_atr: float                # in 15m ATR20

    @property
    def frames(self) -> tuple[str, ...]:
        have = {e.tf for e in self.edges}
        return tuple(tf for tf in FRAMES if tf in have)

    @property
    def confluence(self) -> bool:
        return len(self.frames) > 1

    @property
    def low(self) -> Decimal:
        return min(e.price for e in self.edges)

    @property
    def high(self) -> Decimal:
        return max(e.price for e in self.edges)

    def names(self) -> str:
        """Every edge by name. The rung's price is only its nearest edge, so when the
        rung spans more than one price each edge also gives its own."""
        first: dict[str, Decimal] = {}
        for e in self.edges:
            first.setdefault(e.label, e.price)
        if self.low == self.high:
            return " = ".join(first)
        return " · ".join(f"{label} {float(p):,.0f}" for label, p in first.items())

    def text(self) -> str:
        mark = f"  [CONFLUENCE {'·'.join(TAG[t] for t in self.frames)}]" \
            if self.confluence else ""
        return f"{float(self.price):>9,.0f}  {self.names()}{mark}"


@dataclass(frozen=True, slots=True)
class MtfReading:
    symbol: str
    now: datetime
    price: Decimal
    atr15: Decimal
    tol: Decimal                       # rung width: confluence_tol_atr × atr15
    frames: tuple[FrameView, ...]      # W, D, 15m
    nesting: tuple[str, ...]
    nested: bool                       # 15m box ⊂ D box ⊂ W box, all three present
    ceilings: tuple[Rung, ...]         # above price, nearest first
    floors: tuple[Rung, ...]           # below price, nearest first

    def view(self, tf: str) -> FrameView:
        return next(v for v in self.frames if v.tf == tf)

    @property
    def side(self) -> str:
        """Which way the 15m last went. The answer to *"15m kis side ja raha hai"*."""
        v = self.view("15m")
        if v.where == "NO_MAP":
            return "NO_MAP"
        if v.last_break is None or v.holding is None:
            return "NO_BREAK"
        if not v.holding:
            return "BACK_INSIDE"
        return "UP" if v.last_break.direction == "up" else "DOWN"

    @property
    def floor(self) -> Rung | None:
        """What price is resting on: the nearest rung below it."""
        return self.floors[0] if self.floors else None

    @property
    def ceiling(self) -> Rung | None:
        return self.ceilings[0] if self.ceilings else None

    def lines(self) -> list[str]:
        out = [f"MTF MAP  {self.symbol}  {self.now:%Y-%m-%d %H:%M}   price "
               f"{float(self.price):,.1f}   15m ATR {float(self.atr15):,.0f}   "
               f"rung width {float(self.tol):,.0f}",
               "WHERE"]
        out += ["  " + _where_line(v, self.price) for v in self.frames]
        out.append(f"15m SIDE  {self.side}")
        f, c = self.floor, self.ceiling
        out.append("  resting on  " + (f"{f.text().strip()}  ({-float(f.distance):+,.0f})"
                                       if f else "— nothing below in view"))
        out.append("  next above  " + (f"{c.text().strip()}  ({float(c.distance):+,.0f})"
                                       if c else "— nothing above in view"))
        out.append("NESTING")
        out += ["  " + s for s in self.nesting]
        out.append("FLOW  (last accepted break in each frame's live window)")
        out += ["  " + _flow_line(v, self.price) for v in self.frames]
        out.append("CEILINGS above price, nearest first")
        out += [f"  +{float(r.distance):<6,.0f} {r.distance_atr:4.1f} ATR  {r.text()}"
                for r in self.ceilings] or ["  — none in view"]
        out.append("FLOORS below price, nearest first")
        out += [f"  -{float(r.distance):<6,.0f} {r.distance_atr:4.1f} ATR  {r.text()}"
                for r in self.floors] or ["  — none in view"]
        out.append("CANVAS")
        out += ["  " + _canvas_line(v) for v in self.frames]
        for line in out:
            hit = _FORBIDDEN_RE.search(line)
            if hit:
                raise ValueError(f"the reading tried to say {hit.group(0)!r}: {line}")
        return out


# ─────────────────────────────────────────────────────────────────────────────
# building it
# ─────────────────────────────────────────────────────────────────────────────
def read(mtf: MtfMap, now: datetime | None = None) -> MtfReading:
    """The reading at `now` (default: the last 15m close). Uses only bars closed by then."""
    now = now if now is not None else mtf.latest_time()
    frames = [mtf.frame(tf, now) for tf in FRAMES]
    m15 = frames[-1]
    if not m15.visible:
        raise ValueError(f"no 15m bar has closed by {now}")
    price = m15.visible[-1].c
    atr15 = (m15.state.atr if m15.ready and m15.state is not None
             else atr_at(m15.visible, len(m15.visible) - 1))
    tol = mtf.params.confluence_tol_atr * atr15
    views = tuple(_view(f, price) for f in frames)
    nesting, nested = _nesting(frames, views, mtf.params.confluence_tol_atr, price)
    ceilings, floors = _ladder(frames, price, atr15, tol, mtf.params.ladder_per_frame)
    return MtfReading(mtf.symbol, now, price, atr15, tol, views, nesting, nested,
                      ceilings, floors)


def _view(frame: Frame, price: Decimal) -> FrameView:
    last = frame.last_bar
    if not frame.ready or frame.state is None:
        return FrameView(frame.tf, frame.status, frame.note, None, "NO_MAP", None, None,
                         "", "", None, None, "", last.close_time if last else None,
                         None, 0, 0, None)
    box = frame.current_box()
    gap = position = None
    if box is None:
        where = "NO_BOX"
    elif price > box.high:
        where, gap = "ABOVE", price - box.high
    elif price < box.low:
        where, gap = "BELOW", price - box.low
    else:
        where = "INSIDE"
        position = (price - box.low) / box.width if box.width > ZERO else None
    brk = frame.last_break()
    holding = None
    if brk is not None and brk.edge is not None:
        holding = price > brk.edge if brk.direction == "up" else price < brk.edge
    st = frame.state
    return FrameView(frame.tf, frame.status, frame.note, box, where, gap, position,
                     st.status, st.market_state, brk, holding, st.arrival.describe(),
                     last.close_time if last else None, frame.lookback,
                     len(frame.canvas), len(frame.live), frame.freeze_time)


def _frame_tol(frame: Frame, mult: Decimal) -> Decimal:
    c = frame.candles
    return mult * atr_at(c, len(c) - 1) if c else ZERO


def _nesting(frames: list[Frame], views: tuple[FrameView, ...], mult: Decimal,
             price: Decimal) -> tuple[tuple[str, ...], bool]:
    """Is the 15m box inside the daily box, and the daily box inside the weekly one?

    Containment is by price, within half the child frame's ATR (`confluence_tol_atr`).
    Time is not compared: a weekly box began months before any 15m box, by construction.
    """
    out: list[str] = []
    nested = True
    boxes = [v.box for v in views]
    for i in range(len(FRAMES) - 1, 0, -1):            # 15m in D, then D in W
        child, parent = boxes[i], boxes[i - 1]
        cname, pname = TAG[FRAMES[i]], TAG[FRAMES[i - 1]]
        if child is None or parent is None:
            nested = False
            if child is None and parent is not None:
                out.append(f"{cname} has no current box; price {float(price):,.0f} is "
                           f"{_against(price, parent)} {parent.label} {parent.band}")
            else:
                missing = [n for n, b in ((cname, child), (pname, parent)) if b is None]
                out.append(f"{cname} in {pname}: no current box on "
                           f"{' and '.join(missing)} at its last close")
            continue
        tol = _frame_tol(frames[i], mult)
        if parent.low - tol <= child.low and child.high <= parent.high + tol:
            out.append(f"{child.label} {child.band}  inside  {parent.label} {parent.band}")
        else:
            nested = False
            if child.low > parent.high:
                rel = f"ABOVE by {float(child.low - parent.high):,.0f}"
            elif child.high < parent.low:
                rel = f"BELOW by {float(parent.low - child.high):,.0f}"
            else:
                rel = "ACROSS its edge"
            out.append(f"{child.label} {child.band}  sits {rel}  {parent.label} {parent.band}")
    if nested:
        out.insert(0, "  ⊂  ".join(f"{b.label}" for b in reversed(boxes) if b))
    return tuple(out), nested


def _against(price: Decimal, box: Box) -> str:
    if price > box.high:
        return f"ABOVE (+{float(price - box.high):,.0f})"
    if price < box.low:
        return f"BELOW ({float(price - box.low):,.0f})"
    return "INSIDE"


def _ladder(frames: list[Frame], price: Decimal, atr15: Decimal, tol: Decimal,
            per_frame: int) -> tuple[tuple[Rung, ...], tuple[Rung, ...]]:
    above: list[Edge] = []
    below: list[Edge] = []
    for f in frames:
        if not f.ready:
            continue
        edges = []
        for b in f.boxes():
            edges.append(Edge(f.tf, b.id, b.kind, "high", b.high, b.current))
            edges.append(Edge(f.tf, b.id, b.kind, "low", b.low, b.current))
        up = sorted((e for e in edges if e.price > price),
                    key=lambda e: (e.price - price, e.box_id))
        dn = sorted((e for e in edges if e.price <= price),
                    key=lambda e: (price - e.price, e.box_id))
        above += _nearest_groups(up, tol, per_frame)
        below += _nearest_groups(dn, tol, per_frame)
    return _rungs(above, price, tol, atr15), _rungs(below, price, tol, atr15)


def _nearest_groups(edges: list[Edge], tol: Decimal, n: int) -> list[Edge]:
    """The edges of the `n` nearest distinct prices of ONE frame. Two boxes of the same
    frame at the same price are one place, so they take one of the `n` slots."""
    out: list[Edge] = []
    anchors: list[Decimal] = []
    for e in edges:
        if any(abs(e.price - a) <= tol for a in anchors):
            out.append(e)
            continue
        if len(anchors) == n:
            break
        anchors.append(e.price)
        out.append(e)
    return out


def _rungs(edges: list[Edge], price: Decimal, tol: Decimal,
           atr15: Decimal) -> tuple[Rung, ...]:
    """Merge edges from all frames into rungs, nearest first. The nearest edge of each
    rung anchors it and nothing chains: an edge joins a rung only if it lies within
    `tol` of that rung's anchor."""
    order = sorted(edges, key=lambda e: (abs(e.price - price), FRAMES.index(e.tf), e.box_id))
    rungs: list[list[Edge]] = []
    for e in order:
        for r in rungs:
            if abs(e.price - r[0].price) <= tol:
                r.append(e)
                break
        else:
            rungs.append([e])
    out = []
    for r in rungs:
        dist = abs(r[0].price - price)
        out.append(Rung(r[0].price, tuple(r), dist,
                        float(dist / atr15) if atr15 > ZERO else 0.0))
    return tuple(out)


# ─────────────────────────────────────────────────────────────────────────────
# words
# ─────────────────────────────────────────────────────────────────────────────
def _when(v: FrameView) -> str:
    if v.as_of is None:
        return ""
    if v.tf == "1w":
        return f"week to {v.as_of:%Y-%m-%d}"
    if v.tf == "1d":
        return f"close {v.as_of:%Y-%m-%d}"
    return f"{v.as_of:%Y-%m-%d %H:%M}"


def _where_line(v: FrameView, price: Decimal) -> str:
    head = f"{v.tag:<4}"
    if v.where == "NO_MAP":
        return f"{head}no map — {v.status}: {v.note}"
    if v.box is None:
        return (f"{head}no current box at its last close ({_when(v)}): "
                f"{v.map_status.lower().replace('_', ' ')}, {v.market_state.lower()}")
    box = f"{v.box.label} {v.box.band} ({v.box.kind})"
    if v.where == "INSIDE":
        pos = f"{float(v.position):.2f}" if v.position is not None else "—"
        return f"{head}{box}: price INSIDE at {pos} of its height   [{_when(v)}]"
    sign = "+" if v.gap is not None and v.gap > 0 else ""
    return (f"{head}{box}: price {v.where} it by {sign}{float(v.gap):,.0f}   "
            f"[{_when(v)} — this frame has not closed a bar since]")


def _flow_line(v: FrameView, price: Decimal) -> str:
    head = f"{v.tag:<4}"
    if v.where == "NO_MAP":
        return f"{head}—"
    tail = f"status {v.map_status} · {v.market_state}"
    b = v.last_break
    if b is None:
        return f"{head}no accepted break since {_short(v.freeze_time)} · {tail}"
    edge = f" {float(b.edge):,.0f}" if b.edge is not None else ""
    hold = ""
    if v.holding is not None and b.edge is not None:
        d = price - b.edge
        hold = (f", price still beyond it ({float(d):+,.0f})" if v.holding
                else f", price back through it ({float(d):+,.0f})")
    return (f"{head}{b.direction.upper()} through {b.box_id or '?'}{edge} at "
            f"{_short(b.at)}{hold} · {tail}")


def _canvas_line(v: FrameView) -> str:
    head = f"{v.tag:<4}"
    lb = v.lookback
    if lb is None:
        return f"{head}—"
    short = lb.available < lb.limit_max
    why = {"root": (f"every bar there is, {lb.available}" if short
                    else "max applied: no parent to anchor on"),
           "flow": f"back to {lb.anchor}, where the parent's flow began",
           "raised_to_min": f"{lb.anchor} began only {lb.wanted} bars back; min applied",
           "capped_at_max": f"{lb.anchor} began {lb.wanted} bars back; max applied",
           "no_parent_map": "parent had no map; max applied"}[lb.rule]
    return (f"{head}{v.canvas_bars} bars frozen [limits {lb.limit_min}-{lb.limit_max}] "
            f"({why}) · frozen at {_short(v.freeze_time)} · {v.live_bars} live bars since")


def _short(t: datetime | None) -> str:
    if t is None:
        return "—"
    return f"{t:%Y-%m-%d}" if (t.hour, t.minute) in ((9, 15), (15, 30)) else \
        f"{t:%Y-%m-%d %H:%M}"
