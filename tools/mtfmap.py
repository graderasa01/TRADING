#!/usr/bin/env python3
"""
mtfmap.py — weekly, daily and 15m boxes on one page. No JavaScript.

    python tools/mtfmap.py --synthetic
    python tools/mtfmap.py --symbol "NIFTY BANK" --day 2026-03-04
    python tools/mtfmap.py --symbol "NIFTY BANK" --day 2026-03-04 --at 11:45

Writes `reports/mtfmap/<symbol>_<day>_<HHMM>.html` (gitignored) and prints the reading.

## What is drawn

Nothing is re-detected for this page. The bars come from the repo's own aggregator,
folded to daily and weekly. The map comes from `src/mtfmap`, which runs the same
`build_snapshot` / `Frontier` / `Interpreter` on every frame with no threshold changed.

* **the scene** — the last sessions of 15m candles with every frame's boxes on them:
  - the weekly and daily current boxes as wide bands, from where each began;
  - the 15m boxes at their real width;
  - on the right, the ladder: every edge above and below price, tagged by frame.
    A rung where two frames meet is marked CONFLUENCE.
* **weekly** and **daily** — each frame in its own time:
  - its candles and boxes;
  - the freeze point (left of it is frozen, right of it is live);
  - a line at today's price. That frame has not closed a bar since its last candle.
* **the reading** — the same text `MtfReading.lines()` prints, as a table.

Colours carry the frame (weekly blue, daily orange, 15m aqua). They are the first three
slots of the dataviz skill's categorical palette, validated all-pairs in both modes.
Every box also carries a text tag, so colour is never the only way to tell frames apart.

**Observation only.** This page describes where price is. It has no outcome validation,
and nothing on it is a signal.
"""

from __future__ import annotations

import argparse
import html
import sys
from datetime import date, datetime, time as dtime
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from tools import _console  # noqa: E402,F401

from src.config.loader import load_config  # noqa: E402
from src.domain.models import IST, Candle  # noqa: E402
from src.mtfmap.bars import TAG, daily, fifteen_minute, weekly  # noqa: E402
from src.mtfmap.frame import Box, Frame, MtfMap  # noqa: E402
from src.mtfmap.params import MtfParams  # noqa: E402
from src.mtfmap.reader import MtfReading, Rung, read  # noqa: E402

COLOR = {"1w": "var(--w)", "1d": "var(--d)", "15m": "var(--m)"}
NAME = {"1w": "Weekly", "1d": "Daily", "15m": "15m"}
SCENE_SESSIONS = 5


# ─────────────────────────────────────────────────────────────────────────────
# data
# ─────────────────────────────────────────────────────────────────────────────
def load_real(symbol: str, day: date, sessions: int, keep_15m: int):
    """Daily bars from every session; 15m bars only for the last `keep_15m` sessions,
    which is all the 15m frame can reach (500 bars = 20 sessions, plus its live window)."""
    from src.feed.replay_feed import ReplayFeed

    feed = ReplayFeed(symbol, on_gap="skip")
    days = [d for d in feed.available_days(end=day) if d <= day][-sessions:]
    if not days:
        raise SystemExit(f"no sessions for {symbol!r} on or before {day}")
    m15: list[Candle] = []
    days_1d: list[Candle] = []
    recent = set(days[-keep_15m:])
    for s in feed.sessions(days=days):
        days_1d.extend(daily(s.candles))
        if s.candles and s.candles[0].session_date in recent:
            m15.extend(fifteen_minute(s.candles))
    return m15, days_1d, weekly(days_1d)


def load_synthetic():
    from tools.mtfmap_synthetic import synthetic_15m

    m15 = synthetic_15m()
    d = daily(m15)
    return m15, d, weekly(d)


# ─────────────────────────────────────────────────────────────────────────────
# drawing helpers
# ─────────────────────────────────────────────────────────────────────────────
def esc(s: str) -> str:
    return html.escape(s, quote=True)


def fmt(v) -> str:
    return f"{float(v):,.0f}"


class Plot:
    """Index on x, price on y. One y-scale per plot, always."""

    def __init__(self, x0: float, y0: float, w: float, h: float, n: int,
                 lo: float, hi: float) -> None:
        self.x0, self.y0, self.w, self.h, self.n = x0, y0, w, h, max(n, 1)
        pad = (hi - lo) * 0.04 or 1.0
        self.lo, self.hi = lo - pad, hi + pad

    def x(self, i: float) -> float:
        return self.x0 + (i + 0.5) * self.w / self.n

    def left(self, i: float) -> float:
        return self.x0 + i * self.w / self.n

    def y(self, v) -> float:
        return self.y0 + (self.hi - float(v)) / (self.hi - self.lo) * self.h

    def inside(self, v) -> bool:
        return self.lo <= float(v) <= self.hi

    @property
    def slot(self) -> float:
        return self.w / self.n


class Labels:
    """Where text already is. A label that would overlap one is moved down a line, and
    after three tries it is dropped: its box keeps a hover title and the table keeps it."""

    def __init__(self) -> None:
        self.taken: list[tuple[float, float, float, float]] = []

    def claim(self, x: float, y: float, text: str, *, anchor: str = "start") -> None:
        w = len(text) * 6.2 + 14
        x0 = x - w if anchor == "end" else x
        self.taken.append((x0, y - 11, x0 + w, y + 3))

    def place(self, x: float, y: float, text: str) -> float | None:
        w = len(text) * 6.2 + 14
        for k in range(3):
            yy = y + 13 * k
            box = (x, yy - 11, x + w, yy + 3)
            if not any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3]
                       for b in self.taken):
                self.taken.append(box)
                return yy
        return None


def ticks(lo: float, hi: float, want: int = 6) -> list[float]:
    raw = (hi - lo) / max(want, 1)
    mag = 10 ** len(str(int(raw))) / 10 if raw >= 1 else 1
    step = min((m * mag for m in (1, 2, 2.5, 5, 10)), key=lambda s: abs(s - raw))
    first = int(lo // step + 1) * step
    out, v = [], first
    while v < hi:
        out.append(v)
        v += step
    return out


def axes(p: Plot, candles: list[Candle], label_every: str) -> list[str]:
    out = []
    for v in ticks(p.lo, p.hi):
        yy = p.y(v)
        out.append(f'<line x1="{p.x0:.1f}" x2="{p.x0 + p.w:.1f}" y1="{yy:.1f}" '
                   f'y2="{yy:.1f}" class="grid"/>')
        out.append(f'<text x="{p.x0 - 6:.1f}" y="{yy + 4:.1f}" class="tick" '
                   f'text-anchor="end">{v:,.0f}</text>')
    out.append(f'<line x1="{p.x0:.1f}" x2="{p.x0 + p.w:.1f}" y1="{p.y0 + p.h:.1f}" '
               f'y2="{p.y0 + p.h:.1f}" class="axis"/>')
    last_key = None
    min_gap = 46.0
    last_x = -1e9
    for i, k in enumerate(candles):
        key = (k.session_date if label_every == "session" else
               (k.open_time.year, k.open_time.month))
        if key == last_key:
            continue
        last_key = key
        xx = p.left(i)
        if label_every == "session":
            out.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{p.y0:.1f}" '
                       f'y2="{p.y0 + p.h:.1f}" class="grid"/>')
        if xx - last_x < min_gap:
            continue
        last_x = xx
        text = (f"{k.open_time:%a %d %b}" if label_every == "session"
                else f"{k.open_time:%b %y}")
        out.append(f'<text x="{xx + 3:.1f}" y="{p.y0 + p.h + 15:.1f}" class="tick">'
                   f'{text}</text>')
    return out


def candle_marks(p: Plot, candles: list[Candle]) -> list[str]:
    out = []
    bw = max(min(p.slot * 0.62, 9.0), 1.0)
    for i, k in enumerate(candles):
        cx = p.x(i)
        out.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{p.y(k.h):.1f}" '
                   f'y2="{p.y(k.l):.1f}" class="wick"/>')
        top, bot = p.y(max(k.o, k.c)), p.y(min(k.o, k.c))
        cls = "up" if k.c >= k.o else "dn"
        out.append(f'<rect x="{cx - bw / 2:.1f}" y="{top:.1f}" width="{bw:.1f}" '
                   f'height="{max(bot - top, 1.0):.1f}" class="{cls}"/>')
    return out


def index_of(candles: list[Candle], t: datetime, *, end: bool) -> int:
    """The bar at time `t`: the first bar opening at/after it, or the last closing by it."""
    if end:
        idx = [i for i, k in enumerate(candles) if k.close_time <= t]
        return idx[-1] if idx else -1
    idx = [i for i, k in enumerate(candles) if k.open_time >= t]
    return idx[0] if idx else len(candles)


def box_mark(p: Plot, b: Box, i0: int, i1: int, *, labels: Labels | None = None,
             band: bool = False, late: list[str] | None = None) -> list[str]:
    """A box from its first bar to its last. `band` boxes run to the right edge.
    `labels=None` draws no label: the caption, the ladder and the hover title carry it.
    The label goes to `late`, which the caller draws after the candles, so no wick
    crosses it."""
    x0 = p.left(max(i0, 0))
    x1 = p.x0 + p.w if band else p.left(min(i1, p.n - 1) + 1)
    if x1 - x0 < 1:
        return []
    yt, yb = p.y(min(float(b.high), p.hi)), p.y(max(float(b.low), p.lo))
    if yb <= yt:
        return []
    cls = ("cur" if b.current else "old") + (" band" if band else "")
    tip = (f"{NAME[b.tf]} {b.id} ({b.kind}) {b.band} · from {b.start:%Y-%m-%d %H:%M} "
           f"{'· CURRENT' if b.current else f'to {b.end:%Y-%m-%d %H:%M}'}")
    out = [f'<g class="box {cls}" style="--c:{COLOR[b.tf]}"><title>{esc(tip)}</title>',
           f'<rect x="{x0:.1f}" y="{yt:.1f}" width="{x1 - x0:.1f}" '
           f'height="{yb - yt:.1f}" class="fill"/>']
    for v in (b.high, b.low):
        if p.inside(v):
            out.append(f'<line x1="{x0:.1f}" x2="{x1:.1f}" y1="{p.y(v):.1f}" '
                       f'y2="{p.y(v):.1f}" class="edge"/>')
    text = f"{b.label} {b.band}"
    want = p.y(b.high) - 4 if p.inside(b.high) else yt + 12
    ly = labels.place(x0 + 3, want, text) if labels is not None and (x1 - x0) > 26 else None
    out.append("</g>")
    if ly is not None:
        (late if late is not None else out).extend([
            f'<g style="--c:{COLOR[b.tf]}"><rect x="{x0 + 3:.1f}" y="{ly - 8:.1f}" '
            f'width="8" height="8" rx="2" class="key"/>',
            f'<text x="{x0 + 14:.1f}" y="{ly:.1f}" class="blabel">{esc(text)}</text></g>'])
    return out


def now_line(p: Plot, price: Decimal, text: str, labels: Labels, *,
             at_left: bool = False) -> list[str]:
    if not p.inside(price):
        return []
    yy = p.y(price)
    x, anchor = (p.x0 + 4, "start") if at_left else (p.x0 + p.w - 4, "end")
    labels.claim(x, yy - 5, text, anchor=anchor)
    return [f'<line x1="{p.x0:.1f}" x2="{p.x0 + p.w:.1f}" y1="{yy:.1f}" y2="{yy:.1f}" '
            f'class="now"/>',
            f'<text x="{x:.1f}" y="{yy - 5:.1f}" text-anchor="{anchor}" '
            f'class="nowlabel">{esc(text)}</text>']


def freeze_mark(p: Plot, i: int, text: str) -> list[str]:
    xx = p.left(i)
    return [f'<rect x="{xx:.1f}" y="{p.y0:.1f}" width="{p.x0 + p.w - xx:.1f}" '
            f'height="{p.h:.1f}" class="livewash"/>',
            f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{p.y0:.1f}" y2="{p.y0 + p.h:.1f}" '
            f'class="freeze"/>',
            f'<text x="{xx - 4:.1f}" y="{p.y0 + 12:.1f}" text-anchor="end" '
            f'class="tick">frozen</text>',
            f'<text x="{xx + 4:.1f}" y="{p.y0 + 12:.1f}" class="tick">{esc(text)}</text>']


# ─────────────────────────────────────────────────────────────────────────────
# the scene: 15m candles with every frame's boxes, and the ladder
# ─────────────────────────────────────────────────────────────────────────────
SW, SH = 1240, 560
S_L, S_R, S_T, S_B = 70, 330, 16, 30


def scene_svg(mtf: MtfMap, r: MtfReading) -> str:
    f15 = mtf.frame("15m", r.now)
    vis = list(f15.visible)
    sessions = sorted({k.session_date for k in vis})[-SCENE_SESSIONS:]
    shown = [k for k in vis if k.session_date >= sessions[0]]
    lo = float(min(k.l for k in shown))
    hi = float(max(k.h for k in shown))
    span = hi - lo
    cur = {v.tf: v.box for v in r.frames if v.box is not None}
    for tf in ("1d", "15m"):
        if tf in cur:
            lo, hi = min(lo, float(cur[tf].low)), max(hi, float(cur[tf].high))
    for rung in r.ceilings[:2] + r.floors[:2]:
        lo, hi = min(lo, float(rung.price)), max(hi, float(rung.price))
    if "1w" in cur:                       # the weekly edges, if they are not far away
        for v in (cur["1w"].low, cur["1w"].high):
            if abs(float(v) - float(r.price)) <= 1.25 * span:
                lo, hi = min(lo, float(v)), max(hi, float(v))
    p = Plot(S_L, S_T, SW - S_L - S_R, SH - S_T - S_B, len(shown), lo, hi)

    out = [f'<svg viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}" role="img" '
           f'aria-label="15m candles with weekly, daily and 15m boxes">']
    out += axes(p, shown, "session")
    labels = Labels()
    late: list[str] = []
    late += now_line(p, r.price, f"now {float(r.price):,.1f}", labels)
    # big frames first, as bands from where they began. The caption names them.
    for tf in ("1w", "1d"):
        b = cur.get(tf)
        if b is not None:
            out += box_mark(p, b, index_of(shown, b.start, end=False), len(shown) - 1,
                            band=True)
    # 15m boxes at their real width; the current one labelled first
    for b in sorted(f15.boxes(), key=lambda b: not b.current):
        i0 = index_of(shown, b.start, end=False)
        i1 = index_of(shown, b.end, end=True)
        if i1 < 0 or i0 >= len(shown):
            continue
        out += box_mark(p, b, i0, i1,
                        labels=labels if b.current or (i1 - i0) >= 6 else None, late=late)
    if f15.freeze_time is not None:
        fi = index_of(shown, f15.freeze_time, end=False)
        if 0 < fi < len(shown):
            out += freeze_mark(p, fi, "15m live")
    out += candle_marks(p, shown)
    out += late
    out += ladder_marks(p, r)
    out.append("</svg>")
    return "\n".join(out)


def ladder_marks(p: Plot, r: MtfReading) -> list[str]:
    """The right-hand strip: each rung at its own price, on the plot's own y-scale.
    Labels that would collide are moved apart and tied back with a leader line."""
    x0 = p.x0 + p.w
    out = [f'<line x1="{x0:.1f}" x2="{x0:.1f}" y1="{p.y0:.1f}" y2="{p.y0 + p.h:.1f}" '
           f'class="axis"/>']
    shown = [(g, True) for g in r.ceilings if p.inside(g.price)] + \
            [(g, False) for g in r.floors if p.inside(g.price)]
    shown.sort(key=lambda t: -float(t[0].price))
    placed: list[float] = []
    for rung, up in shown:
        yy = p.y(rung.price)
        ly = max(yy, placed[-1] + 13) if placed else yy
        placed.append(ly + (12 if rung.confluence else 0))   # a confluence takes two lines
        for k, tf in enumerate(rung.frames):
            out.append(f'<rect x="{x0 + 3 + 9 * k:.1f}" y="{yy - 3:.1f}" width="7" '
                       f'height="6" rx="1.5" style="fill:{COLOR[tf]}"/>')
        lx = x0 + 34
        if abs(ly - yy) > 0.5:
            out.append(f'<line x1="{x0 + 30:.1f}" x2="{lx - 2:.1f}" y1="{yy:.1f}" '
                       f'y2="{ly - 3:.1f}" class="leader"/>')
        names = rung.names()
        sign = "+" if up else "−"
        star = "  ◆ CONFLUENCE" if rung.confluence else ""
        tip = (f"{'ceiling' if up else 'floor'} {fmt(rung.price)}: {names} · "
               f"{sign}{fmt(rung.distance)} ({rung.distance_atr:.1f} ATR){star}")
        out.append(f'<text x="{lx:.1f}" y="{ly + 1:.1f}" class="rung'
                   f'{" conf" if rung.confluence else ""}"><title>{esc(tip)}</title>'
                   f'{fmt(rung.price)} <tspan class="dist">{sign}{fmt(rung.distance)}'
                   f'</tspan> {esc(_short_names(rung))}</text>')
        if rung.confluence:
            out.append(f'<text x="{lx:.1f}" y="{ly + 13:.1f}" class="rung conf">'
                       f'◆ CONFLUENCE {esc(_tags(rung))}</text>')
    above = [g for g in r.ceilings if not p.inside(g.price)]
    below = [g for g in r.floors if not p.inside(g.price)]
    if above:
        out.append(f'<text x="{x0 + 6:.1f}" y="{p.y0 + 4:.1f}" class="tick">↑ further: '
                   f'{esc(" · ".join(fmt(g.price) + " " + _tags(g) for g in above[:3]))}</text>')
    if below:
        out.append(f'<text x="{x0 + 6:.1f}" y="{p.y0 + p.h + 2:.1f}" class="tick">'
                   f'↓ further: {esc(" · ".join(fmt(g.price) + " " + _tags(g) for g in below[:3]))}'
                   f'</text>')
    return out


def _tags(rung: Rung) -> str:
    return "·".join(TAG[t] for t in rung.frames)


def _short_names(rung: Rung) -> str:
    """One name per frame for a confluence rung; else the nearest edge and a count.
    The table below the scene lists every edge."""
    names = list(dict.fromkeys(e.label for e in rung.edges))
    if rung.confluence:
        return " · ".join(next(e.label for e in rung.edges if e.tf == tf)
                          for tf in rung.frames)
    return names[0] if len(names) == 1 else f"{names[0]} & {len(names) - 1} more"


# ─────────────────────────────────────────────────────────────────────────────
# one frame in its own time
# ─────────────────────────────────────────────────────────────────────────────
FW, FH = 616, 330
F_L, F_R, F_T, F_B = 62, 14, 20, 28


def frame_svg(frame: Frame, r: MtfReading, context: Box | None) -> str:
    if not frame.ready:
        return (f'<div class="nomap">{esc(NAME[frame.tf])}: no map — {esc(frame.status)}. '
                f'{esc(frame.note)}</div>')
    candles = list(frame.candles)
    lo = float(min(k.l for k in candles))
    hi = float(max(k.h for k in candles))
    lo, hi = min(lo, float(r.price)), max(hi, float(r.price))
    p = Plot(F_L, F_T, FW - F_L - F_R, FH - F_T - F_B, len(candles), lo, hi)
    out = [f'<svg viewBox="0 0 {FW} {FH}" width="{FW}" height="{FH}" role="img" '
           f'aria-label="{esc(NAME[frame.tf])} candles and boxes">']
    out += axes(p, candles, "month")
    labels = Labels()
    late = now_line(p, r.price, f"today {float(r.price):,.0f}", labels, at_left=True)
    if context is not None:
        out += box_mark(p, context, index_of(candles, context.start, end=False),
                        len(candles) - 1, band=True, labels=labels, late=late)
    boxes = frame.boxes()
    marks: list[list[str]] = []
    for b in sorted(boxes, key=lambda b: (not b.current, b.start)):   # label current first
        marks.append(box_mark(p, b, index_of(candles, b.start, end=False),
                              index_of(candles, b.end, end=True), labels=labels,
                              late=late))
    for m in reversed(marks):                                         # ...but draw it last
        out += m
    out += freeze_mark(p, len(frame.canvas), "live")
    out += candle_marks(p, candles)
    out += late
    out.append("</svg>")
    return "\n".join(out)


# ─────────────────────────────────────────────────────────────────────────────
# the page
# ─────────────────────────────────────────────────────────────────────────────
def swatch(tf: str) -> str:
    return f'<span class="sw" style="background:{COLOR[tf]}"></span>'


def reading_html(r: MtfReading) -> str:
    rows = []
    for v in r.frames:
        rows.append(f"<tr><td>{swatch(v.tf)}<b>{esc(NAME[v.tf])}</b></td>"
                    f"<td>{esc(_where_text(v))}</td></tr>")
    ladder = []
    for g in reversed(r.ceilings):
        ladder.append(_rung_row(g, "+"))
    ladder.append(f'<tr class="pricerow"><td colspan="5">price now '
                  f'<b>{float(r.price):,.1f}</b> · 15m side <b>{esc(r.side)}</b></td></tr>')
    for g in r.floors:
        ladder.append(_rung_row(g, "−"))
    lines = "\n".join(esc(s) for s in r.lines())
    return f"""
<h3 style="margin-top:4px">How it reads this moment: top-down for WHERE, bottom-up for WHAT</h3>
<ol class="think">{_thinking(r)}</ol>
<h3>Each frame against today's price</h3>
<table class="where"><tbody>{''.join(rows)}</tbody></table>
<h3>Ladder — every box edge in view, by side (the table view of the strip above)</h3>
<table class="ladder"><thead><tr><th>price</th><th>from price</th><th>ATR</th>
<th>frames</th><th>edges</th></tr></thead><tbody>{''.join(ladder)}</tbody></table>
<details><summary>Full reading, as <code>MtfReading.lines()</code> prints it</summary>
<pre>{lines}</pre></details>"""


def _thinking(r: MtfReading) -> str:
    """The reading as five questions, in the order a trader asks them. The big frames
    say where price is; only the 15m says what it last did. Nothing here is a signal."""
    w, d, m = r.view("1w"), r.view("1d"), r.view("15m")
    items = [f"<li><b>WHERE, at the largest scale</b> — {swatch('1w')}{esc(_where_text(w))}."
             f"</li>",
             f"<li><b>WHERE, one scale down</b> — {swatch('1d')}{esc(_where_text(d))}; "
             f"{esc(_flow_text(d, r.price))}.</li>",
             f"<li><b>Box inside box</b> — {esc('; '.join(r.nesting))}.</li>",
             f"<li><b>WHAT, on 15m</b> — {swatch('15m')}side <b>{esc(r.side)}</b>: "
             f"{esc(_flow_text(m, r.price))}.</li>",
             f"<li><b>Whose floor, whose ceiling</b> — {esc(_rest_text(r))}.</li>"]
    return "".join(items)


def _flow_text(v, price: Decimal) -> str:
    if v.where == "NO_MAP":
        return "no map"
    state = f"now {v.map_status}, {v.market_state}"
    b = v.last_break
    if b is None:
        return f"no accepted break since it froze; {state}"
    edge = f" {fmt(b.edge)}" if b.edge is not None else ""
    held = ""
    if v.holding is not None and b.edge is not None:
        gap = float(price - b.edge)
        held = (f", and price is still beyond it ({gap:+,.0f})" if v.holding
                else f", and price is back through it ({gap:+,.0f})")
    when = f"{b.at:%d %b %H:%M}" if v.tf == "15m" else f"{b.at:%d %b}"
    return (f"its last accepted break was {b.direction.upper()} through "
            f"{TAG[v.tf]} {b.box_id}{edge} on {when}{held}; {state}")


def _rest_text(r: MtfReading) -> str:
    f, c = r.floor, r.ceiling
    rest = (f"resting on {fmt(f.price)}, {f.names()} ({-float(f.distance):+,.0f})"
            if f else "nothing below in view")
    if c is None:
        return f"{rest}; nothing above in view"
    meet = (f", where {' and '.join(NAME[t] for t in c.frames)} meet: CONFLUENCE"
            if c.confluence else "")
    return f"{rest}; next above {fmt(c.price)}, {c.names()} ({float(c.distance):+,.0f}){meet}"


def _where_text(v) -> str:
    if v.where == "NO_MAP":
        return f"no map — {v.note}"
    if v.box is None:
        return f"no current box at its last close · {v.map_status} · {v.market_state}"
    base = f"{v.box.label} {v.box.band} ({v.box.kind})"
    if v.where == "INSIDE":
        return f"{base}: price inside, at {float(v.position):.2f} of its height"
    return f"{base}: price {v.where} it by {float(v.gap):+,.0f} — this frame has not closed since"


def _rung_row(g: Rung, sign: str) -> str:
    frames = "".join(swatch(t) for t in g.frames) + " " + _tags(g)
    names = g.names()
    conf = ' class="conf"' if g.confluence else ""
    return (f"<tr{conf}><td class='num'>{fmt(g.price)}</td>"
            f"<td class='num'>{sign}{fmt(g.distance)}</td>"
            f"<td class='num'>{g.distance_atr:.1f}</td><td>{frames}</td>"
            f"<td>{esc(names)}{' — CONFLUENCE' if g.confluence else ''}</td></tr>")


def page(mtf: MtfMap, r: MtfReading, *, synthetic: bool) -> str:
    fw, fd = mtf.frame("1w", r.now), mtf.frame("1d", r.now)
    cur_w = r.view("1w").box
    banner = ('<div class="warn"><b>SYNTHETIC DATA — not real Bank Nifty.</b> A designed '
              'path with structure at three scales, so the page has something to draw. '
              'Nothing here measures a market.</div>') if synthetic else ""
    canvas = "".join(f"<li>{swatch(v.tf)}<b>{esc(NAME[v.tf])}</b>: "
                     f"{esc(_canvas_text(v))}</li>" for v in r.frames)
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>MTF map — {esc(r.symbol)} {r.now:%Y-%m-%d %H:%M}</title>
<style>
  :root {{ color-scheme: light; --surface:#ffffff; --plane:#f9f9f9; --ink:#191919;
          --ink2:#666666; --grid:#e7e7e7; --axis:#c2c2c2;
          --w:#257de0; --d:#f47230; --m:#00b894; --warn:#fbb315; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ color-scheme: dark; --surface:#191919; --plane:#0b0b0b; --ink:#efefef;
            --ink2:#9c9c9c; --grid:#303030; --axis:#474747;
            --w:#338ced; --d:#e76624; --m:#00a888; }}
  }}
  body {{ margin:0; background:var(--plane); color:var(--ink);
         font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif; }}
  main {{ max-width:1272px; margin:0 auto; padding:18px 16px 40px; }}
  h1 {{ font-size:19px; margin:0 0 2px; }} h2 {{ font-size:15px; margin:22px 0 6px; }}
  h3 {{ font-size:13px; margin:18px 0 6px; color:var(--ink2); font-weight:600; }}
  .sub {{ color:var(--ink2); margin:0 0 12px; }}
  .card {{ background:var(--surface); border-radius:10px; padding:10px 12px;
          box-shadow:0 0 0 1px rgba(11,11,11,.08); }}
  @media (prefers-color-scheme: dark) {{ .card {{ box-shadow:0 0 0 1px rgba(255,255,255,.10); }} }}
  .row {{ display:flex; gap:16px; flex-wrap:wrap; }} .row .card {{ flex:1 1 600px; }}
  .warn {{ border:2px solid var(--warn); border-radius:8px; padding:9px 12px; margin:0 0 12px; }}
  .legend {{ display:flex; gap:18px; flex-wrap:wrap; color:var(--ink2); font-size:13px;
            margin:4px 0 8px; }}
  .sw {{ display:inline-block; width:10px; height:10px; border-radius:2px;
        margin:0 5px 0 1px; vertical-align:-1px; }}
  svg {{ display:block; width:100%; height:auto; }}
  svg text {{ font:11px system-ui,-apple-system,"Segoe UI",sans-serif; fill:var(--ink2); }}
  svg .tick {{ font-variant-numeric:tabular-nums; }}
  .grid {{ stroke:var(--grid); stroke-width:1; }} .axis {{ stroke:var(--axis); stroke-width:1; }}
  .wick {{ stroke:var(--ink2); stroke-width:1; }}
  .up {{ fill:var(--surface); stroke:var(--ink2); stroke-width:1; }}
  .dn {{ fill:var(--ink2); }}
  .box .fill {{ fill:var(--c); opacity:.10; }} .box.cur .fill {{ opacity:.17; }}
  .box.band .fill {{ opacity:.07; }}
  .blabel, .nowlabel {{ paint-order:stroke; stroke:var(--surface); stroke-width:3px;
                        stroke-linejoin:round; }}
  .box .edge {{ stroke:var(--c); stroke-width:1.2; }} .box.cur .edge {{ stroke-width:2; }}
  .key {{ fill:var(--c); }}
  .blabel {{ fill:var(--ink) !important; font-weight:600; }}
  .now {{ stroke:var(--ink); stroke-width:1.2; }}
  .nowlabel {{ fill:var(--ink) !important; font-weight:700; }}
  .freeze {{ stroke:var(--ink2); stroke-width:1; }}
  .livewash {{ fill:var(--ink2); opacity:.05; }}
  .leader {{ stroke:var(--axis); stroke-width:1; }}
  .rung {{ fill:var(--ink) !important; font-variant-numeric:tabular-nums; }}
  .rung.conf {{ font-weight:700; }} .rung .dist {{ fill:var(--ink2); }}
  table {{ border-collapse:collapse; width:100%; }}
  td, th {{ padding:5px 8px; border-bottom:1px solid var(--grid); text-align:left;
           vertical-align:top; }}
  th {{ color:var(--ink2); font-weight:600; font-size:12px; }}
  td.num {{ font-variant-numeric:tabular-nums; text-align:right; white-space:nowrap; }}
  tr.conf td {{ font-weight:650; }}
  tr.pricerow td {{ background:var(--plane); font-size:13px; }}
  .where td:first-child {{ white-space:nowrap; width:120px; }}
  .nomap {{ color:var(--ink2); padding:30px 10px; }}
  pre {{ font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
        overflow-x:auto; background:var(--plane); padding:10px; border-radius:8px; }}
  ul.canvas {{ margin:4px 0; padding-left:18px; color:var(--ink2); }}
  .think li {{ margin:3px 0; }}
</style></head>
<body><main>
{banner}
<h1>{esc(r.symbol)} — weekly, daily and 15m boxes together</h1>
<p class="sub">{r.now:%A %d %b %Y, %H:%M} IST · price {float(r.price):,.1f} ·
15m ATR {float(r.atr15):,.0f} · rungs closer than {float(r.tol):,.0f} merge ·
<b>observation only: no signal, no outcome validation</b></p>

<div class="card">
<div class="legend"><span>{swatch('1w')}Weekly box</span><span>{swatch('1d')}Daily box</span>
<span>{swatch('15m')}15m box</span><span>darker fill + thick edge = the frame's CURRENT box</span>
<span>candles: 15m, hollow = up</span><span>grey wash = the 15m frame's live window</span></div>
<p class="sub" style="margin:0 0 4px">{_current_caption(r)}</p>
{scene_svg(mtf, r)}
</div>

<div class="row" style="margin-top:16px">
<div class="card"><h3>{swatch('1w')}Weekly, in its own time — {esc(_frame_title(r.view('1w')))}</h3>
{frame_svg(fw, r, None)}</div>
<div class="card"><h3>{swatch('1d')}Daily, in its own time — {esc(_frame_title(r.view('1d')))}</h3>
{frame_svg(fd, r, cur_w)}</div>
</div>

<h2>The reading</h2>
<div class="card">{reading_html(r)}</div>

<h2>How far back each frame looks</h2>
<div class="card"><ul class="canvas">{canvas}</ul></div>
</main></body></html>
"""


def _current_caption(r: MtfReading) -> str:
    parts = []
    for v in r.frames:
        if v.box is not None:
            parts.append(f"{swatch(v.tf)}<b>{esc(v.box.label)}</b> {esc(v.box.band)}")
        else:
            parts.append(f"{swatch(v.tf)}{esc(NAME[v.tf])}: no current box")
    return "Current boxes — " + " &nbsp;·&nbsp; ".join(parts)


def _frame_title(v) -> str:
    if v.as_of is None:
        return "no bars"
    if v.tf == "1w":
        return f"last bar: week to {v.as_of:%d %b %Y}"
    return f"last bar: {v.as_of:%d %b %Y}"


def _canvas_text(v) -> str:
    lb = v.lookback
    if lb is None:
        return f"no map — {v.note}"
    rule = {"root": "no parent: as far back as the limit and the data allow",
            "flow": f"back to {lb.anchor}, where the parent's current flow began",
            "raised_to_min": f"{lb.anchor} began only {lb.wanted} bars back, so the minimum applies",
            "capped_at_max": f"{lb.anchor} began {lb.wanted} bars back, so the maximum applies",
            "no_parent_map": "the parent had no map yet, so the maximum applies"}[lb.rule]
    return (f"{v.canvas_bars} bars frozen (limits {lb.limit_min}–{lb.limit_max}): {rule}. "
            f"Frozen at {v.freeze_time:%d %b %Y %H:%M}; {v.live_bars} bars of its own since.")


# ─────────────────────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--symbol", default="NIFTY BANK")
    ap.add_argument("--day", help="YYYY-MM-DD: the session to read (default: the last one)")
    ap.add_argument("--at", help="HH:MM: a 15m close inside that session (default: its last)")
    ap.add_argument("--sessions", type=int, default=900,
                    help="sessions to load; the weekly frame wants ~3 years (default 900)")
    ap.add_argument("--synthetic", action="store_true",
                    help="use the SYNTHETIC market in tools/mtfmap_synthetic.py")
    ap.add_argument("--out", help="output path (default: reports/mtfmap/...)")
    args = ap.parse_args(argv)

    params = MtfParams.from_config(load_config(strict=False))
    if args.synthetic:
        m15, d, w = load_synthetic()
        symbol = "SYNTHETIC"
    else:
        day = date.fromisoformat(args.day) if args.day else datetime.now(IST).date()
        keep = params.m15.lookback_max_bars // 25 + 4
        m15, d, w = load_real(args.symbol, day, args.sessions, keep)
        symbol = args.symbol
    mtf = MtfMap({"15m": m15, "1d": d, "1w": w}, symbol, params)
    now = None
    if args.at:
        hh, mm = (int(x) for x in args.at.split(":"))
        day_of = m15[-1].session_date
        now = datetime.combine(day_of, dtime(hh, mm), tzinfo=IST)
    r = read(mtf, now)
    for line in r.lines():
        print(line)

    out = Path(args.out) if args.out else (
        REPO_ROOT / "reports" / "mtfmap" /
        f"{symbol.replace(' ', '_')}_{r.now:%Y-%m-%d_%H%M}.html")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(mtf, r, synthetic=args.synthetic), encoding="utf-8")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
