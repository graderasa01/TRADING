# MTF MAP — weekly, daily and 15m boxes, read together

> Code: `src/mtfmap/` · chart: `tools/mtfmap.py` · tests: `tests/test_mtfmap.py` · decision: D-032.
>
> **Observation layer.** It describes where price is. Nothing in it is a signal, and
> nothing in the trading path may read it. `mtfmap.gates_trades: false` is enforced by
> the loader, and a test enforces the quarantine in both directions.

---

## 0. The one sentence

The weekly and daily boxes say **WHERE** price is. The 15m says **WHAT** price last did.
The ladder lists every box edge above and below price, each tagged with its timeframe.
None of it is an instruction.

---

## 1. Three frames, one detector

| frame | bars | role | moves when | parent |
|---|---|---|---|---|
| **W** weekly | folded from daily bars | WHERE, at the largest scale | a later ISO week has begun | none |
| **D** daily | folded from each session | WHERE, inside that | the session's scheduled close, 15:30 | W |
| **15m** | the repo's own aggregator | WHAT price is doing now | every 15m close | D |

All three frames run on one engine: `build_snapshot`, then `Frontier`, then
`Interpreter`, with the same parameters. No threshold changes per frame. Only the bars
differ.

The trading engine's rule, *15m WHERE, 5m WHAT, 1m WHEN*, is not touched. This map moves
the same idea up one scale for observation. W and D give the location, and the 15m gives
the event. Neither the daily nor the weekly ever vetoes anything (BOX-MODEL §7).

---

## 2. Bars, and when each one becomes visible

Each bar is an exact OHLC fold of the bars below it, so the three charts never disagree
about a price. Synthetic (forward-filled) bars are left out of every fold, because spec 02
excludes them from all detection.

| frame | visible once… | so on a Thursday at 11:00 the frame's last bar is… |
|---|---|---|
| 15m | its own close has passed | the 10:45–11:00 bar |
| 1d | its session's **scheduled** close (15:30) has passed | Wednesday's |
| 1w | a **later** ISO week has begun | last week's |

**The daily rule reads the clock, not the data.** A daily bar folded from a session still
in progress closes at the last 15m bar so far, say 11:00. By the 15m rule that bar would
count as closed at 11:00, and half a day would be mapped as a finished day. This
look-ahead was real, and `test_no_look_ahead_by_truncation` catches it. The test replays
data cut off mid-session against the full set, and the two readings must be identical.

**The weekly rule is conservative on purpose.** A week's last session is not known in
advance: a holiday Friday moves it, and so does a special Saturday session. So "the week
is over" is decided by the calendar moving on. The cost is that the running week is
missing from the weekly map until Monday. Nothing trades in between, so nothing is lost.

---

## 3. Freeze, then move only on your own closes

```
 ... | <-- lookback --> | freeze point | <-- live: previous period + this one --> | now
     [  build_snapshot(canvas): frozen  ] [  Frontier: one on_candle() per bar  ]
```

| frame | freeze point = start of the previous… | re-frozen at |
|---|---|---|
| 15m | session | the first 15m close of a new session |
| 1d | ISO week | the first daily close of a new week |
| 1w | calendar month | the first weekly bar of a new month |

- **Left of the freeze point** the frame's boxes are a frozen snapshot. Nothing edits it.
- **Right of it** the live frontier reads one bar at a time. A box the frontier mints keeps
  the edges it was born with.
- **The previous period, not the current one.** At 09:15 no 15m bar of today exists. A
  frontier frozen at today's start would have nothing to read, and the 15m map would go
  blank at every open.

So between two freeze points a frame changes only when one of its own bars closes. A
weekly box cannot move on a Tuesday. `test_a_frame_moves_only_on_its_own_closes` pins
this.

---

## 4. How far back each frame looks: the flow-anchored lookback

Too short a canvas cannot see the flow price is in. Too long a canvas maps years that no
longer matter. So each frame looks back **to where its parent's current flow began**,
clamped to limits:

```
weekly   as far back as lookback_max_bars allows      (no parent)
daily    back to where the weekly's latest structure began
15m      back to where the daily's latest structure began
         ... then clamped to [lookback_min_bars, lookback_max_bars] of the frame's own bars
```

- **The parent's latest structure** is the box price is in, or else the most recent one.
  If that box sits inside a bigger one in the parent's tree, the outermost box's start is
  used. A child should see the whole parent box it lives in.
- **The parent is read as it was at the child's freeze point**, not as it is now. The
  canvas is decided once per period, so it cannot jump at 15:30 when the daily bar closes.
  `test_the_child_canvas_does_not_jump_when_the_parent_closes` pins this.
- **The rule used is reported, never hidden.** Each frame reports one of:
  - `root`: the frame has no parent;
  - `flow`: back to the parent's flow, inside the limits;
  - `raised_to_min`: the parent's flow is recent, so the minimum applies;
  - `capped_at_max`: the parent's flow is old, so the maximum applies;
  - `no_parent_map`: the parent had no map yet, so the maximum applies.
- **Too little history is said, not guessed.** If a frame has fewer than
  `lookback_min_bars` before its freeze point, it is `INSUFFICIENT_HISTORY`, and that
  frame draws no map.

| `config/params.yaml → mtfmap` | min | max |
|---|---|---|
| `weekly.lookback_*_bars` | 52 (a year) | 156 (three years) |
| `daily.lookback_*_bars` | 60 (a quarter) | 250 (a year) |
| `m15.lookback_*_bars` | 100 (four sessions) | 500 (twenty sessions) |

All six are **HYPOTHESIS**. The weekly minimum means the weekly frame needs about 13 to
14 months of data before it says anything: 52 weeks before the start of the previous
month.

---

## 5. The reading: how it "thinks"

`read(mtf, now)` uses only bars closed by `now`. It asks five questions in this order.

1. **WHERE, weekly.** Which weekly box is current at the last weekly close, and where is
   *today's* price against it? The answer is one of these:
   - `INSIDE` at a position from 0 (box low) to 1 (box high);
   - `ABOVE` or `BELOW` it by a gap;
   - `NO_BOX`;
   - `NO_MAP`.
2. **WHERE, daily.** The same question for the daily box, plus the daily's flow. The flow
   is its last accepted break (two closes beyond an edge) in its live window, and whether
   price is still beyond that edge.
3. **Box inside box.** Is the 15m box inside the daily box, and the daily box inside the
   weekly box? This is checked by price, within `confluence_tol_atr` × the child frame's
   ATR20. Time is not compared, because a weekly box began months before any 15m box.
4. **WHAT, 15m.** The 15m side, from a closed vocabulary:
   - `UP` / `DOWN`: the last accepted break went that way, and price is still beyond its
     edge;
   - `BACK_INSIDE`: price has come back through that edge;
   - `NO_BREAK`;
   - `NO_MAP`.
5. **Whose floor, whose ceiling.** The ladder.
   - **Ceilings** are the edges above price and **floors** the edges below, nearest
     first. The two sides are never one mixed list.
   - Each frame contributes its `ladder_per_frame` nearest distinct prices per side. Two
     boxes of one frame at one price take one slot.
   - Edges closer than `confluence_tol_atr × 15m ATR20` merge into one rung. A rung's
     price is its nearest edge, and nothing chains: an edge joins a rung only within
     tolerance of that nearest edge. When a rung spans more than one price, every edge
     shows its own.
   - A rung holding two or more frames is a **CONFLUENCE**.

Each frame is read **at its own time**. Suppose price has left the daily box on the 15m.
The daily box is still the daily box until a daily bar closes, and the reading reports
both facts:
- the daily box as it stood at the last daily close;
- today's price ABOVE (or BELOW) it, and by how much;
- the note *this frame has not closed a bar since*.

`MtfReading.lines()` raises if any line holds a word from `FORBIDDEN`. That covers words
such as entry, exit, stop, target, buy, sell and size. The chart page is checked the same
way, including its hover titles.

### A scan reading: daily bars and a quote

A scan looks at many instruments before or during a session. It has daily bars and the
live quote, but no 15m bars. `read()` cannot run without 15m bars, because its price is
the last 15m close and its rung width is in 15m ATR. `read_scan(mtf, now, quote)` is the
reading for that case:

| | full reading `read()` | scan `read_scan()` |
|---|---|---|
| frames | W, D, 15m | W, D |
| price | the last 15m close | the quote (it moves no box) |
| ATR | 15m ATR20 | daily ATR20 |
| rung width | `confluence_tol_atr` (0.5) × that ATR | `scan_confluence_tol_atr` (0.1) × that ATR |
| 15m SIDE | UP / DOWN / BACK_INSIDE / NO_BREAK / NO_MAP | NO_MAP |
| nesting | 15m in D, D in W | D in W |

Everything else is the same code. Each frame is still read at its own last close. At
08:45 the daily frame's last bar is yesterday's, and this week's weekly bar does not
exist yet. With the last 15m close as its quote, a scan's W and D views are the full
reading's W and D views, field for field (`tests/test_mtfmap.py`).

`scan_confluence_tol_atr = 0.1` is a HYPOTHESIS. It is meant to give about the same rung
width in price as 0.5 × 15m ATR20. The two golden sets do not quite agree with that. The
daily ATR20 there was 3.7× the 15m ATR20 (synthetic) and 4.4× (Bank Nifty, 39 sessions),
as medians over 60 moments. So the scan's rungs are 0.37–0.44 × 15m ATR wide: a little
narrower than the full reading's. The value is left as written, because it has not been
tuned on anything.

---

## 6. The chart

```bash
python tools/mtfmap.py --synthetic
python tools/mtfmap.py --symbol "NIFTY BANK" --day 2026-03-04
python tools/mtfmap.py --symbol "NIFTY BANK" --day 2026-03-04 --at 11:45
```

The tool writes `reports/mtfmap/<symbol>_<day>_<HHMM>.html` (gitignored) and prints the
reading. The page has no JavaScript. It has four parts:

- **The scene.** The last five sessions of 15m candles, with:
  - the weekly and daily current boxes as bands, from where each began;
  - the 15m boxes at their real width;
  - the 15m freeze line;
  - on the right, a strip with every rung of the ladder at its own price, on the same
    y-scale.
- **Weekly and daily, each in its own time.** Each panel shows that frame's candles and
  boxes, its freeze point, and a line at today's price. The daily panel also shows the
  current weekly box as context.
- **The reading.** The five questions above, then a table of each frame against today's
  price, then the ladder as a table (the table view of the strip).
- **How far back each frame looks.** Each frame's canvas, its limits, and the rule that
  decided it.

Colours carry the frame: weekly blue, daily orange, 15m aqua. They were validated for
colour-blind separation in light and dark mode. Every box also carries a text tag, so
colour is never the only cue.

For real data, the tool loads a daily bar for every session (default 900 sessions). It
loads 15m bars only for the last `m15.lookback_max_bars ÷ 25 + 4` sessions, which is all
the 15m frame can reach.

---

## 7. Four bugs in shared code, found while building this

Each fix is pinned by a test that fails on the old code.

1. **The frontier re-adopted the oldest of two overlapping shelves** (`src/boxes/frontier.py`).
   - When price sat in a later, tighter shelf, the frontier adopted the first known node
     that passed the overlap test, which was the older and wider one. It then reported
     `ACCEPTED_ABOVE` three times while price sat inside the newer shelf.
   - `_known_match` now picks the best-fitting band (intersection over union), with ties
     going to the most recent.
   - **This also changes what the 5m live map adopts.** Its tests pass.
2. **Duplicate node ids** (`src/boxes/hierarchy.py`). Parent ranges restarted at `R01`
   while chain ranges already used it. Parent ranges now continue the chain's numbering.
3. **Daily bars read as session gaps** (`src/domain/models.py::is_session_gap`).
   - Every daily step crosses a night, so `migration(session_aware=True)` read every daily
     trend as `0.0`, and `split_moves_at_sessions` cut daily chains apart.
   - Gap logic now applies only between intraday sessions.
4. **A partial daily bar looked closed.** See §2. The visibility rule now reads the
   scheduled session close.

---

## 8. The honest ledger

- **Every number in `mtfmap:` is a hypothesis**: the six lookback limits,
  `confluence_tol_atr` and `ladder_per_frame`. They were reasoned, not measured.
- **There is no outcome validation.** None of these has been measured:
  - whether a CONFLUENCE rung behaves any differently from a single edge;
  - whether "INSIDE the weekly at 0.67" says anything;
  - whether a 15m side of `UP` is followed by anything.

  The repo's own record argues for caution.
  - The last end-to-end test of boxes found position grading *inverted*: the "best" bucket
    was the worst. That was on the old engine (CLUSTER-RANGE-MAP.md §11).
  - At a release, `MFE > MAE` was 46.2% on teach and 40.9% on validate. That is below a
    coin flip, before any cost (REACTIVE-TRADER.md).
- **The demo is synthetic.** `tools/mtfmap_synthetic.py` is a designed path with structure
  at three scales, so the page has something to draw. It is labelled on the page and
  measures nothing.
- **Before any of this may touch a decision:**
  1. Register the claim in `tools/hypothesis.py`.
  2. Measure it on the teach split, net of costs.
  3. If it survives, write a separate decision to let it gate.

  Until then `gates_trades` stays `false`, and the loader refuses to start otherwise.

---

## 9. The golden file: the map as a test for its copy

chart1 is getting a TypeScript copy of this map (`CHART1-MAP-PORT-PLAN.md`). A copy that
"looks about right" would think differently in ways nobody would notice. So
`tools/mtfmap_golden.py` writes down everything the map decides, for a set of candles and
a set of moments, and the copy must write the same file.

```bash
python tools/mtfmap_golden.py --synthetic
python tools/mtfmap_golden.py --chart1 PATH/kite-nifty-bank-1m-60d.json
python tools/mtfmap_golden.py --candles FILE.json    # a `candles` block: 1d and 15m, 1w optional
python tools/mtfmap_golden.py --synthetic --lean-check
```

- **In the file:**
  - the input candles;
  - for each moment, per frame: status, lookback, freeze point, every box (id, kind, low,
    high, start, end, parent, current), the last accepted break, the map state, and
    today's price against the frame's box;
  - the ladder with every edge, and the reader's lines;
  - every frozen map (snapshot) those moments stand on, once each: the canvas it was
    built on (timeframe, first bar, bar count) and every field of every node and
    relation. The port's box engine (step T2) is checked on these before the live part
    and the reader exist;
  - for every frozen map, the live run on it (format 3, for step T3): the frontier over
    the longest live window any moment puts on that map, with each candle's frontier
    reading (all but the micro view) and the interpreter's state, then the finalised,
    current and left nodes and the pool at the end. Every shorter window is a prefix of
    it, because the frontier is causal;
  - scan readings (format 4, for step T4): `read_scan` at 08:45 IST on every day the
    moments fall on. The quotes are the last daily close, that ± one daily ATR20 (on a
    0.05 tick), and the two edges of the daily frame's current box, which put the quote
    exactly on an edge;
  - the params, every constant of the ported modules, the decimal context, and how this
    Python adds floats in `sum()` (`float_sum`: 3.12 and later use a compensated sum).
- **Moments:** every 15m close of the last 2 sessions, and the last close of the 10
  sessions before them (`--sessions`, `--days`).
- **Where:** `reports/golden/`, which is gitignored. Market data is not committed. The
  synthetic file is rebuilt by the command above.
- **Drift:** `tests/test_mtfmap_golden.py` pins the hash of a small synthetic golden. If
  the map's output changes, that test fails on purpose. Then regenerate the goldens, give
  them to the chart1 port, and update the hash.
- **Lean check:** the port leaves out the micro observer, the route and the corridor.
  Switching those three off changed nothing: 0 of 60 readings on the synthetic market, and
  0 of 60 on chart1's recorded Bank Nifty minutes. The test keeps checking it. It also
  fails if one of the three stops being called, because then switching it off would prove
  nothing.

Runs on 15 Dec 2026 (format 4, with scans). Format 4 also renamed a reading's `atr15` to
`atr` and added `atr_tf` and `scan`. Apart from those keys the readings, snapshots and
live runs are format 3's, value for value; format 3 added the live runs to format 2, and
format 1 had the same readings.

| set | readings | scans | snapshots | live candles | W | D | 15m | size |
|---|---|---|---|---|---|---|---|---|
| synthetic | 60 | 60 | 16 | 638 | READY | READY | READY | 2,242 KiB |
| chart1 Bank Nifty, 39 sessions of 1m | 60 | 36 | 12 | 600 | INSUFFICIENT | INSUFFICIENT | READY | 1,365 KiB |

The Bank Nifty recording is too short for the daily frame (60 bars before its freeze
point) and the weekly frame (52). A set with all three frames READY on real data needs
real daily bars. chart1's daily cache (`DAILY_KEEP = 320`) holds enough, though only just
for the weekly frame. For full readings it also needs some 15m bars, because their price
is the last 15m close. Scans need daily bars only.

---

## 10. Files

| file | what |
|---|---|
| `src/mtfmap/bars.py` | folds, visibility, the parent period |
| `src/mtfmap/params.py` | `MtfParams` from `config/params.yaml → mtfmap`; refuses `gates_trades: true` |
| `src/mtfmap/frame.py` | `Frame`, `MtfMap`, freeze point, flow-anchored lookback |
| `src/mtfmap/reader.py` | `read()` → `MtfReading`: where, side, nesting, ladder, `lines()`; `read_scan()` for daily bars and a quote (§5) |
| `tools/mtfmap.py` | the chart page |
| `tools/mtfmap_synthetic.py` | the synthetic market for the demo and the tests |
| `tests/test_mtfmap.py` | bars, time, limits, reading, scan, config |
| `tools/mtfmap_golden.py` | the golden file for the chart1 port (§9) |
| `tests/test_mtfmap_golden.py` | the file, drift, lean check, time, chart1's inputs |
| `tests/test_livemap_quarantine.py` | no trading module imports `mtfmap`, and `mtfmap` imports none |
