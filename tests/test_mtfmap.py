"""
The multi-timeframe box map — `src/mtfmap`, `MTF-MAP.md`, D-032.

The tests pin five things:

```
1. bars      each frame is an exact fold of the one below it
2. time      each frame exists only at its own closes, and nothing reads ahead
3. limits    the canvas reaches back to the parent's flow, inside its min and max
4. words     the reading describes geography; it never names a trade
5. scan      daily bars and a quote, no 15m frame: the full reading's W and D, and
             nothing read ahead either
```

Most fixtures are the SYNTHETIC market in `tools/mtfmap_synthetic.py`. It is not Bank
Nifty and nothing here measures anything about a market; it only has structure at three
scales, which is what these tests need.
"""

from __future__ import annotations

import re
from dataclasses import replace
from datetime import date, datetime, timedelta
from decimal import Decimal

import pytest

from src.boxes.hierarchy import build_map
from src.domain.models import IST, Candle
from src.livemap.interpreter import FORBIDDEN
from src.mtfmap.bars import daily, fifteen_minute, fold, period_of, visible, weekly
from src.mtfmap.frame import INSUFFICIENT, READY, Box, Frame, MtfMap, freeze_index
from src.mtfmap.params import FrameSpec, MtfConfigError, MtfParams
from src.mtfmap.reader import (SCAN_FRAMES, SIDES, Edge, FrameView, _nearest_groups, _nesting,
                               _rungs, read, read_scan)
from tools.mtfmap_synthetic import SYMBOL, synthetic_15m

D = Decimal


@pytest.fixture(scope="module")
def m15() -> list[Candle]:
    return synthetic_15m()


@pytest.fixture(scope="module")
def mtf(m15) -> MtfMap:
    d = daily(m15)
    return MtfMap({"15m": m15, "1d": d, "1w": weekly(d)}, SYMBOL)


def bar(tf: str, start: datetime, minutes: int | None, o, h, l, c, *, end=None,
        synthetic: bool = False) -> Candle:
    close = end if end is not None else start + timedelta(minutes=minutes)
    return Candle("TEST", tf, start, close, D(str(o)), D(str(h)), D(str(l)), D(str(c)),
                  synthetic=synthetic)


def at(day: date, hh: int, mm: int) -> datetime:
    return datetime.combine(day, datetime.min.time(), tzinfo=IST).replace(hour=hh, minute=mm)


# ─────────────────────────────────────────────────────────────────────────────
# 1. bars
# ─────────────────────────────────────────────────────────────────────────────
def test_a_daily_bar_is_the_exact_fold_of_its_session(m15):
    days = daily(m15)
    for d in (days[0], days[len(days) // 2], days[-1]):
        session = [k for k in m15 if k.session_date == d.session_date]
        assert (d.o, d.h, d.l, d.c) == (session[0].o, max(k.h for k in session),
                                        min(k.l for k in session), session[-1].c)
        assert (d.open_time, d.close_time) == (session[0].open_time, session[-1].close_time)
        assert d.tf == "1d"


def test_a_weekly_bar_is_the_exact_fold_of_its_iso_week(m15):
    days = daily(m15)
    for w in weekly(days)[-3:]:
        week = [d for d in days if d.open_time.isocalendar()[:2] == w.open_time.isocalendar()[:2]]
        assert (w.o, w.h, w.l, w.c) == (week[0].o, max(d.h for d in week),
                                        min(d.l for d in week), week[-1].c)
        assert w.tf == "1w" and len(week) <= 5


def test_a_synthetic_bar_is_left_out_of_a_fold():
    t = at(date(2026, 3, 2), 9, 15)
    real = bar("15m", t, 15, 100, 110, 95, 105)
    filled = bar("15m", t + timedelta(minutes=15), 15, 105, 999, 1, 105, synthetic=True)
    folded = fold([real, filled], "1d")
    assert (folded.h, folded.l) == (D("110"), D("95"))
    assert fold([filled], "1d") is None


def test_daily_from_minutes_equals_daily_from_fifteen_minutes():
    """Two routes to one daily bar must agree, or the frames disagree about a price."""
    minutes = []
    for day in (date(2026, 3, 2), date(2026, 3, 3)):
        start, prev = at(day, 9, 15), 50000.0
        for i in range(375):
            c = 50000 + 40 * ((i * 7) % 13 - 6) + i * 0.5
            minutes.append(bar("1m", start + timedelta(minutes=i), 1, prev,
                               max(prev, c) + 3, min(prev, c) - 3, c))
            prev = c
    fifteen = fifteen_minute(minutes)
    assert len(fifteen) == 50
    assert all(k.open_time.date() == (k.close_time - timedelta(minutes=1)).date()
               for k in fifteen), "a 15m bar straddled a night"
    first = minutes[:15]
    assert (fifteen[0].o, fifteen[0].h, fifteen[0].l, fifteen[0].c) == (
        first[0].o, max(k.h for k in first), min(k.l for k in first), first[-1].c)
    assert daily(minutes) == daily(fifteen)


# ─────────────────────────────────────────────────────────────────────────────
# 2. time — each frame at its own closes, nothing ahead
# ─────────────────────────────────────────────────────────────────────────────
def test_todays_daily_bar_exists_only_once_the_session_is_over(m15):
    days = daily(m15)
    today = days[-1]
    session = [k for k in m15 if k.session_date == today.session_date]
    assert today not in visible(days, session[-2].close_time)       # 15:15
    assert today in visible(days, session[-1].close_time)           # 15:30


def test_a_partial_session_is_not_a_daily_bar_even_when_it_is_all_the_data(m15):
    """The look-ahead this rule exists for: cut the data at 12:45 and fold it, and the
    half-day bar 'closes' at 12:45. The scheduled close says it is not over."""
    cut = m15[:-11]
    now = cut[-1].close_time
    assert (now.hour, now.minute) == (12, 45)
    half_day = daily(cut)[-1]
    assert half_day.session_date == now.date()
    assert half_day not in visible(daily(cut), now)


def test_a_week_appears_only_when_the_next_week_begins(m15):
    weeks = weekly(daily(m15))
    done = weeks[-2]                       # the last complete week; weeks[-1] is running
    assert done not in visible(weeks, done.close_time)
    first_next = next(k for k in m15 if k.open_time > done.close_time)
    assert first_next.open_time.isocalendar()[:2] > done.open_time.isocalendar()[:2]
    assert done in visible(weeks, first_next.close_time)
    assert weeks[-1] not in visible(weeks, m15[-1].close_time)


def test_visible_refuses_two_timeframes_at_once(m15):
    with pytest.raises(ValueError, match="one timeframe"):
        visible([m15[0], daily(m15)[0]], m15[-1].close_time)


def test_no_look_ahead_by_truncation(m15, mtf):
    """The reading at `t` from the full data equals the reading from data that ends at
    `t`. Times are picked where look-ahead would show: mid-session, the session's last
    bar, a Monday's first bar and a Friday's last bar."""
    mondays = [i for i, k in enumerate(m15)
               if k.open_time.weekday() == 0 and (k.open_time.hour, k.open_time.minute) == (9, 15)]
    fridays = [i for i, k in enumerate(m15)
               if k.open_time.weekday() == 4 and (k.close_time.hour, k.close_time.minute) == (15, 30)]
    picks = {len(m15) - 1, len(m15) - 12, mondays[-1], fridays[-1], len(m15) - 137}
    for i in sorted(picks):
        t = m15[i].close_time
        cut = m15[:i + 1]
        d = daily(cut)
        alone = MtfMap({"15m": cut, "1d": d, "1w": weekly(d)}, SYMBOL)
        assert read(mtf, t).lines() == read(alone).lines(), f"look-ahead at {t}"


def test_a_frame_moves_only_on_its_own_closes(m15, mtf):
    """During a session the daily and weekly frames do not change at all. The 15m frame's
    frozen canvas does not change either: it moves only by its live bars."""
    session = [k for k in m15 if k.session_date == m15[-1].session_date]
    early, late = session[2].close_time, session[-2].close_time          # 10:00, 15:15
    for tf in ("1w", "1d"):
        a, b = mtf.frame(tf, early), mtf.frame(tf, late)
        assert a.visible == b.visible and a.canvas == b.canvas and a.live == b.live, tf
    a, b = mtf.frame("15m", early), mtf.frame("15m", late)
    assert a.canvas == b.canvas
    assert len(b.live) - len(a.live) == len(session) - 4


def test_the_child_canvas_does_not_jump_when_the_parent_closes(m15, mtf):
    """The daily bar closes on the session's last 15m bar. The 15m canvas was decided
    from the daily as it stood at the 15m freeze point, so 15:30 leaves it alone."""
    session = [k for k in m15 if k.session_date == m15[-1].session_date]
    before, at_close = mtf.frame("15m", session[-2].close_time), mtf.frame("15m", session[-1].close_time)
    assert mtf.frame("1d", session[-2].close_time).visible != \
        mtf.frame("1d", session[-1].close_time).visible, "the fixture has no daily close here"
    assert before.canvas == at_close.canvas
    assert before.lookback == at_close.lookback


def test_the_freeze_point_is_the_start_of_the_previous_period(m15, mtf):
    now = m15[-1].close_time
    f15, fd, fw = mtf.frame("15m", now), mtf.frame("1d", now), mtf.frame("1w", now)
    sessions = sorted({k.session_date for k in m15})
    assert f15.freeze_time == at(sessions[-2], 9, 15)
    weeks = sorted({d.open_time.isocalendar()[:2] for d in fd.visible})
    assert fd.live[0].open_time.isocalendar()[:2] == weeks[-2]
    assert fd.canvas[-1].open_time.isocalendar()[:2] < weeks[-2]
    months = sorted({period_of(w) for w in fw.visible})
    assert period_of(fw.live[0]) == months[-2]


def test_freeze_index_needs_a_previous_period():
    t = at(date(2026, 3, 2), 9, 15)
    one_session = [bar("15m", t + timedelta(minutes=15 * i), 15, 1, 2, 0, 1) for i in range(25)]
    assert freeze_index(one_session) is None
    assert freeze_index([]) is None


# ─────────────────────────────────────────────────────────────────────────────
# 3. limits — the canvas
# ─────────────────────────────────────────────────────────────────────────────
def test_lookback_stays_inside_its_limits_whatever_the_rule(mtf):
    now = mtf.latest_time()
    for tf in ("1w", "1d", "15m"):
        f = mtf.frame(tf, now)
        assert f.ready, f"{tf}: {f.note}"
        lb, spec = f.lookback, mtf.params.spec(tf)
        assert len(f.canvas) == lb.bars
        assert spec.lookback_min_bars <= lb.bars <= spec.lookback_max_bars
        assert lb.bars <= lb.available


def test_the_child_reaches_back_to_where_the_parent_flow_began(mtf):
    now = mtf.latest_time()
    f = mtf.frame("1d", now)
    lb = f.lookback
    assert lb.rule in ("flow", "raised_to_min", "capped_at_max")
    parent = mtf.frame("1w", f.freeze_time).flow_anchor()
    assert parent is not None and lb.anchor == parent.label
    assert lb.wanted == sum(1 for b in f.visible[:lb.available] if b.open_time >= parent.start)
    if lb.rule == "flow":
        assert f.canvas[0].open_time >= parent.start


def test_the_max_and_the_min_are_applied(m15):
    d = daily(m15)
    bars = {"15m": m15, "1d": d, "1w": weekly(d)}
    tight = MtfParams(daily=FrameSpec("1d", 20, 25), m15=FrameSpec("15m", 30, 40),
                      weekly=FrameSpec("1w", 20, 30))
    now = m15[-1].close_time
    for tf in ("1d", "15m"):
        lb = MtfMap(bars, SYMBOL, tight).frame(tf, now).lookback
        assert lb.bars <= tight.spec(tf).lookback_max_bars
        if lb.wanted is not None and lb.wanted > tight.spec(tf).lookback_max_bars:
            assert lb.rule == "capped_at_max"
    roomy = MtfParams(m15=FrameSpec("15m", 480, 500))
    lb = MtfMap(bars, SYMBOL, roomy).frame("15m", now).lookback
    if lb.wanted is not None and lb.wanted < 480:
        assert lb.rule == "raised_to_min" and lb.bars == 480


def test_too_little_history_is_said_not_guessed(m15):
    d = daily(m15[-40 * 25:])
    f = MtfMap({"15m": m15[-40 * 25:], "1d": d, "1w": weekly(d)}, SYMBOL).frame(
        "1w", m15[-1].close_time)
    assert f.status == INSUFFICIENT and not f.ready
    assert "need 52" in f.note
    assert f.boxes() == [] and f.state is None


def test_every_box_id_is_unique_within_a_frame(mtf):
    """Regression: `find_parent_ranges` numbered from R01 again on a daily canvas whose
    chain already had an R01, so one map held two different `R01`s."""
    now = mtf.latest_time()
    for tf in ("1w", "1d", "15m"):
        ids = [b.id for b in mtf.frame(tf, now).boxes()]
        assert len(ids) == len(set(ids)), f"{tf}: duplicate ids {ids}"


def test_parent_ranges_continue_the_chain_range_numbering(mtf):
    canvas = mtf.frame("1d", mtf.latest_time()).canvas
    m = build_map(canvas)
    ranges = [n for n in m.nodes if n.kind == "range"]
    chain_ids = {ln.id for ln in m.chain if ln.kind == "range"}
    parents = [n for n in ranges if n.id not in chain_ids]
    assert chain_ids and parents, "the fixture no longer has both kinds: it tests nothing"
    ids = [n.id for n in m.nodes]
    assert len(ids) == len(set(ids)), ids
    assert min(int(n.id[1:]) for n in parents) > max(int(i[1:]) for i in chain_ids)


# ─────────────────────────────────────────────────────────────────────────────
# 4. the reading
# ─────────────────────────────────────────────────────────────────────────────
def test_the_ladder_never_mixes_its_sides(mtf):
    r = read(mtf)
    assert r.ceilings and r.floors
    assert all(e.price > r.price for rung in r.ceilings for e in rung.edges)
    assert all(e.price <= r.price for rung in r.floors for e in rung.edges)
    for side in (r.ceilings, r.floors):
        dist = [rung.distance for rung in side]
        assert dist == sorted(dist)


def test_every_frame_contributes_to_the_ladder(mtf):
    r = read(mtf)
    frames = {tf for rung in r.ceilings + r.floors for tf in rung.frames}
    assert frames == {"1w", "1d", "15m"}


def _edge(tf: str, price: str, box: str = "C01", side: str = "high") -> Edge:
    return Edge(tf, box, "cluster", side, D(price), False)


def test_a_confluence_rung_needs_two_frames_within_the_tolerance():
    rungs = _rungs([_edge("1w", "100"), _edge("15m", "103"), _edge("1d", "110")],
                   D("90"), D("5"), D("10"))
    assert [r.price for r in rungs] == [D("100"), D("110")]
    assert rungs[0].confluence and rungs[0].frames == ("1w", "15m")
    assert not rungs[1].confluence


def test_rungs_do_not_chain():
    """100 and 104 are one rung, 104 and 108 would be too, but 100 and 108 are not.
    Anchoring each rung on its nearest edge keeps one rung from growing across 8 points
    on the strength of a middle edge."""
    rungs = _rungs([_edge("1w", "100"), _edge("1d", "104"), _edge("15m", "108")],
                   D("90"), D("5"), D("10"))
    assert [[e.price for e in r.edges] for r in rungs] == [[D("100"), D("104")], [D("108")]]


def test_two_boxes_of_one_frame_at_one_price_take_one_slot():
    edges = [_edge("15m", "100", "C01"), _edge("15m", "101", "C04"),
             _edge("15m", "120", "C02"), _edge("15m", "140", "C03")]
    kept = _nearest_groups(edges, D("5"), 2)
    assert [e.box_id for e in kept] == ["C01", "C04", "C02"]


def _view(tf: str, box: Box | None) -> FrameView:
    return FrameView(tf, READY, "", box, "INSIDE" if box else "NO_BOX", None, None,
                     "WAIT", "RANGE_INTERIOR", None, None, "", None, None, 0, 0, None)


def _box(tf: str, bid: str, low: str, high: str) -> Box:
    t = at(date(2026, 3, 2), 9, 15)
    return Box(tf, bid, "cluster", D(low), D(high), t, t + timedelta(days=1), current=True)


def test_nesting_reads_containment_by_price():
    frames = [Frame(tf, at(date(2026, 3, 2), 15, 30), "NO_BARS") for tf in ("1w", "1d", "15m")]
    inside = (_view("1w", _box("1w", "R02", "55000", "58000")),
              _view("1d", _box("1d", "C07", "57000", "57300")),
              _view("15m", _box("15m", "L02", "57260", "57280")))
    lines, nested = _nesting(frames, inside, D("0.5"), D("57270"))
    assert nested and lines[0] == "15m L02  ⊂  D C07  ⊂  W R02"

    outside = inside[:2] + (_view("15m", _box("15m", "L03", "57320", "57340")),)
    lines, nested = _nesting(frames, outside, D("0.5"), D("57330"))
    assert not nested
    assert any("sits ABOVE by 20" in s and "D C07" in s for s in lines)

    no_box = inside[:2] + (_view("15m", None),)
    lines, nested = _nesting(frames, no_box, D("0.5"), D("57270"))
    assert not nested and "INSIDE D C07" in lines[0]


def test_the_reading_never_names_a_trade(m15, mtf):
    for i in (len(m15) - 1, len(m15) - 12, len(m15) - 60):
        text = " ".join(read(mtf, m15[i].close_time).lines()).upper()
        for word in FORBIDDEN:
            assert f" {word} " not in f" {text} ", f"the reading said {word!r}"


def test_a_forbidden_word_in_any_line_is_refused(mtf):
    r = read(mtf)
    poisoned = replace(r.frames[0], where="NO_MAP", note="BUY the weekly")
    with pytest.raises(ValueError, match="tried to say"):
        replace(r, frames=(poisoned,) + r.frames[1:]).lines()


def test_the_page_never_names_a_trade_and_says_it_is_synthetic(mtf):
    """The chart page holds more words than `lines()`: the steps, the tables and the
    hover titles. None of them may name a trade either."""
    from tools.mtfmap import page

    doc = page(mtf, read(mtf), synthetic=True)
    text = re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", " ", doc, flags=re.DOTALL))
    hit = re.search(r"\b(" + "|".join(FORBIDDEN) + r")\b", text, re.IGNORECASE)
    assert hit is None, f"the page said {hit.group(0)!r}"
    assert "SYNTHETIC DATA" in text and "observation only" in text


def test_the_side_is_from_a_closed_vocabulary(m15, mtf):
    for i in (len(m15) - 1, len(m15) - 12, len(m15) - 60, len(m15) - 200):
        r = read(mtf, m15[i].close_time)
        assert r.side in SIDES
        v = r.view("15m")
        if r.side in ("UP", "DOWN"):
            assert v.last_break is not None and v.holding
            assert (r.price > v.last_break.edge) == (r.side == "UP")


def test_the_floor_is_the_nearest_rung_below(mtf):
    r = read(mtf)
    assert r.floor is r.floors[0] and r.ceiling is r.ceilings[0]
    assert r.floor.price <= r.price < r.ceiling.price


def test_each_frame_reports_todays_price_against_its_own_box(mtf):
    r = read(mtf)
    for v in r.frames:
        if v.box is None:
            continue
        if v.where == "INSIDE":
            assert v.box.low <= r.price <= v.box.high and v.gap is None
        else:
            assert v.gap == r.price - (v.box.high if v.where == "ABOVE" else v.box.low)


# ─────────────────────────────────────────────────────────────────────────────
# 5. a scan reading
# ─────────────────────────────────────────────────────────────────────────────
def _scan_moments(m15) -> list[datetime]:
    """15m closes where look-ahead or a wrong frame would show: mid-session, the
    session's last bar, a Monday's first bar and a Friday's last bar."""
    mondays = [k for k in m15
               if k.open_time.weekday() == 0 and (k.open_time.hour, k.open_time.minute) == (9, 15)]
    fridays = [k for k in m15
               if k.open_time.weekday() == 4 and (k.close_time.hour, k.close_time.minute) == (15, 30)]
    return [m15[-12].close_time, m15[-1].close_time, mondays[-1].close_time,
            fridays[-1].close_time]


def test_a_scan_with_the_15m_close_as_its_quote_sees_what_the_full_reading_sees(m15, mtf):
    """The scan is the same map: with the last 15m close as its quote, its W and D
    views and its D-in-W nesting are the full reading's, field for field."""
    for now in _scan_moments(m15):
        full = read(mtf, now)
        scan = read_scan(mtf, now, full.price)
        assert scan.frames == full.frames[:2], f"W and D differ at {now}"
        assert [v.tf for v in scan.frames] == list(SCAN_FRAMES)
        assert scan.nesting[-1] == full.nesting[-1]          # the D-in-W line
        assert scan.scan and not full.scan
        assert (scan.atr_tf, full.atr_tf) == ("1d", "15m")
        assert scan.side == "NO_MAP"
        assert scan.atr == mtf.frame("1d", now).state.atr


def test_the_scan_rung_width_is_its_own_param_times_the_daily_atr(mtf):
    now = mtf.latest_time()
    s = read_scan(mtf, now, read(mtf, now).price)
    assert s.tol == MtfParams().scan_confluence_tol_atr * s.atr
    assert s.ceilings and s.floors
    for rung in s.ceilings + s.floors:
        assert rung.distance_atr == float(rung.distance / s.atr)
    wide = MtfMap(mtf.bars, SYMBOL, MtfParams(scan_confluence_tol_atr=D("0.5")))
    assert read_scan(wide, now, s.price).tol == D("0.5") * s.atr


def test_a_scan_reads_no_15m_bar(m15, mtf):
    """A scan is built from daily bars alone. A map that has no 15m series gives the
    same scan, line for line."""
    d = daily(m15)
    alone = MtfMap({"1d": d, "1w": weekly(d)}, SYMBOL)
    for now in _scan_moments(m15):
        q = read(mtf, now).price
        assert read_scan(alone, now, q) == read_scan(mtf, now, q)


def test_a_scan_before_the_open_does_not_see_that_days_bar(m15, mtf):
    """At 08:45 today's daily bar is in the full data (the fixture holds the whole
    session) but must not be read: the scan equals one over data that ends yesterday.
    On a Monday, last week's weekly bar has just appeared."""
    days = sorted({k.session_date for k in m15})
    mondays = [x for x in days if x.weekday() == 0]
    for day in (days[-1], mondays[-1]):
        now = at(day, 8, 45)
        before = [k for k in m15 if k.session_date < day]
        d = daily(before)
        cut = MtfMap({"1d": d, "1w": weekly(d)}, SYMBOL)
        q = before[-1].c
        assert read_scan(mtf, now, q).lines() == read_scan(cut, now, q).lines()
        v = read_scan(mtf, now, q).view("1d")
        assert v.as_of == at(days[days.index(day) - 1], 15, 30)
    monday = mtf.frame("1w", at(mondays[-1], 8, 45))
    friday = mtf.frame("1w", at(mondays[-1], 8, 45) - timedelta(days=3))
    assert len(monday.visible) == len(friday.visible) + 1


def test_the_quote_moves_no_box(mtf):
    """Two quotes at one moment: every frame is the same object; only where price is
    differs, and each ladder side stays on its own side of its quote."""
    now = mtf.latest_time()
    box = mtf.frame("1d", now).current_box()
    assert box is not None, "the fixture has no current daily box: the test proves little"
    low, high = read_scan(mtf, now, box.low - 1), read_scan(mtf, now, box.high + 1)
    assert low.view("1d").where == "BELOW" and high.view("1d").where == "ABOVE"
    assert low.view("1d").box == high.view("1d").box == box
    for r in (low, high):
        assert all(e.price > r.price for rung in r.ceilings for e in rung.edges)
        assert all(e.price <= r.price for rung in r.floors for e in rung.edges)
    on_edge = read_scan(mtf, now, box.high)
    assert on_edge.view("1d").where == "INSIDE" and on_edge.view("1d").position == 1
    assert any(e.price == box.high for e in on_edge.floors[0].edges)


def test_a_scan_refuses_a_bad_quote_and_a_moment_with_no_daily_bar(m15, mtf):
    now = mtf.latest_time()
    for bad in (55000.5, D("0"), D("-1"), D("NaN"), D("Infinity"), None):
        with pytest.raises(ValueError, match="positive finite Decimal"):
            read_scan(mtf, now, bad)
    with pytest.raises(ValueError, match="no daily bar"):
        read_scan(mtf, m15[0].open_time, D("55000"))


def test_a_scan_never_names_a_trade(m15, mtf):
    now = mtf.latest_time()
    close = read(mtf, now).price
    for q in (close, close - 900, close + 900, close - 4000, close + 4000):
        text = " ".join(read_scan(mtf, now, q).lines())
        hit = re.search(r"\b(" + "|".join(FORBIDDEN) + r")\b", text, re.IGNORECASE)
        assert hit is None, f"the scan said {hit.group(0)!r}"


# ─────────────────────────────────────────────────────────────────────────────
# 6. config
# ─────────────────────────────────────────────────────────────────────────────
class _Cfg:
    def __init__(self, values: dict) -> None:
        self.values = values

    def get(self, key, default="__raise__"):
        if key in self.values:
            return self.values[key]
        if default == "__raise__":
            raise KeyError(key)
        return default


def test_params_yaml_holds_the_documented_defaults():
    from src.config.loader import load_config

    assert MtfParams.from_config(load_config(strict=False)) == MtfParams()


def test_the_map_refuses_to_gate_trades():
    with pytest.raises(MtfConfigError, match="must be false"):
        MtfParams.from_config(_Cfg({"mtfmap.gates_trades": True}))
    with pytest.raises(MtfConfigError, match="must be false"):
        MtfParams.from_config(_Cfg({"mtfmap.gates_trades": None}))


def test_the_scan_rung_width_must_not_be_negative():
    with pytest.raises(MtfConfigError, match="scan_confluence_tol_atr"):
        MtfParams(scan_confluence_tol_atr=D("-0.1"))


def test_lookback_limits_must_be_ordered():
    with pytest.raises(MtfConfigError):
        FrameSpec("1d", 300, 250)
    with pytest.raises(MtfConfigError):
        FrameSpec("1d", 0, 250)
