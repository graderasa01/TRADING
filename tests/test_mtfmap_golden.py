"""
The map's golden file — `tools/mtfmap_golden.py`, steps T1 to T4 of
`CHART1-MAP-PORT-PLAN.md`.

chart1 gets a TypeScript copy of the map, and passes only if it writes the same file.
So the file itself must be trustworthy. The tests pin five things:

```
1. the file    the same input gives the same bytes; it reads back as written; its own
               candles rebuild its own readings and scans, every snapshot from its
               canvas and every live run from its bars
2. drift       the synthetic golden's hash: any change to the map's output is a
               deliberate one, and the chart1 port is told
3. lean        switching off micro, route and corridor (left out of the port)
               changes nothing, and each of them really was called
4. time        a reading or a scan from data cut off at `now` is the one from all the
               data; the 15m cut that keeps the file small changes nothing either
5. inputs      chart1's candle quality: a gap is synthetic, a forming bar is refused
```

Everything runs on the SYNTHETIC market in `tools/mtfmap_synthetic.py`. It is not Bank
Nifty and nothing here measures a market.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from decimal import Decimal

import pytest

from src.boxes.frontier import run
from src.boxes.snapshot import build_snapshot
from src.livemap.interpreter import Interpreter
from src.domain.models import IST, Candle
from src.mtfmap.bars import FRAMES, daily, weekly
from src.mtfmap.frame import MtfMap
from src.mtfmap.params import MtfParams
from src.mtfmap.reader import read, read_scan
from tools import mtfmap_golden as G

#: The synthetic golden over `NOWS` (below), as `dumps()` writes it. When the map's
#: output changes on purpose, regenerate the goldens for chart1 and update this. See
#: `test_the_synthetic_golden_has_not_drifted`. Format 2 (14 Dec) added `float_sum` and
#: `snapshots`; its readings are the format-1 readings byte for byte (format 1 hashed to
#: 3e157d4e…8a21). Format 3 (14 Dec) added `live`; without it the file is format 2 byte
#: for byte (format 2 hashed to fe30182f…51a6). Format 4 (15 Dec) added `scans`, renamed
#: a reading's `atr15` to `atr` and gave it `atr_tf` and `scan`; the readings are format
#: 3's otherwise, value for value (format 3 hashed to 3fce3bd0…4e84).
GOLDEN_SHA256 = "42e40bd5660fb7c83eee69781505c6928ddf38f824d04442ae3da629054e6f36"


@pytest.fixture(scope="module")
def synthetic():
    return G.synthetic_bars()


@pytest.fixture(scope="module")
def nows(synthetic):
    """Three session closes, then five moments of the last session: 8 readings."""
    _, bars = synthetic
    every = G.pick_nows(bars["15m"], sessions=1, days=3)
    return every[:3] + every[3::6]


@pytest.fixture(scope="module")
def cut(synthetic, nows):
    symbol, bars = synthetic
    return G.trim_15m(symbol, bars, nows, MtfParams())


@pytest.fixture(scope="module")
def golden(synthetic, nows, cut):
    symbol, _ = synthetic
    return G.golden(symbol, cut, nows, source="synthetic: tests/test_mtfmap_golden.py",
                    synthetic=True)


def strip_counts(readings: list[dict]) -> list[dict]:
    """The two numbers that count the bars in the file (see the tool's docstring)."""
    out = json.loads(json.dumps(readings))
    for r in out:
        for f in r["frames"]:
            f.pop("visible_bars")
            if f["tf"] == "15m" and f["lookback"] is not None:
                f["lookback"].pop("available")
    return out


# ─────────────────────────────────────────────────────────────────────────────
# 1. the file
# ─────────────────────────────────────────────────────────────────────────────
def test_the_same_input_gives_the_same_bytes(synthetic, nows, cut, golden):
    symbol, _ = synthetic
    again = G.golden(symbol, cut, nows, source="synthetic: tests/test_mtfmap_golden.py",
                     synthetic=True)
    assert G.dumps(again) == G.dumps(golden)


def test_the_file_reads_back_as_written_one_reading_per_line(golden):
    text = G.dumps(golden)
    assert json.loads(text) == golden
    lines = text.splitlines()
    reading_lines = [x for x in lines if x.startswith('  {"now_ms":')]
    assert len(reading_lines) == len(golden["readings"]) + len(golden["scans"])
    assert golden["scans"], "the file has no scan: the port tests none"
    for x in reading_lines:
        json.loads(x.rstrip(","))
    snapshot_lines = [x for x in lines if x.startswith('  {"tf":') and '"nodes":' in x]
    assert len(snapshot_lines) == len(golden["snapshots"]) > 0
    for x in snapshot_lines:
        json.loads(x.rstrip(","))
    step_lines = [x for x in lines if x.startswith('   {"reading":')]
    assert len(step_lines) == sum(len(run["steps"]) for run in golden["live"]) > 0
    for x in step_lines:
        json.loads(x.rstrip(","))


def test_a_nan_or_an_infinity_is_never_written():
    """JSON has neither, and the port's JSON reader would refuse the file."""
    for bad in (float("nan"), float("inf"), -float("inf")):
        with pytest.raises(ValueError):
            G._one({"x": bad})


def test_the_files_own_candles_rebuild_its_readings(golden):
    """The port gets nothing but the file. Strings back to Decimals and milliseconds
    back to times must give the map exactly the input it had."""
    g = json.loads(G.dumps(golden))
    bars = G.candles_from_json(g["candles"], g["symbol"])
    nows = [G.from_ms(r["now_ms"]) for r in g["readings"]]
    assert G.readings(g["symbol"], bars, nows, MtfParams()) == g["readings"]
    mtf = MtfMap(bars, g["symbol"])
    assert [G.reading_json(mtf, read_scan(mtf, G.from_ms(x["now_ms"]), Decimal(x["price"])))
            for x in g["scans"]] == g["scans"]


def test_every_snapshot_rebuilds_from_its_own_canvas(golden):
    """Step T2's test, in Python: the port gets the file, cuts each snapshot's canvas
    out of the file's candles and builds it again. The same must hold here."""
    g = json.loads(G.dumps(golden))
    bars = G.candles_from_json(g["candles"], g["symbol"])
    for s in g["snapshots"]:
        canvas = G.canvas_of(bars, s)
        again = build_snapshot(canvas, s["symbol"], version=s["version"])
        assert G.ms(again.built_at) == s["built_at_ms"]
        assert [G.plain(n) for n in again.nodes] == s["nodes"], s["version"]
        assert [G.plain(r) for r in again.relations] == s["relations"], s["version"]


def test_the_snapshots_are_exactly_the_ones_the_readings_stand_on(golden):
    """Each ready frame of each reading has its snapshot in the file, and the file has
    no other. A frame's canvas ends just before its live part, which starts at the
    freeze point."""
    opens = {tf: [row[0] for row in rows] for tf, rows in golden["candles"].items()}
    wanted = set()
    for r in golden["readings"]:
        for f in r["frames"]:
            if f["status"] != "READY":
                continue
            at = opens[f["tf"]].index(f["freeze_ms"])
            wanted.add((f["tf"], opens[f["tf"]][at - f["canvas_bars"]], f["canvas_bars"]))
    have = [(s["tf"], s["from_ms"], s["bars"]) for s in golden["snapshots"]]
    assert len(have) == len(set(have))
    assert set(have) == wanted
    assert {s["tf"] for s in golden["snapshots"]} == set(FRAMES)


def live_bars_of(bars, run_: dict) -> tuple[list[Candle], list[Candle]]:
    """A run's canvas and its live bars, cut out of the file's candles as the port does."""
    canvas = G.canvas_of(bars, run_)
    rows = list(bars[run_["tf"]])
    start = rows.index(canvas[-1]) + 1
    live = rows[start:start + run_["live_bars"]]
    assert len(live) == run_["live_bars"], run_["version"]
    return canvas, live


def test_every_live_run_rebuilds_from_its_own_bars(golden):
    """Step T3's test, in Python: snapshot, frontier and interpreter, from nothing but
    the file. Every step's reading and state, the frozen nodes and the end state."""
    g = json.loads(G.dumps(golden))
    bars = G.candles_from_json(g["candles"], g["symbol"])
    for r in g["live"]:
        canvas, live = live_bars_of(bars, r)
        snap = build_snapshot(canvas, g["symbol"], version=r["version"])
        fr = run(snap, canvas, live)
        it = Interpreter(snap, fr)
        assert [G.frontier_reading_json(x) for x in fr.readings] == [
            st["reading"] for st in r["steps"]], r["version"]
        assert [G.state_json(it.read(x)) for x in fr.readings] == [
            st["state"] for st in r["steps"]], r["version"]
        assert [G.plain(n) for n in fr.history()] == r["finalised"]
        assert G.plain(fr.current) == r["current"]
        assert G.plain(fr.left) == r["left"]
        assert [n.id for n in it.pool_at(len(fr.candles) - 1)] == r["pool_at_end"]


def test_the_live_runs_are_exactly_the_ones_the_readings_stand_on(golden):
    """One run per snapshot, in the same order, each as long as the longest live window
    a reading puts on it."""
    runs = {(r["tf"], r["from_ms"], r["bars"]): r for r in golden["live"]}
    assert list(runs) == [(s["tf"], s["from_ms"], s["bars"]) for s in golden["snapshots"]]
    assert [r["version"] for r in golden["live"]] == [
        s["version"] for s in golden["snapshots"]]
    opens = {tf: [row[0] for row in rows] for tf, rows in golden["candles"].items()}
    longest: dict[tuple, int] = {}
    for rd in golden["readings"]:
        for f in rd["frames"]:
            if f["status"] != "READY":
                continue
            at = opens[f["tf"]].index(f["freeze_ms"])
            key = (f["tf"], opens[f["tf"]][at - f["canvas_bars"]], f["canvas_bars"])
            longest[key] = max(longest.get(key, 0), f["live_bars"])
    assert {k: r["live_bars"] for k, r in runs.items()} == longest
    for r in golden["live"]:
        assert len(r["steps"]) == r["live_bars"]
        assert [st["reading"]["index"] for st in r["steps"]] == list(
            range(r["bars"], r["bars"] + r["live_bars"]))


def test_a_frame_reads_its_state_off_its_own_step_of_the_run(golden):
    """The port checks the frontier over whole runs, but a frame runs it over a prefix
    and reads only the last bar. The two agree: the frontier reads no later bar, and the
    four state fields the reader uses do not read the interpreter's pool."""
    opens = {tf: [row[0] for row in rows] for tf, rows in golden["candles"].items()}
    runs = {(r["tf"], r["from_ms"], r["bars"]): r for r in golden["live"]}
    checked = 0
    for rd in golden["readings"]:
        for f in rd["frames"]:
            if f["status"] != "READY":
                continue
            at = opens[f["tf"]].index(f["freeze_ms"])
            run_ = runs[(f["tf"], opens[f["tf"]][at - f["canvas_bars"]], f["canvas_bars"])]
            st = run_["steps"][f["live_bars"] - 1]["state"]
            assert f["state"] == {"status": st["status"], "market_state": st["market_state"],
                                  "arrival": st["arrival"]["describe"], "atr": st["atr"]}
            steps = run_["steps"][:f["live_bars"]]
            brk = next((x["reading"] for x in reversed(steps) if x["reading"]["interaction"]
                        in ("ACCEPTED_ABOVE", "ACCEPTED_BELOW")), None)
            if brk is None:
                assert f["last_break"] is None
            else:
                assert f["last_break"]["box"] == brk["left_id"]
                assert f["last_break"]["edge"] == brk["left_edge"]
                assert f["last_break"]["direction"] == (
                    "up" if brk["interaction"] == "ACCEPTED_ABOVE" else "down")
            checked += 1
    assert checked > 0


def test_the_file_says_how_its_floats_were_added(golden):
    assert golden["float_sum"] == G.FLOAT_SUM in ("neumaier", "plain")
    assert golden["format"] == "mtfmap-golden/4"


def test_candles_survive_the_round_trip(cut):
    back = G.candles_from_json(json.loads(json.dumps(G.candles_to_json(cut))),
                               cut["15m"][0].symbol)
    for tf in FRAMES:
        assert back[tf] == list(cut[tf])
        assert all(k.open_time.utcoffset() == timedelta(hours=5, minutes=30)
                   for k in back[tf])


def test_weekly_bars_are_folded_when_the_file_has_none(cut):
    block = G.candles_to_json(cut)
    block["1w"] = []
    back = G.candles_from_json(block, "X")
    assert back["1w"] == weekly(back["1d"])


def test_every_reading_holds_all_three_frames_and_both_sides(golden):
    assert golden["format"] == G.FORMAT
    for r in golden["readings"]:
        assert [f["tf"] for f in r["frames"]] == list(FRAMES)
        price = Decimal(r["price"])
        assert all(Decimal(x["price"]) > price for x in r["ceilings"])
        assert all(Decimal(x["price"]) <= price for x in r["floors"])
        for f in r["frames"]:
            ids = [b["id"] for b in f["boxes"]]
            assert len(ids) == len(set(ids)), f"{f['tf']} repeats a box id"
            assert sum(b["current"] for b in f["boxes"]) <= 1


def test_every_scan_is_a_scan_at_0845_on_a_reading_day_with_its_quotes(golden, nows):
    """Scans run before the open on the days the readings fall on. Each moment reads
    the last daily close, that ± one daily ATR on the tick, then the current daily
    box's edges (when there is one), in that order."""
    scans = golden["scans"]
    by_moment: dict[int, list[dict]] = {}
    for x in scans:
        assert [f["tf"] for f in x["frames"]] == ["1w", "1d"]
        assert (x["scan"], x["atr_tf"], x["side"]) == (True, "1d", "NO_MAP")
        assert x["now"][11:16] == "08:45"
        by_moment.setdefault(x["now_ms"], []).append(x)
    days = sorted({n.astimezone(IST).date() for n in nows})
    assert [G.from_ms(t).date() for t in by_moment] == days
    bars = G.candles_from_json(golden["candles"], golden["symbol"])
    for t, group in by_moment.items():
        day = [k for k in bars["1d"] if k.close_time <= G.from_ms(t)]
        close, atr = day[-1].c, Decimal(group[0]["atr"])
        quotes = [Decimal(x["price"]) for x in group]
        assert quotes[:3] == [close, G.to_tick(close + atr), G.to_tick(close - atr)]
        d = group[0]["frames"][1]
        cur = [b for b in d["boxes"] if b["current"]]
        assert quotes[3:] == ([Decimal(cur[0]["high"]), Decimal(cur[0]["low"])] if cur else [])
        assert all(x["atr"] == group[0]["atr"] for x in group)


def test_the_constants_the_port_must_share_are_written(golden):
    c = golden["constants"]
    assert c["src.boxes.structure"]["BREAK_CLOSES"] == 2
    assert c["src.boxes.structure"]["ATR_BARS"] == 20
    assert c["src.boxes.adaptive"]["MIN_STEP"] == "0.05"
    assert c["src.boxes.adaptive"]["WINDOWS"][0] == 8
    assert c["src.mtfmap.bars"]["PARENT"] == {"1w": None, "1d": "1w", "15m": "1d"}
    assert c["src.feed.replay_feed"]["SESSION_LAST_CANDLE"] == "15:29:00"
    assert golden["decimal"] == {"prec": 28, "rounding": "ROUND_HALF_EVEN"}
    assert golden["params"]["m15"] == [100, 500]


def test_pick_nows_takes_session_closes_then_every_close_of_the_last_sessions(synthetic):
    _, bars = synthetic
    m15 = bars["15m"]
    nows = G.pick_nows(m15, sessions=2, days=3)
    days = sorted({k.session_date for k in m15})
    assert len(nows) == 3 + 2 * 25
    assert nows == sorted(nows)
    assert [n.date() for n in nows[:3]] == days[-5:-2]
    assert all((n.hour, n.minute) == (15, 30) for n in nows[:3])
    assert {n.date() for n in nows[3:]} == set(days[-2:])
    with pytest.raises(ValueError):
        G.pick_nows(m15, sessions=-1, days=0)
    with pytest.raises(ValueError):
        G.pick_nows([], sessions=1, days=1)


# ─────────────────────────────────────────────────────────────────────────────
# 2. drift
# ─────────────────────────────────────────────────────────────────────────────
def test_the_synthetic_golden_has_not_drifted(golden):
    """The chart1 port is tested against these files. If the map's output changes and
    the files don't, the port goes on matching a map that no longer exists.

    A failure here is not a bug by itself. If the change was meant: run the tool before
    and after (`python tools/mtfmap_golden.py --synthetic`, and `--chart1 ...`), read
    the diff (one reading per line), give the new files to the chart1 port, and put the
    new hash in `GOLDEN_SHA256`."""
    assert G.digest(G.dumps(golden)) == GOLDEN_SHA256, (
        "the map's output changed; see this test's docstring")


# ─────────────────────────────────────────────────────────────────────────────
# 3. lean
# ─────────────────────────────────────────────────────────────────────────────
def test_switching_off_what_the_port_leaves_out_changes_nothing(synthetic, nows, cut,
                                                                golden):
    symbol, _ = synthetic
    assert G.lean_check(symbol, cut, nows, MtfParams(), full=golden["readings"]) == []


def test_the_lean_check_fails_loudly_if_a_part_is_never_called(synthetic, nows, cut,
                                                               monkeypatch):
    symbol, _ = synthetic
    monkeypatch.setattr(G, "LEAN_OFF", G.LEAN_OFF + (("src.boxes.micro.MicroView", None),))
    with pytest.raises(AssertionError, match="never called"):
        G.lean_check(symbol, cut, nows[:1], MtfParams())


# ─────────────────────────────────────────────────────────────────────────────
# 4. time
# ─────────────────────────────────────────────────────────────────────────────
def test_a_reading_is_the_same_from_data_cut_off_at_now(synthetic, nows):
    """Mid-session: today's daily bar and this week's weekly bar exist in the full data
    but must not be read. Built from 15m bars cut at `now`, they are partial."""
    symbol, bars = synthetic
    now = nows[5]
    m15 = [k for k in bars["15m"] if k.close_time <= now]
    d = daily(m15)
    short = {"1w": weekly(d), "1d": d, "15m": m15}
    full_map, short_map = MtfMap(bars, symbol), MtfMap(short, symbol)
    assert (G.reading_json(short_map, read(short_map, now))
            == G.reading_json(full_map, read(full_map, now)))


def test_a_scan_is_the_same_from_data_cut_off_at_now(synthetic, nows):
    """At 08:45 the day's daily bar exists in the full data but not yet in the market.
    A scan from daily bars that end the evening before is the same scan."""
    symbol, bars = synthetic
    now = G.scan_moments(nows)[-1]
    days = [k for k in bars["1d"] if k.session_date < now.date()]
    short = MtfMap({"1w": weekly(days), "1d": days}, symbol)
    full = MtfMap(bars, symbol)
    assert len(days) < len(bars["1d"]), "the full data has no bar for that day"
    for q in G.scan_quotes(full, now):
        assert (G.reading_json(short, read_scan(short, now, q))
                == G.reading_json(full, read_scan(full, now, q)))


def test_the_15m_cut_changes_no_box_no_lookback_and_no_line(synthetic, nows, cut):
    symbol, bars = synthetic
    assert len(cut["15m"]) < len(bars["15m"]), "nothing was cut: the test proves nothing"
    assert cut["1d"] == list(bars["1d"]) and cut["1w"] == list(bars["1w"])
    some = [nows[0], nows[-1]]
    whole = G.readings(symbol, bars, some, MtfParams())
    part = G.readings(symbol, cut, some, MtfParams())
    assert strip_counts(part) == strip_counts(whole)


def test_the_cut_starts_at_a_session_open(cut):
    first = cut["15m"][0]
    assert (first.open_time.hour, first.open_time.minute) == (9, 15)


# ─────────────────────────────────────────────────────────────────────────────
# 5. inputs
# ─────────────────────────────────────────────────────────────────────────────
def chart1_file(tmp_path, rows, key="KITE:NSE:NIFTY BANK|1m"):
    path = tmp_path / "recorded.json"
    path.write_text(json.dumps({"note": "test", "sessions": [], "series": {key: rows}}),
                    encoding="utf-8")
    return path


def minute_rows(qualities: list[str]) -> list[list]:
    start = datetime(2026, 10, 26, 9, 15, tzinfo=IST)
    out = []
    for i, q in enumerate(qualities):
        t = start + timedelta(minutes=i)
        a = G.ms(t)
        out.append([a, a + 60_000, 54000.5 + i, 54010.25 + i, 53990 + i, 54005.05 + i, q])
    return out


def test_chart1_rows_keep_their_prices_and_times(tmp_path):
    path = chart1_file(tmp_path, minute_rows(["BACKFILL", "LIVE", "HISTORICAL"]))
    symbol, m1 = G.chart1_minutes(path, "KITE:NSE:NIFTY BANK|1m")
    assert symbol == "NIFTY BANK"
    first = m1[0]
    assert isinstance(first, Candle) and first.tf == "1m"
    assert first.open_time == datetime(2026, 10, 26, 9, 15, tzinfo=IST)
    assert first.close_time - first.open_time == timedelta(minutes=1)
    assert (first.o, first.h, first.l, first.c) == (
        Decimal("54000.5"), Decimal("54010.25"), Decimal("53990"), Decimal("54005.05"))
    assert not any(k.synthetic for k in m1)


def test_a_chart1_gap_or_synthetic_bar_is_synthetic_here(tmp_path):
    path = chart1_file(tmp_path, minute_rows(["BACKFILL", "GAP", "SYNTHETIC"]))
    _, m1 = G.chart1_minutes(path, "KITE:NSE:NIFTY BANK|1m")
    assert [k.synthetic for k in m1] == [False, True, True]


@pytest.mark.parametrize("quality", ["LIVE_PARTIAL", "WHATEVER"])
def test_a_forming_or_unknown_chart1_bar_is_refused(tmp_path, quality):
    path = chart1_file(tmp_path, minute_rows(["BACKFILL", quality]))
    with pytest.raises(ValueError, match="never reach the map"):
        G.chart1_minutes(path, "KITE:NSE:NIFTY BANK|1m")


def test_a_missing_or_non_minute_chart1_series_is_refused(tmp_path):
    path = chart1_file(tmp_path, minute_rows(["BACKFILL"]), key="KITE:NSE:NIFTY BANK|5m")
    with pytest.raises(ValueError, match="no series"):
        G.chart1_minutes(path, "KITE:NSE:NIFTY BANK|1m")
    with pytest.raises(ValueError, match="only 1m"):
        G.chart1_minutes(path, "KITE:NSE:NIFTY BANK|5m")


def test_times_are_whole_milliseconds_and_never_naive():
    t = datetime(2026, 10, 26, 9, 15, tzinfo=IST)
    assert G.from_ms(G.ms(t)) == t
    with pytest.raises(ValueError):
        G.ms(datetime(2026, 10, 26, 9, 15))
    with pytest.raises(ValueError):
        G.from_ms(1.5)


# ─────────────────────────────────────────────────────────────────────────────
# the command line
# ─────────────────────────────────────────────────────────────────────────────
def test_the_command_line_writes_a_file_that_rebuilds_itself(tmp_path, capsys):
    first = tmp_path / "a.json"
    assert G.main(["--synthetic", "--sessions", "0", "--days", "2",
                   "--out", str(first)]) == 0
    g = json.loads(first.read_text(encoding="utf-8"))
    assert g["format"] == G.FORMAT and g["synthetic"] is True
    assert len(g["readings"]) == 2
    second = tmp_path / "b.json"
    assert G.main(["--candles", str(first), "--sessions", "0", "--days", "2",
                   "--out", str(second)]) == 0
    assert json.loads(second.read_text(encoding="utf-8"))["readings"] == g["readings"]
    assert G.main(["--candles", str(first), "--sessions", "0", "--days", "2",
                   "--lean-check"]) == 0
    assert "different: 0" in capsys.readouterr().out
