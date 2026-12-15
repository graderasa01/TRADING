#!/usr/bin/env python3
"""
mtfmap_golden.py — the multi-timeframe map's output as JSON, for another
implementation to match exactly. Steps T1 to T4 of `CHART1-MAP-PORT-PLAN.md`.

    python tools/mtfmap_golden.py --synthetic
    python tools/mtfmap_golden.py --chart1 PATH/kite-nifty-bank-1m-60d.json
    python tools/mtfmap_golden.py --candles PATH/candles.json --symbol "SBIN"
    python tools/mtfmap_golden.py --synthetic --lean-check

Writes `reports/golden/<symbol>_<last session>.json` (gitignored) unless `--out` says
otherwise, and prints one line per reading.

## Why

chart1 is getting a TypeScript copy of `src/mtfmap` and of the parts of `src/boxes` and
`src/livemap` it runs on. A copy that "looks about right" would think differently in
ways nobody would notice. So the Python map writes down everything it decides — every
box, every break, every rung — for a set of candles and a set of moments, and the copy
must produce the same file. A box id or an edge that differs is a failing test there.

## The file

```
format      "mtfmap-golden/4"
float_sum   how this Python's sum() adds floats: "neumaier" (3.12 and later) or "plain"
params      the MtfParams the map ran with
constants   every scalar constant of the ported modules, by module
candles     the input, per timeframe: [open_ms, close_ms, o, h, l, c, synthetic]
snapshots   every frozen map the readings were built on, once each (step T2):
              tf, from_ms (the canvas's first bar), bars (how many), version, symbol,
              built_at_ms, built_at_index, first_index,
              nodes       every field of every node, as MapSnapshot holds it
              relations   src, kind, dst, at, detail
live        for every snapshot, its live frontier (step T3): tf, from_ms, bars, version,
            live_bars (the longest live window any reading puts on it),
              finalised       every node the frontier froze, every field
              current, left   the frontier's two live nodes at the end, every field
              pool_at_end     the node ids the interpreter's pool holds on the last bar
              steps           one per live bar: the frontier's reading (every field but
                              the micro view) and the interpreter's state (where price
                              is, the break levels, status, market state, arrival)
readings    one per moment ("now"), each a 15m close:
              price, atr (of atr_tf: "15m"), tol, scan (false), side, nested, nesting
              frames      1w, 1d, 15m: status, lookback, freeze, boxes, last_break,
                          state, view
              ceilings / floors   rungs, nearest first, with their edges
              lines       the reader's own text
scans       scan readings (step T4): `read_scan(map, now, quote)`, no 15m frame, the
            price a quote. One moment per day the readings fall on, 08:45 IST, before
            that day's daily bar exists; quotes: the last daily close, that ± one daily
            ATR20 (to a 0.05 tick), and the edges of the daily frame's current box.
            The same shape as a reading, with atr_tf "1d", scan true, frames 1w, 1d.
```

Times are epoch milliseconds (UTC); the map itself works in Asia/Kolkata. Prices and
every other `Decimal` are strings, exactly as Python holds them. Most are exact: sums,
differences, and means over 20 bars. A mean over fewer real bars (a synthetic bar in the
window), `position` and `atr` can need rounding; the file records the decimal context
that did it (`decimal`: 28 significant digits, half-even), which `decimal.js` can be set
to. In the readings `distance_atr` is the only float, because the reader computes it as
one. A snapshot's nodes carry the box engine's own floats (`score`, `parts`, `migration`,
`measurements`) as JSON numbers, which read back as the same doubles. Some of them are
sums, and Python 3.12 changed how `sum()` adds floats (compensated, Neumaier), so
`float_sum` says which way this file was made. The file is written one candle, one
snapshot and one reading per line, so a change shows up as a readable diff. No value is
NaN or infinite: writing one fails.

## A snapshot, rebuilt

Each snapshot names its canvas: `bars` candles of `candles[tf]`, starting at the one
whose open is `from_ms`. `build_snapshot(those candles, symbol, version=version)` gives
the snapshot again. That is the box engine on its own (adaptive, structure, hierarchy,
snapshot), before the live frontier and the reader run on it, so the port can match it
first.

## A live run, rebuilt

A run's live bars are the `live_bars` candles of `candles[tf]` right after its canvas.
`run(snapshot, canvas, live)` gives the frontier again, and `Interpreter(snapshot,
frontier).read(r)` gives each step's state. A reading's frame uses a prefix of that
window. The frontier reads no bar after the one it is on, so a run over the first k live
bars makes the same first k steps. The interpreter's pool is not causal in that way: a
node frozen on a later bar can have ended earlier. No field of a step's state reads the
pool, and `pool_at_end` is taken on the last bar, where both agree.

The state leaves out what the port leaves out: the references, the next zones above and
below, the space to them, the route and the corridor. The map's own output reads none of
them (the reader takes the status, the market state, the arrival and the ATR).

## A scan, rebuilt

`read_scan(map, now, quote)` on a map of the file's candles gives each scan again, with
`now` from `now_ms` and the quote from `price`. A scan reads the weekly and daily frames
only, so the 15m cut cannot touch it.

## Lean check

`--lean-check` builds every reading twice: as is, and with the parts the chart1 port
leaves out switched off (the micro observer, the route and the corridor). It prints how
many readings differ and writes nothing. Zero is the condition for leaving those parts
behind; `tests/test_mtfmap_golden.py` keeps checking it.

## Inputs

- `--synthetic`: `tools/mtfmap_synthetic.py`. Not a market.
- `--chart1`: chart1's recorded candle files, `{"series": {key: [[start_ms, end_ms, o,
  h, l, c, quality], ...]}}`, 1m rows. chart1's quality maps as: LIVE, BACKFILL,
  HISTORICAL → a real bar; SYNTHETIC, GAP → `synthetic` (left out of every fold, as in
  spec 02); LIVE_PARTIAL or anything else → refused, because a forming bar must never
  reach the map.
- `--candles`: a file holding this format's `candles` block (a golden file works too).
  Use it to bring daily bars from a broker. Give `1d` and `15m`: a reading's price is the
  last 15m close, so the reader needs 15m bars. `1w` is folded from `1d` when absent.

The 15m input is cut to what the readings reach: more than the 15m frame's maximum
canvas before each freeze point, and every bar since the daily box each 15m lookback is
anchored on. The cut changes no box, no lookback and no line of text (the test checks
it); it only keeps the file small. Two numbers count the bars in the file and so can be
smaller than in a run over all history: a frame's `visible_bars`, and a 15m lookback's
`available`.

**Observation only.** The map describes where price is. Nothing in this file is a
signal, and the map has no outcome validation (D-032).
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import importlib
import inspect
import json
import re
import sys
from collections.abc import Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_EVEN, Decimal, getcontext
from pathlib import Path
from typing import Any
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools import _console  # noqa: E402,F401

import src.boxes.adaptive as _adaptive  # noqa: E402
import src.boxes.frontier as _frontier  # noqa: E402
import src.boxes.hierarchy as _hierarchy  # noqa: E402
import src.boxes.snapshot as _snapshot  # noqa: E402
import src.boxes.structure as _structure  # noqa: E402
import src.livemap.interpreter as _interpreter  # noqa: E402
import src.mtfmap.bars as _bars  # noqa: E402
import src.mtfmap.frame as _frame  # noqa: E402
import src.mtfmap.reader as _reader  # noqa: E402
from src.boxes.frontier import Reading as FrontierReading  # noqa: E402
from src.domain.models import IST, Candle, to_decimal  # noqa: E402
from src.livemap.interpreter import Interpreter, MapState  # noqa: E402
from src.mtfmap.bars import FRAMES, daily, fifteen_minute, visible, weekly  # noqa: E402
from src.mtfmap.frame import Box, Break, Frame, Lookback, MtfMap, freeze_index  # noqa: E402
from src.mtfmap.params import MtfParams  # noqa: E402
from src.mtfmap.reader import Edge, FrameView, MtfReading, Rung, read, read_scan  # noqa: E402

FORMAT = "mtfmap-golden/4"
ABOUT = ("TRADING src/mtfmap output, for the chart1 port to match exactly "
         "(CHART1-MAP-PORT-PLAN.md, T1 to T4). Observation only: nothing here is a "
         "signal.")

#: How `sum()` adds floats here. Python 3.12 made it compensated (Neumaier), so a sum of
#: the same floats can end one bit apart on 3.11. A port must add the same way.
FLOAT_SUM = "neumaier" if sys.version_info >= (3, 12) else "plain"

#: The modules the chart1 port copies. Their constants go into every file, so the port
#: can check it runs with the same numbers.
PORTED = (_adaptive, _structure, _hierarchy, _snapshot, _frontier, _interpreter,
          _bars, _frame, _reader)

#: Constants the ported modules import from modules the port does not copy.
ALSO_USED = (("src.domain.models", ("TF_MINUTES", "SESSION_TIMEFRAMES")),
             ("src.feed.replay_feed", ("SESSION_OPEN", "SESSION_LAST_CANDLE")))

#: What the lean port leaves out, and the value each one returns while switched off.
LEAN_OFF: tuple[tuple[str, Any], ...] = (
    ("src.boxes.micro.MicroObserver.observe", None),
    ("src.livemap.interpreter.measure_route", None),
    ("src.livemap.interpreter.build_corridor", ()),
)

#: chart1's candle quality → is the bar real? Anything not listed is refused.
CHART1_REAL = {"LIVE": True, "BACKFILL": True, "HISTORICAL": True,
               "SYNTHETIC": False, "GAP": False}

#: When the file's scans run: before the open, so that day's daily bar is not visible.
SCAN_TIME = time(8, 45)
#: The scans' quotes are rounded to this tick, like a quote from a broker.
QUOTE_TICK = Decimal("0.05")

#: 15m bars kept before each reading's freeze point, beyond the 15m frame's maximum
#: canvas. One bar more than the maximum already keeps every lookback rule as it is; the
#: rest is margin.
MARGIN_BARS = 25

_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
_SKIP = object()


# ─────────────────────────────────────────────────────────────────────────────
# small conversions
# ─────────────────────────────────────────────────────────────────────────────
def ms(t: datetime | None) -> int | None:
    """Epoch milliseconds, by integer arithmetic (no float rounding)."""
    if t is None:
        return None
    if t.tzinfo is None:
        raise ValueError(f"naive datetime {t}")
    return (t - _EPOCH) // timedelta(milliseconds=1)


def from_ms(x: int) -> datetime:
    if not isinstance(x, int) or isinstance(x, bool):
        raise ValueError(f"a time must be integer milliseconds, got {x!r}")
    return (_EPOCH + timedelta(milliseconds=x)).astimezone(IST)


def dec(x: Decimal | None) -> str | None:
    return None if x is None else str(x)


# ─────────────────────────────────────────────────────────────────────────────
# inputs
# ─────────────────────────────────────────────────────────────────────────────
def synthetic_bars() -> tuple[str, dict[str, list[Candle]]]:
    from tools.mtfmap_synthetic import SYMBOL, synthetic_15m

    m15 = synthetic_15m()
    d = daily(m15)
    return SYMBOL, {"1w": weekly(d), "1d": d, "15m": m15}


def chart1_minutes(path: Path, series: str) -> tuple[str, list[Candle]]:
    """1m candles from one series of a chart1 recorded file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    have = raw.get("series") or {}
    if series not in have:
        raise ValueError(f"{path.name}: no series {series!r}; it has {sorted(have)}")
    name, _, tf = series.rpartition("|")
    if tf != "1m":
        raise ValueError(f"{series!r}: only 1m series can be folded into the map's bars")
    symbol = name.rsplit(":", 1)[-1]
    out: list[Candle] = []
    for row in have[series]:
        start, end, o, h, low, c, quality = row
        real = CHART1_REAL.get(quality)
        if real is None:
            raise ValueError(f"{series} {start}: quality {quality!r} is not a closed bar; "
                             "a forming or unknown bar must never reach the map")
        out.append(Candle(symbol, "1m", from_ms(start), from_ms(end), to_decimal(o),
                          to_decimal(h), to_decimal(low), to_decimal(c),
                          synthetic=not real))
    return symbol, out


def bars_from_minutes(m1: Sequence[Candle]) -> dict[str, list[Candle]]:
    d = daily(m1)
    return {"1w": weekly(d), "1d": d, "15m": fifteen_minute(m1)}


def candles_to_json(bars: Mapping[str, Sequence[Candle]]) -> dict[str, list[list[Any]]]:
    return {tf: [[ms(k.open_time), ms(k.close_time), str(k.o), str(k.h), str(k.l),
                  str(k.c), k.synthetic] for k in bars.get(tf, ())]
            for tf in FRAMES}


def candles_from_json(block: Mapping[str, Any], symbol: str) -> dict[str, list[Candle]]:
    """The inverse of `candles_to_json`. Prices may be strings or JSON numbers."""
    out: dict[str, list[Candle]] = {}
    for tf in FRAMES:
        rows = block.get(tf) or []
        out[tf] = [Candle(symbol, tf, from_ms(a), from_ms(b), to_decimal(o), to_decimal(h),
                          to_decimal(low), to_decimal(c), synthetic=bool(s))
                   for a, b, o, h, low, c, s in rows]
    if out["1d"] and not out["1w"]:
        out["1w"] = weekly(out["1d"])
    return out


def pick_nows(m15: Sequence[Candle], sessions: int, days: int) -> list[datetime]:
    """Every real 15m close of the last `sessions` sessions, after the last close of
    each of the `days` sessions before them. Oldest first."""
    if sessions < 0 or days < 0:
        raise ValueError("sessions and days must not be negative")
    by_day: dict[date, list[Candle]] = {}
    for k in m15:
        if not k.synthetic:
            by_day.setdefault(k.session_date, []).append(k)
    order = sorted(by_day)
    n = len(order)
    recent = order[max(0, n - sessions):] if sessions else []
    earlier = order[max(0, n - len(recent) - days):n - len(recent)]
    nows = [by_day[d][-1].close_time for d in earlier]
    for d in recent:
        nows += [k.close_time for k in by_day[d]]
    if not nows:
        raise ValueError("no 15m close to read at")
    return nows


def trim_15m(symbol: str, bars: Mapping[str, Sequence[Candle]], nows: Sequence[datetime],
             params: MtfParams) -> dict[str, list[Candle]]:
    """Drop the 15m bars no reading reaches. For every `now` this keeps more than the
    15m frame's maximum canvas before its freeze point, and every bar since the start
    of the daily box its lookback is anchored on, from the start of a session. So no
    canvas, no lookback and no line of text changes. Daily and weekly bars stay whole."""
    m15 = sorted(bars["15m"], key=lambda k: k.open_time)
    whole = MtfMap(bars, symbol, params)
    keep = params.m15.lookback_max_bars + MARGIN_BARS
    start: datetime | None = None
    for now in nows:
        vis = visible(m15, now)
        at = freeze_index(vis)
        if at is None:
            return {tf: list(bars[tf]) for tf in FRAMES}
        here = vis[max(0, at - keep)].open_time
        anchor = whole.frame("1d", vis[at].open_time).flow_anchor()
        if anchor is not None:
            here = min(here, anchor.start)
        start = here if start is None else min(start, here)
    if start is None:
        return {tf: list(bars[tf]) for tf in FRAMES}
    day = start.astimezone(IST).date()
    return {"1w": list(bars["1w"]), "1d": list(bars["1d"]),
            "15m": [k for k in m15 if k.session_date >= day]}


# ─────────────────────────────────────────────────────────────────────────────
# the map's output
# ─────────────────────────────────────────────────────────────────────────────
def box_json(b: Box) -> dict[str, Any]:
    return {"id": b.id, "kind": b.kind, "low": dec(b.low), "high": dec(b.high),
            "start_ms": ms(b.start), "end_ms": ms(b.end), "current": b.current,
            "parent": b.parent}


def break_json(b: Break | None) -> dict[str, Any] | None:
    if b is None:
        return None
    return {"direction": b.direction, "box": b.box_id, "edge": dec(b.edge),
            "at_ms": ms(b.at)}


def lookback_json(lb: Lookback | None) -> dict[str, Any] | None:
    if lb is None:
        return None
    return {"bars": lb.bars, "rule": lb.rule, "min": lb.limit_min, "max": lb.limit_max,
            "available": lb.available, "wanted": lb.wanted, "anchor": lb.anchor,
            "anchor_ms": ms(lb.anchor_time)}


def edge_json(e: Edge) -> dict[str, Any]:
    return {"tf": e.tf, "box": e.box_id, "kind": e.kind, "side": e.side,
            "price": dec(e.price), "current": e.current}


def rung_json(r: Rung) -> dict[str, Any]:
    return {"price": dec(r.price), "low": dec(r.low), "high": dec(r.high),
            "distance": dec(r.distance), "distance_atr": r.distance_atr,
            "frames": list(r.frames), "confluence": r.confluence,
            "edges": [edge_json(e) for e in r.edges]}


def frame_json(f: Frame, v: FrameView) -> dict[str, Any]:
    st = f.state
    return {
        "tf": f.tf, "status": f.status, "note": f.note,
        "visible_bars": len(f.visible), "canvas_bars": len(f.canvas),
        "live_bars": len(f.live), "as_of_ms": ms(v.as_of), "freeze_ms": ms(f.freeze_time),
        "lookback": lookback_json(f.lookback),
        "boxes": [box_json(b) for b in f.boxes()],
        "last_break": break_json(f.last_break()),
        "state": None if st is None else {
            "status": st.status, "market_state": st.market_state,
            "arrival": st.arrival.describe(), "atr": dec(st.atr)},
        "view": {"where": v.where, "box": v.box.id if v.box else None,
                 "gap": dec(v.gap), "position": dec(v.position), "holding": v.holding},
    }


def reading_json(mtf: MtfMap, r: MtfReading) -> dict[str, Any]:
    return {
        "now_ms": ms(r.now), "now": r.now.astimezone(IST).isoformat(),
        "price": dec(r.price), "atr": dec(r.atr), "atr_tf": r.atr_tf, "tol": dec(r.tol),
        "scan": r.scan, "side": r.side, "nested": r.nested, "nesting": list(r.nesting),
        "frames": [frame_json(mtf.frame(v.tf, r.now), v) for v in r.frames],
        "ceilings": [rung_json(x) for x in r.ceilings],
        "floors": [rung_json(x) for x in r.floors],
        "lines": r.lines(),
    }


def readings(symbol: str, bars: Mapping[str, Sequence[Candle]], nows: Sequence[datetime],
             params: MtfParams, mtf: MtfMap | None = None) -> list[dict[str, Any]]:
    """One fresh map, read at every `now`. Fresh, so nothing is shared with a run that
    had different code switched on. Pass `mtf` to read one you hold."""
    mtf = mtf or MtfMap(bars, symbol, params)
    return [reading_json(mtf, read(mtf, now)) for now in nows]


def scan_moments(nows: Sequence[datetime]) -> list[datetime]:
    """08:45 IST on every day the readings fall on, oldest first."""
    days = sorted({n.astimezone(IST).date() for n in nows})
    return [datetime.combine(d, SCAN_TIME, tzinfo=IST) for d in days]


def to_tick(x: Decimal) -> Decimal:
    return (x / QUOTE_TICK).to_integral_value(rounding=ROUND_HALF_EVEN) * QUOTE_TICK


def scan_quotes(mtf: MtfMap, now: datetime) -> list[Decimal]:
    """The quotes a scan at `now` is read with: the last daily close, that ± one daily
    ATR20 on the tick, and both edges of the daily frame's current box, which put the
    quote exactly on an edge. Positive and distinct, in that order."""
    day = mtf.frame("1d", now)
    if not day.visible:
        return []
    close = day.visible[-1].c
    atr = read_scan(mtf, now, close).atr
    quotes = [close, to_tick(close + atr), to_tick(close - atr)]
    box = day.current_box()
    if box is not None:
        quotes += [box.high, box.low]
    out: list[Decimal] = []
    for q in quotes:
        if q > 0 and q not in out:
            out.append(q)
    return out


def scans(mtf: MtfMap, nows: Sequence[datetime]) -> list[dict[str, Any]]:
    """Every scan reading of the file: each moment of `scan_moments`, each quote."""
    return [reading_json(mtf, read_scan(mtf, now, q))
            for now in scan_moments(nows) for q in scan_quotes(mtf, now)]


def plain(value: Any) -> Any:
    """A node, a relation or a rotation as JSON values: Decimal as its string, tuples
    as lists, dataclasses as their fields in order."""
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, tuple | list):
        return [plain(v) for v in value]
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: plain(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if value is None or isinstance(value, bool | int | float | str):
        return value
    raise TypeError(f"no JSON form for {type(value).__name__}")


def snapshot_json(f: Frame) -> dict[str, Any]:
    s, canvas = f.snapshot, f.canvas
    if s is None or not canvas:
        raise ValueError(f"{f.tf} frame has no snapshot")
    return {"tf": f.tf, "from_ms": ms(canvas[0].open_time), "bars": len(canvas),
            "version": s.version, "symbol": s.symbol, "built_at_ms": ms(s.built_at),
            "built_at_index": s.built_at_index, "first_index": s.first_index,
            "nodes": [plain(n) for n in s.nodes],
            "relations": [plain(r) for r in s.relations]}


def canvas_of(bars: Mapping[str, Sequence[Candle]], s: Mapping[str, Any]) -> list[Candle]:
    """The canvas a snapshot was built on: `bars` candles of its timeframe, from the one
    that opened at `from_ms`. The port finds it the same way."""
    rows = list(bars[s["tf"]])
    start = next((i for i, k in enumerate(rows) if ms(k.open_time) == s["from_ms"]), None)
    if start is None or start + s["bars"] > len(rows):
        raise ValueError(f"the file has no canvas for {s['version']}")
    return rows[start:start + s["bars"]]


def snapshots(mtf: MtfMap, nows: Sequence[datetime]) -> list[dict[str, Any]]:
    """Every frozen map the readings at `nows` stand on, once each, in the order the
    readings first reach them (frames 1w, 1d, 15m). Two moments on one canvas share a
    snapshot; if they ever disagreed, that is a bug and this raises."""
    seen: dict[tuple[str, int, int], dict[str, Any]] = {}
    for now in nows:
        for tf in FRAMES:
            f = mtf.frame(tf, now)
            if f.snapshot is None:
                continue
            s = snapshot_json(f)
            key = (s["tf"], s["from_ms"], s["bars"])
            if key in seen and seen[key] != s:
                raise AssertionError(f"one canvas, two snapshots: {key}")
            seen.setdefault(key, s)
    return list(seen.values())


def frontier_reading_json(r: FrontierReading) -> dict[str, Any]:
    """A frontier reading: every field but the micro view, which the port leaves out."""
    return {f.name: plain(getattr(r, f.name)) for f in dataclasses.fields(r)
            if f.name != "micro"}


def state_json(st: MapState) -> dict[str, Any]:
    """The interpreter's state, the part the port copies."""
    cur, arr = st.current, st.arrival
    return {
        "index": st.index, "at_ms": ms(st.at), "price": dec(st.price), "atr": dec(st.atr),
        "current": None if cur is None else {
            "id": cur.id, "kind": cur.kind, "low": dec(cur.low), "high": dec(cur.high),
            "status": cur.status, "position": dec(cur.position), "location": cur.location,
            "parent_id": cur.parent_id, "parent_low": dec(cur.parent_low),
            "parent_high": dec(cur.parent_high),
            "position_in_parent": dec(cur.position_in_parent)},
        "break_up": dec(st.break_up), "break_down": dec(st.break_down),
        "interaction": st.interaction, "status": st.status,
        "market_state": st.market_state,
        "arrival": {"from_id": arr.from_id, "direction": arr.direction,
                    "bars_in_transit": arr.bars_in_transit, "describe": arr.describe()},
        "left_id": st.left_id, "left_edge": dec(st.left_edge),
        "left_low": dec(st.left_low), "left_high": dec(st.left_high),
    }


def live_json(f: Frame) -> dict[str, Any]:
    fr, s = f.frontier, f.snapshot
    if fr is None or s is None or not f.canvas:
        raise ValueError(f"{f.tf} frame has no live run")
    it = Interpreter(s, fr)
    return {"tf": f.tf, "from_ms": ms(f.canvas[0].open_time), "bars": len(f.canvas),
            "version": s.version, "live_bars": len(f.live),
            "finalised": [plain(n) for n in fr.history()],
            "current": plain(fr.current), "left": plain(fr.left),
            "pool_at_end": [n.id for n in it.pool_at(len(fr.candles) - 1)],
            "steps": [{"reading": frontier_reading_json(r), "state": state_json(it.read(r))}
                      for r in fr.readings]}


def live_runs(mtf: MtfMap, nows: Sequence[datetime]) -> list[dict[str, Any]]:
    """For every snapshot, in the order of `snapshots()`, the frontier over the longest
    live window a reading at `nows` puts on it. Every shorter window is a prefix."""
    longest: dict[tuple[str, int, int], Frame] = {}
    for now in nows:
        for tf in FRAMES:
            f = mtf.frame(tf, now)
            if f.snapshot is None or f.frontier is None:
                continue
            key = (tf, ms(f.canvas[0].open_time), len(f.canvas))
            if key not in longest or len(f.live) > len(longest[key].live):
                longest[key] = f
    return [live_json(f) for f in longest.values()]


def params_json(p: MtfParams) -> dict[str, Any]:
    return {"weekly": [p.weekly.lookback_min_bars, p.weekly.lookback_max_bars],
            "daily": [p.daily.lookback_min_bars, p.daily.lookback_max_bars],
            "m15": [p.m15.lookback_min_bars, p.m15.lookback_max_bars],
            "confluence_tol_atr": str(p.confluence_tol_atr),
            "ladder_per_frame": p.ladder_per_frame,
            "scan_confluence_tol_atr": str(p.scan_confluence_tol_atr)}


def _const_json(value: Any) -> Any:
    if value is None or isinstance(value, bool | int | float | str):
        return value
    if isinstance(value, time):
        return value.isoformat()
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, tuple | list):
        items = [_const_json(v) for v in value]
        return _SKIP if any(i is _SKIP for i in items) else items
    if isinstance(value, frozenset | set):
        items = [_const_json(v) for v in value]
        return _SKIP if any(i is _SKIP for i in items) else sorted(items, key=str)
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        items = {k: _const_json(v) for k, v in sorted(value.items())}
        return _SKIP if any(i is _SKIP for i in items.values()) else items
    return _SKIP


def constants() -> dict[str, dict[str, Any]]:
    """Every constant (an UPPER_CASE name assigned at the top of the module) each
    ported module defines, when it can be written as JSON. Imported names are listed
    under the module that defines them, if that one is ported."""
    out: dict[str, dict[str, Any]] = {}
    for mod in PORTED:
        own = set(re.findall(r"^([A-Z][A-Z0-9_]*)\s*(?::[^=\n]*)?=", inspect.getsource(mod),
                             flags=re.MULTILINE))
        here = {name: _const_json(value) for name, value in vars(mod).items()
                if name in own}
        out[mod.__name__] = {k: v for k, v in sorted(here.items()) if v is not _SKIP}
    for modname, names in ALSO_USED:
        mod = importlib.import_module(modname)
        out[modname] = {n: _const_json(getattr(mod, n)) for n in names}
    return out


def golden(symbol: str, bars: Mapping[str, Sequence[Candle]], nows: Sequence[datetime], *,
           source: str, params: MtfParams | None = None, synthetic: bool = False,
           made_with: Mapping[str, Any] | None = None) -> dict[str, Any]:
    params = params or MtfParams()
    mtf = MtfMap(bars, symbol, params)
    reads = readings(symbol, bars, nows, params, mtf)
    return {
        "format": FORMAT, "about": ABOUT, "symbol": symbol, "source": source,
        "synthetic": synthetic, "made_with": dict(made_with or {}),
        "tz": "Asia/Kolkata",
        "decimal": {"prec": getcontext().prec, "rounding": getcontext().rounding},
        "float_sum": FLOAT_SUM,
        "params": params_json(params), "constants": constants(),
        "candles": candles_to_json(bars),
        "snapshots": snapshots(mtf, nows),
        "live": live_runs(mtf, nows),
        "readings": reads,
        "scans": scans(mtf, nows),
    }


# ─────────────────────────────────────────────────────────────────────────────
# lean check
# ─────────────────────────────────────────────────────────────────────────────
@contextmanager
def lean_parts_off() -> Iterator[dict[str, mock.MagicMock]]:
    """The micro observer, the route and the corridor, switched off for the block.
    Yields the stand-ins by name, so a caller can see each one was really called."""
    with ExitStack() as stack:
        yield {target: stack.enter_context(mock.patch(target, return_value=value))
               for target, value in LEAN_OFF}


def lean_check(symbol: str, bars: Mapping[str, Sequence[Candle]],
               nows: Sequence[datetime], params: MtfParams | None = None,
               full: Sequence[dict[str, Any]] | None = None) -> list[int]:
    """Indices of the readings that change when the lean parts are off. Empty = none.

    Raises if a part was never called: then switching it off proved nothing, and
    `LEAN_OFF` names something the map no longer uses."""
    params = params or MtfParams()
    full = list(full) if full is not None else readings(symbol, bars, nows, params)
    with lean_parts_off() as stand_ins:
        lean = readings(symbol, bars, nows, params)
    idle = [t for t, m in stand_ins.items() if not m.called]
    if idle:
        raise AssertionError(f"switched off but never called, so the check proves "
                             f"nothing: {idle}")
    return [i for i, (a, b) in enumerate(zip(full, lean, strict=True)) if a != b]


# ─────────────────────────────────────────────────────────────────────────────
# writing
# ─────────────────────────────────────────────────────────────────────────────
def _one(x: Any) -> str:
    """One value on one line. NaN and infinity are refused: JSON has neither."""
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _rows(rows: Sequence[Any], indent: str) -> str:
    if not rows:
        return "[]"
    body = ",\n".join(f"{indent} {_one(r)}" for r in rows)
    return f"[\n{body}\n{indent}]"


def _runs(runs: Sequence[Mapping[str, Any]], indent: str) -> str:
    """Each run's own fields on one line, then one line per step."""
    if not runs:
        return "[]"
    body = []
    for run in runs:
        head = _one({k: v for k, v in run.items() if k != "steps"})[:-1]
        body.append(f'{indent} {head},"steps":{_rows(run["steps"], indent + " ")}}}')
    return "[\n" + ",\n".join(body) + f"\n{indent}]"


def dumps(g: Mapping[str, Any]) -> str:
    """The file: one key per line at the top, one candle, one snapshot, one live step,
    one reading and one scan per line."""
    head = [f" {json.dumps(k)}: {_one(v)}" for k, v in g.items()
            if k not in ("candles", "snapshots", "live", "readings", "scans")]
    series = [f"  {json.dumps(tf)}: {_rows(rows, '  ')}"
              for tf, rows in g["candles"].items()]
    text = ("{\n" + ",\n".join(head) + ",\n"
            ' "candles": {\n' + ",\n".join(series) + "\n },\n"
            f' "snapshots": {_rows(g["snapshots"], " ")},\n'
            f' "live": {_runs(g["live"], " ")},\n'
            f' "readings": {_rows(g["readings"], " ")},\n'
            f' "scans": {_rows(g["scans"], " ")}\n}}\n')
    if json.loads(text) != g:
        raise AssertionError("the written file does not read back as the golden")
    return text


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _summary(r: Mapping[str, Any]) -> str:
    st = " ".join(f"{f['tf']} {f['status'].split('_')[0]}" for f in r["frames"])
    return (f"{r['now'][:16].replace('T', ' ')}  price {r['price']:>10}  side "
            f"{r['side']:<11} {st}  floors {len(r['floors'])} ceilings {len(r['ceilings'])}")


# ─────────────────────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0].strip())
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--synthetic", action="store_true",
                     help="the SYNTHETIC market in tools/mtfmap_synthetic.py")
    src.add_argument("--chart1", type=Path, metavar="PATH",
                     help="a chart1 recorded candle file (1m rows)")
    src.add_argument("--candles", type=Path, metavar="PATH",
                     help="a file holding a `candles` block (a golden file works)")
    ap.add_argument("--series", default="KITE:NSE:NIFTY BANK|1m",
                    help="with --chart1: the series key (default %(default)s)")
    ap.add_argument("--symbol", help="with --candles: the symbol (default: the file's)")
    ap.add_argument("--sessions", type=int, default=2,
                    help="read every 15m close of the last N sessions (default %(default)s)")
    ap.add_argument("--days", type=int, default=10,
                    help="and the last close of each of the N sessions before them "
                         "(default %(default)s)")
    ap.add_argument("--out", type=Path, help="output path (default reports/golden/...)")
    ap.add_argument("--lean-check", action="store_true",
                    help="build every reading twice, the second time with micro, route and "
                         "corridor off; print how many differ; write nothing")
    args = ap.parse_args(argv)

    from src.config.loader import load_config

    params = MtfParams.from_config(load_config(strict=False))
    if args.synthetic:
        symbol, bars = synthetic_bars()
        source = "synthetic: tools/mtfmap_synthetic.py (not a market)"
    elif args.chart1:
        symbol, m1 = chart1_minutes(args.chart1, args.series)
        bars = bars_from_minutes(m1)
        source = f"chart1 recorded file {args.chart1.name}, series {args.series}"
    else:
        raw = json.loads(args.candles.read_text(encoding="utf-8"))
        block = raw.get("candles", raw)
        symbol = args.symbol or raw.get("symbol") or "CANDLES"
        bars = candles_from_json(block, symbol)
        source = f"candles file {args.candles.name}"
    nows = pick_nows(bars["15m"], args.sessions, args.days)
    bars = trim_15m(symbol, bars, nows, params)

    if args.lean_check:
        diff = lean_check(symbol, bars, nows, params)
        print(f"{len(nows)} readings compared with micro, route and corridor off; "
              f"different: {len(diff)}")
        for i in diff[:5]:
            print(f"  differs at {nows[i]:%Y-%m-%d %H:%M}")
        return 1 if diff else 0

    g = golden(symbol, bars, nows, source=source, params=params,
               synthetic=bool(args.synthetic),
               made_with={"sessions": args.sessions, "days": args.days})
    for r in g["readings"] + g["scans"]:
        print(_summary(r))
    text = dumps(g)
    last = nows[-1].astimezone(IST)
    out = args.out or (REPO_ROOT / "reports" / "golden" /
                       f"{symbol.replace(' ', '_')}_{last:%Y-%m-%d}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    steps = sum(len(run["steps"]) for run in g["live"])
    print(f"\nwrote {out}  ({len(g['readings'])} readings, {len(g['scans'])} scans, "
          f"{len(g['snapshots'])} snapshots, {steps} live steps, {len(text) // 1024} KiB, "
          f"sha256 {digest(text)[:16]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
