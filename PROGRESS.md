# PROGRESS

## 2026-12-16 — B3: 🎫 the ✅ Entry Ready ticket and ✓ Apply (PAPER) (built, behind settings)

**B3 is built. On the watch, a ✅ / 🚀 zone that passes every gate now shows its 🎫 ticket — BUY the
shares, CNC, Carry, the highest entry, SL, target, the risk / reward ₹, R and the backup stop — with
a ✓ Apply (PAPER) button. Your ✓ makes it a PAPER pattern on the stock's own chart: simulated fills
only, nothing sent to Kite, LIVE untouched. The row then shows the ticket's state (waiting → order →
in the trade → over). Settings off = the app exactly as before.**

chart1, new branch `claude/breakout-b3` (commit `59dc50c`), on top of `claude/breakout-b2` (`2db0fd7`):

```
tests/acceptance/breakout-ticket.test.ts           21 passed (new)
tests/integration/boxwatch-ticket.test.ts           1 passed (new)
tests/web/box-breakout-ticket.test.ts               3 passed (new)
pnpm typecheck                                      green
pnpm test                                           2648 passed · 2 failed · 1 skipped   (189 files, 26.0 min)
```

- The 2 failures are the known stock-delivery NRML tests (they failed before B1 too).
- **The ticket** (`brTicketPlan`, pure): the entry cap = the price now + 0.05 ATR (no chase above
  it); the shares = risk ₹ ÷ (the worst fill − SL), the worst fill = the cap + the order's offset and
  reprice ticks, so the risk never exceeds the setting; every B1 gate again at the ticket's prices;
  no ticket under the zone.
- **✓ Apply** (`POST /api/boxwatch/ticket`): the server checks everything again, one ✓ at a time —
  the 🚀 lists on, 09:30–15:00 in the session, the zone still READY and passing, a LIVE feed, the
  same SL and target the page showed (never more shares than shown) — and the limits: one ticket per
  stock per day, none while the stock's earlier ticket is open, 3 new a day, 5 open, their risk
  within 5 × the risk setting. Then the PAPER pattern (`brTicketDoc`, pure; anything but PAPER
  throws): BUY CNC, Carry, the entry on a price above the zone and at most the cap, a 15m close under
  the zone cancels before the entry, SL and target on the stock's price, the CNC emergency exit
  (−10 %) as the backup, entries today only. A pattern that does not run PAPER is removed at once.
- **Shown:** the row's 🎫 state, the limits line ("aaj 1/3 · khule 1/5 · risk ₹985/₹5,000"), one
  alert; passing ✅ / 🚀 alerts say the ticket is ready. The ledger is in the DB (`boxwatch.tickets`).
- **Browser check** (Chromium on the tests' fake Kite, made-up minutes, desktop 1440 + phone 375):
  SYN15's 🚀 ✅ shows the ticket; ✓ Apply → the simulated fill 52 @ 878.05 → "💼 trade mein"; the
  stock's chart shows the 🎫 pattern (PAPER, net ₹ after costs, entry and SL lines); Positions shows
  the simulated CNC position and its order, and the Kite account (read-only) has no position. No
  console errors. 8 screenshots in chart1 `docs/screens/breakout-b3-*.jpg`; docs
  `docs/breakout-build/README.md` (B3).
- New thresholds are named HYPOTHESIS values in `BR` (`ticketSlackAtr` 0.05, `ticketsDay` 3,
  `ticketsOpen` 5).

### Found: sizing at the worst fill costs R; no broker-side stop on CNC

- Your ₹500 example (D top 500 READY, risk ₹1,000) passes at 503 (cap 504, 104 shares, R 2.66) but
  fails the room gate at 505 (R 2.03): the fill slack and the reprice ticks eat R. Not loosened.
- The app has no broker-side stop for a CNC stock ("broker SL: OFF"): if the server stops, nothing
  exits the position. No matter in PAPER; needed before any LIVE (your decision, not now).

### Still open

- B4 (🤖 PAPER auto entry with the same server function, partial booking, trailing SL, the journal
  net of costs, day / week max loss ₹). 💼 position seats come with it.
- Your check of B1–B3 on your own chart1 (Kite login, TRADING map on, 🚀 lists Chalu, ✓ Apply PAPER).
- G8 (NIFTY 50's own trend as a gate) needs NIFTY's daily data: later.

## 2026-12-16 — B2: the watch's 15m stages, alerts, ✅ Entry Ready and 🤖 Auto seats (built, behind settings)

**B2 is built. A watched stock now shows its zones of the day and the stage of each, from closed
15m candles: 📍 coming (said before the price gets there) → 👆 touched (never a BUY on a touch) →
↩ a 15m turn up from the zone → ✅ Entry Ready on a 15m close above that candle's high within 3
candles; ❌ cancel on a 15m close under the zone, 🔁 one reclaim, ⛔ no more entries there today;
🟡 a box top from below → 🚀 on a 15m close above it. Every event is one alert a day (app +
Telegram, "sirf alert, koi order nahi"). The ✅ Entry Ready list now fills from the watch. 🤖 Auto
seats (a new setting, ✓ Apply) fill the empty watch seats from the 🚀 lists in your order, only
with setups that pass every gate. Settings off = the app exactly as before. No order anywhere.**

chart1, new branch `claude/breakout-b2` (commit `2db0fd7`), on top of `claude/breakout-b1` (`cc187d2`):

```
tests/acceptance/breakout-watch.test.ts            18 passed (new)
tests/acceptance/breakout-seats.test.ts             5 passed (new)
tests/integration/boxwatch-breakout-watch.test.ts   1 passed (new)
tests/integration/boxwatch-auto-seats.test.ts       3 passed (new)
tests/acceptance/breakout-scan.test.ts             20 passed (B1: 19)
tests/web/box-breakout-lists.test.ts                8 passed (B1: 6)
pnpm typecheck                                      green
pnpm test                                           2623 passed · 2 failed · 1 skipped   (186 files, 25.2 min)
```

- The 2 failures are the known stock-delivery NRML tests (they failed before B1 too).
- **Stage machine** (`apps/server/src/boxwatch/breakout-watch.ts`, pure): reads today's closed 5m
  and 15m candles again at every close (nothing kept between reads); a candle that has not closed
  yet throws. Entry = the confirming 15m close; SL = level − 0.25 ATR or the low since the touch
  − 0.1 ATR, whichever is lower. Every ✅ / 🚀 is priced again through B1's gates, and outside
  09:30–15:00 IST it is ✕ (no new entry then). A level that failed on a Daily close starts the day
  cancelled. Every new threshold a named HYPOTHESIS in `BR`.
- **Alerts:** each event once a day per zone (a reclaim's ✅ is its own), sent only in the session
  and only while fresh (20 min); a ✕ ✅ is sent too, with its reason ("— trade nahi").
- **🤖 Auto seats** (setting `autoSeats`: 0 = off, max 1–10, only with the 🚀 lists): chosen once
  in the morning when the day's lists are made, or with "Abhi bharo"; ⭐ Double → PWH → W top →
  D top → PDH → 🟡 Breakout Coming → 🟢 Fresh, only setups that pass every gate, each stock once,
  the bigger R first. Your 📌 are never moved; 📌 on a 🤖 row makes it yours; an 11th stock takes
  the lowest 🤖 seat; ✕ on a 🤖 row = not picked again today (even after switching off and on).
  Stored in the DB: a restart keeps the seats.
- **Browser check** (Chromium on the tests' fake Kite with made-up minute candles, 15 made-up
  stocks, desktop 1440 + phone 375): the switch asks ✓ Apply; the watch shows ✅ (SYN08, ✕ room),
  ↩ with the high to beat and by when (SYN01), 🚀 ✅ passing (SYN15); 🤖 rows with 📌 ✕; the ✅
  list "1 / 2 sab gate paas", the passing one first; pin; seats off = only your 📌. No console
  errors. 9 screenshots in chart1 `docs/screens/breakout-b2-*.jpg`; docs
  `docs/breakout-build/README.md`.

### Found: ✅ comes, but most fail the room gate

On 750 made-up days (150 random-walk stocks × 5 made-up days; not a market): 603 👆, 301 ↩,
450 ✅ / 🚀 — 45 of them (10 %) pass every gate. The ✅ zones at the day's end: room 171, risk >
3 % 54, outside 09:30–15:00 17, late 8, cost 1, **pass 26**. The confirmation entry sits above the
zone's top, so the room to the first rok shrinks and R falls under 2.5. The gate is working and was
not loosened; the 🤖 seats pick only passing setups for this reason. B0 will say how many pass on
real stocks.

### Still open

- B3 (a ticket draft from ✅, your ✓ Apply), then B4 (🤖 PAPER). 💼 position seats come with them.
- Your check of B1 + B2 on your own chart1 (Kite login, TRADING map on, 🚀 lists Chalu, 🤖 seats).
- G8 (NIFTY 50's own trend as a gate) needs NIFTY's daily data: later.

## 2026-12-16 — B1: the 🚀 breakout + retest lists in chart1's 📦 scan (built, behind a setting)

**You said: retest first, B0 later, build the working system (B1 → B4) in PAPER, never LIVE.
B1 is built: the 📦 Scan tab now has the eight lists, 🔵 Retest Coming open first, and every
setup shows entry, SL, target, shares, ₹ risk / reward, R, room and the gate it failed. It sits
behind a new setting `breakout` (only with the TRADING map), switched with ✓ Apply. Off, the scan
is exactly as before. Lists only: no watch change, no order.**

chart1, new branch `claude/breakout-b1` (commit `cc187d2`), on top of `claude/mtf-map-t8` (`27d745d`):

```
tests/acceptance/breakout-scan.test.ts        19 passed (new)
tests/integration/boxwatch-breakout.test.ts    2 passed (new)
tests/web/box-breakout-lists.test.ts           6 passed (new)
pnpm typecheck                                 green
pnpm test                                      2593 passed · 2 failed · 1 skipped   (182 files, 22.8 min)
```

- The 2 failures are the known stock-delivery NRML tests (they failed before B1 too).
- **Engine** (`apps/server/src/boxwatch/breakout.ts`, pure): PDH, PWH, broken Daily / Week box
  tops (role reversal), ⭐ Double (two kinds within 0.25 ATR), reclaim, the Daily box top from
  below, fresh breaks, failures. Every threshold a named HYPOTHESIS. A daily candle on or after
  the scan day throws (no look-ahead).
- **Your two examples are tests:** the ₹500 retest and PWH 500 + D top 502 = ⭐ Double, with the
  exact plan.
- **Browser check** (Chromium on the tests' fake Kite, 14 made-up stocks, desktop 1440 + phone
  375): the switch asks ✓ Apply, every list, ₹5,000 risk, lists off = the W / D lists as before.
  12 screenshots in chart1 `docs/screens/breakout-b1-*.jpg`; docs `docs/breakout-build/README.md`.
- **✅ Entry Ready is empty in B1:** it needs the watch's 15m candles (B2).

### Found: the cost gate rejects most retests

Delivery costs ≈ 0.25 % against a retest stop of ≈ 0.35 ATR. At a 2 % Daily ATR that is ≈ 0.36R
of cost, over the 0.25R gate. On 301 made-up random-walk stocks (not a market), 147 land on 🔵
and 1 of their 182 retest setups passes every gate (cost 78, room 79, Week ⬇ 24). The gate is
working (CLAUDE.md #11) and was not loosened. How many pass on real stocks is B0's question; a
wider stop or a different gate is your decision after that.

### Still open

- B2 (the watch's seats, the 15m stage machine, ✅ Entry Ready, alerts), then B3, B4.
- Your check of B1 on your own chart1 (Kite login, TRADING map on, 🚀 lists Chalu).
- G8 (NIFTY 50's own trend as a gate) needs NIFTY's daily data: later.

## 2026-12-16 — the breakout plan: scan → 10 seat watch → trade (plan only, no code)

**You asked for a final plan: scan stocks that sit on a support near the top of their Daily box
(or have just broken out), watch 10 of them (filled automatically, and by you), and take the
trade on the 15m candle with a small stop. It is `CHART1-BREAKOUT-PLAN.md` (Hinglish), for you to
read and ✓ / ✎. Nothing was built.**

- Built on what chart1 already has: the TRADING map's states (`APPROACHING_UPPER`,
  `BREAK_ATTEMPT_UP`, `ACCEPTED_ABOVE`, `BREAKOUT_FAILED`, `REVISIT`), the 📦 scan of ~200 F&O
  stocks at 08:45 with prices every 5 minutes, the 10 stock watch (app + Telegram), the stock
  BUY ticket (CNC, carry, backup stop) and Smart Nazar's 🤖 auto PAPER limits as the pattern.
- The plan: gates G1–G8 with a named reason for every "no"; three lists (support + near the top,
  fresh breakouts, retests); seats 📌 yours / 🤖 auto / 💼 position; two 15m entries (PALAT,
  NIKLA); exits X1–X7; size from the stop; delivery costs as a gate.
- **Measurement first (B0):** the daily form of the rules on ~200 F&O stocks × 3+ years, written
  down before the run, net of costs, against random days. The data lives on your machine (the
  scan's `daily.json` with the map on), not in this cloud machine. Survivorship bias noted.
- LIVE stays out of the plan; 🤖 PAPER only if B0 passes.

### Still open

- Your read of the plan and its 8 decisions (F1–F8), then "B0 shuru kar do".
- Where B0 runs: on your machine, or the data file on a new branch for a cloud session.

## 2026-12-16 — T8: the map's levels measured net of costs — the gate fails

**You said "haan dost T8 shuru kar do". T8 measures whether the TRADING map's ladder (seedhi) earns
a place in a setup, net of costs, on 160 sessions of real NIFTY 50 + NIFTY BANK 1m candles. It
does not: no row passes chart1's gate. So, as the plan's §7 says, the map stays a tool to look at
and to alert on, and goes into no setup. The setting `naksha` stays off (its default). No app
code changed: T8 is a dev tool, its tests and its report.**

chart1, new branch `claude/mtf-map-t8` (commit `27d745d`), on top of `claude/mtf-map-t7` (`4589cbe`):

```
tests/acceptance/mtfmap-naap.test.ts   14 passed (new)
pnpm typecheck                         green
pnpm test                              2566 passed · 2 failed · 1 skipped   (179 files, 20.3 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`), the same as on T2–T7 and the deployed line.
  - 14 passes more than on T7 (2552): exactly the 14 tests of the one new file.
  - The suite ran on the commit's tree, all but the README's last lines and the chart,
    written while it ran.
- **The rules were written down before the first run** (the head of
  `tests/fixtures/mtfmap-naap.ts`) and not changed after seeing a result. A second full run
  gave the same numbers.
- **Data.** Your soch-replay 1m history (`hist-BANK.json`, `hist-NIFTY.json` on chart1's
  `local-snapshot` branch: 160 sessions, 2026-03-09 … 2026-10-30) and Kite's daily candles since
  2020 (`daily.json`). Checked: on the 39 days that overlap chart1's recorded Kite candles the
  history is identical; no bad candle; the daily high / low equal the 1m session's.
  - The first 20 sessions only warm up. **Measured: 140 sessions**, halves H1 2026-04-09 …
    07-21 and H2 07-22 … 10-30.
- **The map is read as T7's server reads it:** at each 15m bucket's start, Week / Daily on the
  daily candles before the day, the 15m frame on closed candles only. A fresh map gives the same
  reading as the reused one.
- **Costs** NIFTY 3 / BANK 8 points a round trip; P1's window, gap rule, stop bounds and
  manager v2.

**T8a — the map's lines alone** (Naksha v2's own memory: HELD = PALAT, BROKEN = TOD; the first
event per line per session; T2 = 2R). Net R per trade:

| | n | net R | H1 | H2 | vs random time | vs random levels | gate |
|---|---|---|---|---|---|---|---|
| PALAT (held, trade away) | 268 | −0.17 | −0.12 | −0.21 | −0.21 (edge +0.04) | −0.09 (edge −0.08) | fail |
| TOD (broken, trade the break) | 324 | −0.17 | −0.19 | −0.14 | −0.01 (edge −0.15) | −0.05 (edge −0.11) | fail |

- **A map line behaves like a random line.** Of the first events, 43.6 % are PALAT at the
  map's lines and 42.8 % at random lines (the map's ladder shifted ± 0.5–2 ATR, 8 worlds).
- **Week and Daily lines are rarely touched in a day:** Week 12 PALAT + 6 TOD trades, Daily
  10 + 14, in 140 sessions × 2 symbols. Almost every trade is at a 15m line (246 + 304).
- **CONFLUENCE (◆ big level) does not help either:** PALAT 30 (−0.07), TOD 33 (+0.03), both
  negative in H2.
- So the weights W 3 / D 2 / 15m 1 have no support, and nothing suggests other weights.

**T8b — P1's setups at Naksha v2's doors, own levels vs own + the map's levels** (as T7 on).
n · net R:

| Setup | own levels | + map levels | map-made weak door | map-made strong door | only map |
|---|---|---|---|---|---|
| A0 door cross | 2992 · −0.07 | 3664 · −0.08 | 488 · −0.10 | 238 · −0.03 | 21 · −0.56 |
| A1 box tod | 407 · +0.02 | 539 · −0.01 | 75 · −0.17 | 53 · +0.09 | 6 · −0.19 |
| Auto Pattern | 862 · −0.12 | 1095 · −0.09 | 131 · +0.05 | 104 · +0.09 | 2 · −1.14 |
| A1 + PAT (ON today) | 1269 · −0.08 | 1634 · −0.06 | 206 · −0.03 | 157 · +0.09 | 8 · −0.43 |

No cell passes.

- **The T7 question (a lone 📦 15m edge next to one own level makes a weak door):** mixed —
  worse for A1 (−0.17), a little better for Auto Pattern (+0.05), together −0.03 against
  −0.08 at own doors. Neither a clear help nor a clear harm. The map stays out of setups, so
  the door rule and `MZ_KINDS` stay as they are.

**Outside T8, and bigger: P1's ON setups do not hold on these 140 sessions.**

- A1 +0.02 (H1 −0.02), Auto Pattern −0.12 (H1 −0.20), at own doors, before any map level.
- The tool is right about P1: on P1's own 39-session corpus it gives exactly the numbers of
  P1's last check (`pro-plan-check-2026-10-29.txt`) — every setup's n and net equal (A1 97 ·
  +0.249, Auto Pattern 196 · +0.148, A0 709 · +0.020, A2 57 · −0.090, C 370 · −0.067).
- Split by date inside the 160-session history:

| A1 + Auto Pattern, own doors | n | net R | A1 | Auto Pattern |
|---|---|---|---|---|
| P1's own 39 days (2026-08-28 … 10-26) | 315 | +0.17 | 107 · +0.22 | 208 · +0.14 |
| the other 101 days | 954 | −0.16 | 300 · −0.05 | 654 · −0.21 |

- The edge belonged to that one window. Before Auto PAPER or LIVE these setups need a new
  measurement on forward data. That is your call; I changed nothing in Smart Nazar.

- **Secret scan:** clean.

### Built

- `tests/fixtures/mtfmap-naap.ts`: the pre-registered rules and the pure logic — the history
  checks, the map read per bucket (`readDays`), the lines (= T7's `mtfLevelsOf`), Naksha v2's
  memory per line (`lineEvents`), the random-level worlds, the trade (`lineTrade`, P1's window /
  gap / stop / manager), the zones with and without the map's levels, the door kinds, the gate.
- `scripts/mtfmap-naap.mts`: `--step=read` (the map's levels per bucket, cached, in parts that
  can run side by side), `--step=measure` (T8a, T8b, the split by P1's dates), `--step=p1`
  (the tool against P1's own numbers).
- `tests/acceptance/mtfmap-naap.test.ts` (14 tests): the data; no look-ahead; a fresh map =
  the read; PALAT / TOD on a built day, minute by minute; one event per rung; the random worlds;
  the trade's window, stop bounds, manager and costs; at doors without the map, zones, A0 and
  the trade equal P1's reference, event by event; the door kinds; the gate.
- The report `docs/smart-nazar-build/eval/mtfmap-naap-2026-12-16.txt` (+ `…-p1-check-…`), the
  chart `docs/screens/mtfmap-t8-naap.png`, and the T8 section of `packages/mtf-map/README.md`.

### Found

- **Reading the map is slow on a full history:** ≈ 20 s a session, because the 15m frame is
  built again on its own 500 candles at every bucket, as the server does. The read runs in 4
  parts side by side (≈ 20 min) and is cached; the measurement itself ≈ 7 min.
- The exits of the map's trades: SL 49 %, trail 28 %, T2 17 %, time 6 %; median stop NIFTY
  15.1 / BANK 41.6 points.
- A command of mine wrote a stray 49-byte file `/p1.log` at the root of this cloud machine (a
  shell slip: two background jobs, one without the folder). Deleting it was refused here, so it
  is still there. It is on the cloud machine only, in no repository.

### Still open

- **Decision 1 (yours):** the setting `naksha`: keep it off (the default), or remove the
  switch? I removed nothing.
- **Decision 2 (yours):** P1's ON setups (A1 + Auto Pattern): measure again on forward data
  before Auto PAPER / LIVE.
- **Your check on your own chart** of T6 / T7 (unchanged).
- T9 (delete the old Box naksha) only after your "haan".

## 2026-12-16 — T7: the map's levels in Smart Nazar's Naksha v2, behind its own setting

**You said "haan dost T7 shuru kar do". T7 puts the TRADING map's ladder (seedhi) into chart1's
Smart Nazar: each rung's Week / Daily / 15m edge becomes a level of 📍 Naksha v2 (and so of 🧭
Soch), weighed 3 / 2 / 1, behind a new setting `naksha` that works only with `map` and changes
only on ✓ Apply. The 📦 map card gets 👁 "Nazar yahan" chips: a tap makes a Smart Nazar place
DRAFT at that rung, which you ✓ Apply yourself. With the setting off, Naksha v2, Soch, the scan,
the watch and the card are exactly as before.**

chart1, new branch `claude/mtf-map-t7` (commit `4589cbe`), on top of `claude/mtf-map-t6` (`8e12b5c`):

```
tests/acceptance/snazar-map-mtf.test.ts      8 passed (new)
tests/integration/naksha-levels.test.ts      4 passed (new)
tests/integration/snazar-naksha-map.test.ts  4 passed (new)
tests/web/box-nazar-chips.test.ts            5 passed (new)
Smart Nazar, box and map tests               6 files, 68 passed
pnpm typecheck                               green
pnpm test                                    2552 passed · 2 failed · 1 skipped   (178 files, 21.4 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`), the same as on T2–T6 and the deployed line.
  - 21 passes more than on T6 (2531): exactly the 21 new tests in 4 new files.
  - The suite ran on the commit's tree, all but the README's T7 section, written while it
    ran.
- **Setting off = Naksha v2 unchanged, proved three ways.**
  - A stream with no map source and one with an empty source give the same view and the same
    zones at every close of two fixture days, and on a third the same whole stream (PRO +
    Soch: ideas, events, map, plans, plan log, soch).
  - PRO off: the source is never asked.
  - On the real server: the map alone does not touch Smart Nazar; on → off gives the same
    Naksha v2 as never on.
- **Setting on: the map's levels, no look-ahead.** At each 15m bucket's start the map is read
  on what had closed by then (Week / Daily on the days before, 15m on closed candles only); a
  forming candle, a GAP candle or the day's own daily change nothing. Six buckets equal a
  fresh map's reading.
- **Browser check (Playwright, this cloud machine):** the whole app on the tests' fake Kite,
  serving TRADING's golden SYNTHETIC set as "NIFTY BANK" (not a market), Smart Nazar PRO +
  Soch on. Desktop 1440 and phone 375:
  - the 📦 card's second row "📍 Smart Nazar: [Apne levels] [+ TRADING levels]"; the switch
    asks ✓ Apply;
  - Naksha v2's doors, the chart's door tags and the Soch lines then name "📦 Week / Daily /
    15m box"; back on "Apne levels" they are gone;
  - the 👁 chips (2 roks, 2 supports) and a tap's draft sheet (band, Resistance, note
    "📦 D + 15m seedhi · ◆ bada level", ✓ Apply / ✕ Draft) — the draft was then discarded;
  - map off with the levels on: the ask says the levels go too, and the server drops both;
  - a History Replay of 2026-12-09: Naksha v2 with the map's levels there too.
  - 15 screenshots in chart1's `docs/screens/mtfmap-t7-*.jpg`.
- **Secret scan:** clean.

### Built

- `packages/chart-authoring`: new level kinds `MAPW` / `MAPD` / `MAP15` (weights 3 / 2 / 1,
  words "📦 Week / Daily / 15m box") at the end of Naksha v2's kinds; an optional map source
  (`SnzMtfSource.levelsAt(bucket)`) through `SnazarStream` → `SnzMapBook`. Absent = as before.
- Server:
  - `boxwatch/naksha-levels.ts`: the map read at a bucket's start → one level per frame per
    rung (its edge nearest the price), memoised per bucket; `warm` reads the day's buckets
    ahead with a breath between each.
  - Box watch: the setting `naksha` (400 without `map`; map off drops it), `nakshaLevels` (deep
    daily as the chart's map, 15m history asked once a day, shared with T6), and a tell when
    it switches.
  - Smart Nazar: `useBoxMap` — streams rebuilt when the setting switches (PRO only) and on a
    new day; with the setting off, `rebuild` has no new `await`.
- Web: the switch's second row (`BoxMapSwitch.tsx`), the 👁 chips (`BoxNakshaChip.tsx`), and
  `placeFromRung` / `rungPlace` (`snazar/actions.ts`, `snazar/rung-place.ts`).
- `scripts/mtfmap-audit-server.mts`: control `POST /snazar`, `POST /naksha`, `GET /naksha`.

### Found

- **A 📦 level can make a weak door.** Naksha v2's door rule is unchanged (strength ≥ 4 or ≥ 2
  kinds), so a 📦 15m edge (weight 1) next to one lone own level of another kind is a door. In
  the replay the ⬆ door became "IB low + 📦 15m box" (strength 2). For T8 to measure; an
  option is to keep 📦 kinds out of the kinds count.
- **Reading a bucket costs 100–250 ms** (the 15m frame's frontier runs again over the live
  bars, ~4 ms a bar). A rebuild asks all of the day's buckets, so they are read ahead with a
  breath between each; live, one read per new 15m bucket.
- The screenshots' "data ruka" / "feed STALE" lines come from the test server's fake feed, not
  from T7 (they are there with the setting off too).

### Still open

- **Your check on your own chart** (📦 card → "TRADING map" ✓ Apply → "+ TRADING levels"
  ✓ Apply, with Smart Nazar PRO on).
- The weights 3 / 2 / 1 are a hypothesis: T8 measures them, with the weak-door question.
- Flattrade 15m history: no answer, so the default stays (no extra fetch).
- `MZ_KINDS` unchanged: a door made only of 📦 levels is LEVEL in Soch, not MAZBOOT.

## 2026-12-15 — T6: TRADING's map on chart1's chart, behind the same setting

**You said "haan dost T6 shuru kar do". T6 puts TRADING's map on chart1's chart: the Week /
Daily / 15m boxes, the ladder (seedhi) and the freeze line, the 📦 card, and a switch for the
setting `map` that changes only on ✓ Apply. With the setting off, the chart, the card and the
scan are exactly as before. On, the chart shows only the new map — never both.**

chart1, new branch `claude/mtf-map-t6` (commit `8e12b5c`), on top of `claude/mtf-map-t5` (`daa7694`):

```
tests/web/box-map.test.ts                  15 passed (new)
tests/integration/boxmap-chart.test.ts      3 passed (new)
map, scan, watch and chart-label tests     22 files, 884 passed
pnpm typecheck                             green
pnpm test                                  2531 passed · 2 failed · 1 skipped   (174 files, 19.5 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`), the same as on T2–T5 and the deployed line.
  - 22 passes more than on T5 (2509): the 18 new tests in 2 new files, and the 4 tests of
    `pwa.test.ts`, which run only when the web is built (it was, for the browser check) —
    hence 4 fewer skipped.
  - The suite ran on the commit's tree, all but the README's T6 section, written while it
    ran.
- **Setting off = today's page.** The chart draws the Box naksha from the same code as
  before; the only new call is one cheap GET answered `{on: false}`. The old box tests pass
  unchanged. Setting off clears the server's chart maps.
- **Setting on: the server's map equals the package's.** The integration test reads the map
  through the real server (fake Kite) and compares it with `read` + `buildCard` on the same
  candles, live and in a History Replay. The Week frame gets the same deep daily as the scan
  (1200 days, broker, asked once); a History Replay gets the real index's deep daily, cut
  before the replay day. The synthetic replay uses its own daily and names the frames that
  are short of history.
- **Browser check (Playwright, this cloud machine):** the whole app on the tests' fake Kite,
  serving TRADING's golden SYNTHETIC set as "NIFTY BANK" (not a market). Desktop 1440 and
  phone 375:
  - setting off: the Box naksha as before, the switch in the card;
  - the switch asks ✓ Apply; Week / Daily come at once, 15m after its history (~4 s), with
    the note "15m ki purani candles aa rahi hain" until then;
  - 15m, 5m and daily charts; the History Replay of 2026-12-09; back to the Box naksha.
  - 13 screenshots in chart1's `docs/screens/mtfmap-t6-*.jpg`.
- **Secret scan:** clean.

### Built

- Server: `GET /api/boxscan/map?source=KITE|REPLAY&key=` (`boxwatch/chart-map.ts`): the open
  chart's W / D / 15m frames, card, ladder, nesting and 15m SIDE. Cached until a new closed
  5m / 15m candle, new daily or the end of loading. A short 15m history (under 6 sessions)
  asks Kite once for 15 sessions; meanwhile `loading: true` and the page asks again in 4 s.
- Web:
  - `mtfMapMarks` / `boxChartMarks` (`naksha/box.ts`): what to draw; one map at a time.
  - `drawMtfMap` (`chart/controller.ts`): Week / Daily as bands from where they began to the
    right edge; every 15m box at its real width (now: filled, before: dashed); the freeze
    line; the 3 nearest rungs on each side, ◆ where frames meet.
  - Tags at the LEFT edge, so the newest candles stay clear. They stay below the legend and
    the chip row (measured, also on a phone where the row has no box), above a phone's
    + CE / + PE and the chart library's logo; the freeze tag above the replay bar. A level
    hidden under them gets its line only.
  - The card (`BoxNakshaChip.tsx`): jod, 15m SIDE, ◆ Bada level, nesting, then each frame's
    Box / Abhi / Aayi / Ja rahi / Rok / Support / Agar / Galat / Kachcha / 👁 Watch / Map.
  - The switch (`BoxMapSwitch.tsx`) in the 📦 card and the 📦 Scan tab; the scan's
    "Naksha ban raha…" phase.
  - New optional label fields `minTop` / `maxBottom` in the chart overlay (absent = as
    before).
- `scripts/mtfmap-audit-server.mts` (launch config `mtfmap-audit`): the browser check's
  server, with a tick every second.

### Found

- **The first map came before the 15m history.** The history load is fire-and-forget, so the
  first answer showed 15m as "history kam" for ~20 s. Now the map says it is loading, and the
  page asks again.
- **The screenshots found five layout faults, all fixed and re-shot:**
  - tags at the right edge covered the newest candles → moved to the left;
  - tags hid under the legend and the chip row: a fixed offset was not enough, and tags
    moved apart went up under it; on a phone the row has no box, so its measure said 0 →
    measured button by button, and a moved tag only goes down;
  - a 15m box starting at the left edge put its tag on the level tags → it joins their stack;
  - the freeze tag hid under the replay bar → lifted above it;
  - a level tag sat on the chart library's logo → kept above it.
- **On the daily chart the 15m boxes and levels were clutter** (inside one candle) → not drawn
  there; the card keeps them.

### Risks / pending

- **Your verify on your own chart.** Everything above is on synthetic data and a fake Kite.
- **Flattrade's 15m history (decision still yours).** No answer came, so the default stays:
  no extra 15m history on Flattrade. There the chart's 15m map can stay "history kam".
- **👁 Nazar chips and Soch Naksha levels: not built** (plan §8 #5, "abhi nahi; T6 ke baad
  poochhunga").
- The scan in the browser check is empty: the fake broker has no stock list. The scan itself
  was checked in T5's tests.

### Your ✓ needed (T6 choices)

- Tags at the left edge; Week / Daily as bands to the right edge; 15m boxes at their width,
  only the box of now tagged.
- The 3 nearest rungs on each side; ◆ Bada level bold and dashed.
- No 15m on a daily or weekly chart.
- The map is made on the server (one implementation; no decimal.js work in the browser).

### Next

- Your verify: 📦 card or 📦 Scan tab → "TRADING map" → ✓ Apply. Then the §8 #5 question
  (👁 chips, Soch Naksha levels), and T7 on your word.

## 2026-12-15 — T5: the box scan and the 10 stock watch on the new map, behind a setting

**You said "haan dost T5 shuru kar do". T5 lets chart1's server run its 📦 box scan and
10 stock watch on TRADING's map, behind a new setting `map`. Without the setting nothing
changes: it is the old Box naksha, exactly.**

chart1, new branch `claude/mtf-map-t5`, on top of `claude/mtf-map-t4` (commit `daa7694`):

```
packages/mtf-map            784 passed (773 from T4 + 11 box scan)
boxwatch + box-naksha       2 new (setting on / off) + 3 + 6 unchanged, all green
pnpm typecheck              green
pnpm test                   2509 passed · 2 failed · 5 skipped   (172 files, 20.1 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`), the same as on T2, T3, T4 and the deployed line.
  - The 13 passes more than on T4 (2496) are exactly the new tests: 11 in
    `boxscan.test.ts` and 2 in `boxwatch-map.test.ts`, in 2 new files.
  - The suite ran on the tree of `daa7694`, all but a README section and a reflowed code
    comment, both written while it ran.
- **Setting off = today's output, exactly.**
  - The existing box tests (`boxwatch.test.ts`, 3; `box-naksha.test.ts`, 6) pass unchanged.
  - The new server test switches off → on → off: the rows of the second "off" equal the
    first, and no daily candle is asked again. "Off" still asks 400 days, as before.
- **Setting on: the map's lists, levels and alerts, on the real server (fake Kite).**
  - Every row equals what `@algo/mtf-map` gives for the same candles. The daily candles
    are read once from 1200 days back and kept up to 850 bars.
  - A watched stock gets the map's levels and a 15m arrow, with 15 sessions of history.
  - A 5m candle at a support sends one PAR alert that names the 15m SIDE. The next candle in
    the same zone sends nothing.
  - Switched on with no session: no row and no fetch. The next session reads deep.
- **Your rules, tested on the new map** (`boxscan.test.ts`, 12 seeded stocks):
  - W1–W5 and D1–D4 are recomputed from the bars on every row, and every stock off a list
    fails at least one of them.
  - Nothing reads ahead: later bars change nothing, and a watch reads nothing after `now`.
  - A1–A5 fire at their conditions. No text names a trade.
- **The card still matches.** The card was split into a price-free part (made once a day)
  and its pricing (every round). All 2040 cards of the earlier dump are the same, byte for
  byte.
- **Secret scan:** clean.

### Built

- `packages/mtf-map/src/boxscan.ts`:
  - `scanBase`: a stock's Week + Daily card for the day, made at 08:45 from the days before.
  - `scanRow`: W1–W5, D1–D4 and ★ at a quote.
  - `mapDayLevels`: the Daily card's 2 supports and 2 roks at the day before's close.
  - `watchMap` / `watchView`: the full W / D / 15m reading at every close.
  - `mapWatchEvents`: A1–A5, with the 15m SIDE in every text.
  - Rows and alerts keep the Box naksha's shapes, so the server and the page take them as
    they are.
- `MtfMap` option `reuse`: a watch's new map takes over the last map's frames where the
  candles are the same. A 5m close reads in ~6 ms instead of rebuilding.
- Server (`apps/server/src/boxwatch`):
  - Setting `map` in the settings API and the saved settings.
  - Deep daily candles; 15 sessions of 1m for a watched stock.
  - Scan phase `naksha`.
  - On a switch: the rows are cleared, the scan runs again if a session is on, and the
    watch is read again.

### Found

- **A memory leak, fixed before commit.** A function made inside `prepareCard` kept the whole
  map alive with each stock's card: 786 KB a stock, ~150 MB for 200 stocks.
  - It is now 72 KB a stock (~14 MB for 200).
  - A test checks that a card keeps no map alive. Put the old code back and the test fails.
- **Speed (TS, this cloud machine, 850 daily bars):**

  | What | Speed |
  |---|---|
  | One stock's W + D card | ~430 ms (200 stocks ≈ 86 s CPU, once a day at 08:45, a pause after each stock) |
  | A price round | ~1.7 ms a stock (200 ≈ 0.33 s) |
  | Watch, first read | ~0.84 s |
  | Watch, at a 15m close | ~130 ms on average, ~360 ms at most |
  | Watch, at a 5m close | ~6 ms |

  TS is slower than Python: a profile puts ~78% of the CPU in decimal.js. But the scan is made
  once a day, before the open. A second run on the idle machine after the suite gave the same
  within noise: 434 ms, 1.84 ms, 0.82 s, 121 ms (at most 316 ms), 5 ms.
- **Watch history is 15 sessions, not ~22.** Kite's `ensureHistory` gives at most 15, so the
  15m map's canvas is at most 14 sessions. The frame allows 4–20.

### Risks / pending

- **Flattrade as the live broker (untested):**
  - The 1200-day daily read has not been tried on it.
  - Its watch gets only the warm-up (3 sessions by default, `KITE_WARMUP_SESSIONS`), because
    `ensureHistory` is Kite only. The 15m map needs the 5 sessions before today, so there it
    stays "history kam": no A2 LAUTI, and SIDE says no map.
- **A login during market hours** runs the first scan then: ~86 s of CPU in pieces of ~0.4 s
  a stock, between ticks.
- **A split or bonus inside the last 15 sessions** is not adjusted in the 15m history. The
  daily candles are adjusted, as the Box naksha's are.
- **The page has no switch for the setting yet (T6).** Until then it is set through the
  API. While the map is made, the page calls the phase "candles".
- **Browser check: n/a.** T5 has no UI.

### Your ✓ needed (T5 choices, numbers from seekh/12, HYPOTHESIS)

- W1 support: the highest Week level at or under last week's close, at most 0.25 Week ATR
  over the price ("Bada level W + D" when a Daily edge is in the rung).
- W5 rok: the first Week level over the price, clear of the support; a Week swing high when
  the map has none.
- D list from the Daily card: ⬆ and not galat; the first Rok ⬆; the card's galat line.
- Day levels: the Daily card at the day before's close, 2 + 2, fixed all day.
- Alerts: zone ± 0.1 Daily ATR. A2 needs 15m ⬆ and Daily or Week ⬆.

### Next

- T6, on your word: the web. A switch for the setting, the W / D / 15m boxes and the
  ladder on the chart, and the card.

## 2026-12-15 — T4: the three frames, the reading, the scan and the card in chart1

**You said "haan dost T4 shuru kar do". T4 brings the multi-timeframe part of the map into
chart1: the bars, the frame, the reader, a scan reading without 15m bars, and your
Hinglish card on the new boxes, with the shabd test.**

TRADING (commit `f5a25f1`):

```
72 passed   (tests/test_mtfmap_golden.py 30 + tests/test_mtfmap.py 42)
```

chart1, new branch `claude/mtf-map-t4`, on top of `claude/mtf-map-t3` (commit `3e31954`):

```
packages/mtf-map   773 passed (231 from T2–T3, 224 reading parity, 43 frame, 233 card, 42 number format)
pnpm typecheck     green
pnpm test          2496 passed · 2 failed · 5 skipped   (170 files, 18.3 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`), the same as on T2, T3 and the deployed line.
  - The 542 passes more than on T3 (1954) are exactly the new tests: 224 + 43 + 233 in
    3 new files, and 42 in the number test.
  - The suite ran on the tree of `3e31954`, before the commit.
- **Every reading and every scan matches Python, line for line.**
  - All 120 readings (60 per golden file) and all 96 scans: every frame's view, lookback,
    boxes, the ladder, nesting, SIDE and every text line.
  - The data cut off at a reading's `now` gives the same reading; a scan from the days
    before the scan date gives the same scan.
- **The card keeps your rules on every reading and scan.**
  - V1–V6 hold on all 216 cards: in or out of the box by the frame's own close (± 0.1 ATR),
    the heading, the galat line and its ↔, kachcha only while the own close is inside,
    the watch distance, rok above and support below the price, levels only from the
    frame's own and bigger timeframes, "Bada level" only where two frames meet.
  - No card line names a trade.
- **11 deliberate bugs in the card, all caught.** One (the Daily reading the 15m closes of
  its own last day again) was caught only by the 5m test at first; it now has its own test.
- **Secret scan:** clean.

### Built

- **TRADING: a scan reading** (`read_scan(mtf, now, quote)`, commit `f5a25f1`).
  - chart1's scan has daily bars and a live quote, but no 15m bars, and `read()` cannot run
    without them.
  - `read_scan` reads W and D against the quote: daily ATR20, rung width
    `scan_confluence_tol_atr` (new, HYPOTHESIS 0.1) × that ATR, nesting D in W,
    15m SIDE `NO_MAP`.
  - With the last 15m close as its quote, a scan's W and D views are the full reading's.
- **TRADING: golden format 4.** Every reading in full, plus a scans block: 08:45 IST on each
  reading day, with the last daily close, that ± one daily ATR, and the current daily box's
  edges as quotes. Everything else is format 3's, value for value.
- **T4, in chart1:** `packages/mtf-map`.
  - `src/bars.ts`, `src/params.ts`, `src/frame.ts`, `src/reader.ts` port
    `src/mtfmap/bars.py`, `params.py`, `frame.py` and `reader.py`, scan included.
  - `src/num.ts` gains `pyFormat`, Python's float `format` (`,.1f`, `+`, width, align), so
    the reader's lines match Python character for character.
  - `src/card.ts` is new: the khaane of your `seekh/11` §5 for every frame, filled from the
    map: Box (andar / toota, % waqt), Abhi, Aayi, Ja rahi, Rok ⬆ / Support ⬇ (2-2),
    Agar–to, Galat, Kachcha, Watch, and the map's own two-close toot. Then the jod of §6.
    Its wording follows production's `box-naksha.ts`.
  - Every card line goes through the shabd check: BUY / SELL / ENTRY / TARGET / STOP /
    SIZE / LONG / SHORT / EXIT and the forms of kharido / becho. One of them and the card
    is not built.
  - `test/reading-parity.test.ts`, `test/frame.test.ts` (TRADING's `test_mtfmap.py` rules)
    and `test/card.test.ts`.

### Found

- **The golden market never gives the Daily or the Week a kachcha or galat close** in its
  last sessions (0 in the last 100 15m closes). The card test makes those bars itself:
  a 15m close past the Daily's line, a daily close past the Week's, a 5m close past the
  15m's.
- **A read at a new moment costs about 0.45 s** on the synthetic market (the 15m frame is
  rebuilt); a card on top of it costs 20–40 ms; a scan is 3–80 ms. Fine for a 15m chart and
  for a scan. Not yet tuned.
- **The Daily's heading follows the live price.** "Ja rahi" compares the price (the last 15m
  close) with the last swing, as production's card does. So when the price itself goes past
  the swing, the heading turns; the galat line fires when a smaller close crossed the line
  and the price came back, or when the line is a box edge.

### Your ✓ needed (card choices, all in `CARD_PARAMS`, HYPOTHESIS)

- % waqt = the share of the frame's closes inside the box.
- Levels within the ladder's rung width (0.5 × 15m ATR; 0.1 × daily ATR in a scan) are one
  level, in place of production's 0.15 ATR; swings still join within 0.15 ATR.
- Toota on one own close beyond the box ± 0.1 ATR (your V2 / V3), beside the map's
  two-close toot, which the card names separately.
- Rok / support from the whole ladder, limited to the frame's own and bigger timeframes.
- "Bada level" = any rung with edges from two or more frames.
- The card's price is the reading's price; 5m candles are optional.
- The Hinglish words for the map's statuses are mine.

### Next

- T5, on your word: the server (W / D list, ★, watch, A1–A5 on the new map), behind a
  setting, on the production line `claude/box-scan-ft` (plan §8 #4).

## 2026-12-14 — T3: the live frontier and the interpreter in chart1

**You said "haan dost T3 shuru kar do". T3 brings the live part of the map into chart1:
the frontier (without the micro observer) and the core of the interpreter.**

TRADING:

```
62 passed   (tests/test_mtfmap_golden.py + tests/test_mtfmap.py)
```

chart1, new branch `claude/mtf-map-t3`, on top of `claude/mtf-map-t2` (commits `619c511`, `0d80abb`):

```
packages/mtf-map   231 passed (63 from T2, 152 live parity, 8 frontier rules, 8 interpreter rules)
pnpm typecheck     green
pnpm test          1954 passed · 2 failed · 5 skipped   (167 files, 16.4 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`), the same as on T2 and on the deployed line.
  - The 168 passes more than on T2 (1786) are the new tests (152 + 8 + 8), in 3 new files.
  - The full suite ran on `619c511`. `0d80abb` only rewords a comment and the README;
    the package tests and the typecheck ran again on it.
- **Every live candle matches.**
  - All 28 live runs (1,238 candles) give the same frontier reading and the same
    interpreter state on every candle.
  - At the end of each run, the finalised, current and left nodes and the pool match.
  - Every READY frame of all 120 readings (240 frames), rebuilt on its own prefix,
    gives the reading's state and its last break.
- **22 deliberate bugs, all caught.**
  - The golden parity alone caught 14.
  - The other 8 sit where the golden data never goes: exact ties, a close exactly on an
    edge, two proposals qualifying at once, a node joining the pool on its own last
    candle.
  - Each of those now has a test with Python's answer. Re-run against every package
    test, all 8 are now caught.
- **Secret scan:** clean.

### Built

- **Golden format 3** (`tools/mtfmap_golden.py`).
  - For every frozen map, the live run on it: the frontier over the longest live window
    any reading puts on it.
  - Each candle's frontier reading (without the micro view) and interpreter state.
  - The finalised, current and left nodes and the pool at the end.
  - Without `live`, the file is format 2 byte for byte (the test checks it).
  - 3 new tests:
    - every live run rebuilds from its own bars;
    - the live runs are exactly the ones the readings stand on;
    - a frame reads its state off its own step of the run.
- **T3, in chart1:** `packages/mtf-map`.
  - `src/frontier.ts` ports `src/boxes/frontier.py` without the micro observer, the two
    event logs and the text trace.
  - `src/interpreter.ts` ports the core of `src/livemap/interpreter.py`. The references,
    zones, space, anchors, route and corridor stay out; the reader builds its own ladder
    (T4).
  - `test/live-parity.test.ts`: every live run, candle for candle, and every READY frame
    of every reading.
  - `test/frontier.test.ts` and `test/interpreter.test.ts`: the rules the goldens never
    reach, checked against values Python printed.

### Found

- **The frontier is causal; the interpreter's pool is not.**
  - A run over a prefix gives the same readings as a longer run.
  - `pool_at(i)` keeps nodes with `end <= i`, but a node is finalised after its `end`.
    So a longer run can show a node at an index where the frame's own run had none.
  - The frame always runs on its own prefix, so no output is wrong. The TS test does the
    same.
- **`TRENDING_MOVE` and `PULLBACK` never happen.** While price travels (no box), the
  reading's arrival direction is empty, so the market state is `TRANSITION`. The port
  copies this; it does not fix it.
- **Where the goldens never go.**
  - No live step stands in a box that has a parent.
  - No candle has a range and a cluster qualifying at once, in any live run of either
    golden input, even run to the end of the file. A probe of the recorded NIFTY 50
    minutes found one after about 1,600 live candles; the TS test uses that candle.
- **A wrong note in the T2 commit.** It said the event logs and the snapshot diff would
  come with T3. They do not: the frame and the reader read none of them, and the plan
  already kept the diff out.

### Next

- T4, on your word: bars, frame, reader and the card's lines, in TypeScript.
- The §8 defaults in the plan still hold.

## 2026-12-14 — T0, plan v4, and T2: TRADING's box engine in chart1

**Your other session passed on your voice note: the laptop had pushed the chart1 work, so
start the next step. That meant T0 (read the local chart1), plan v4, then T2: the box
engine in TypeScript, inside chart1.**

TRADING:

```
59 passed   (tests/test_mtfmap_golden.py + tests/test_mtfmap.py)
```

chart1, new branch `claude/mtf-map-t2` (commit `c687f89`):

```
packages/mtf-map   63 passed (28 snapshots + 4 file checks, 26 number rules, 5 candle rules)
pnpm typecheck     green
pnpm test          1786 passed · 2 failed · 5 skipped   (164 files, 18.9 min)
```

- **chart1's full suite: nothing new fails.**
  - The 2 failures are the known stock-delivery NRML tests (`stock-delivery.test.ts:557`
    and `:622`). They fail the same way on the deployed line's own run (`claude/box-scan-ft`,
    `73e0d7e`): 1723 passed · 2 failed · 5 skipped.
  - The 63 extra passes are the new package.
- **All 28 frozen maps in the two golden files rebuild bit for bit in TypeScript.** Every
  node, price, parent, role, rotation and relation is the same, and so is every float,
  down to the last bit.
- **Secret scan:** clean.

### Built

- **T0.** I read the laptop's snapshot (`local-snapshot`, `aa9bb13`) and compared it with
  the deployed line, `claude/box-scan-ft` (`73e0d7e`).
- **Plan v4** (`CHART1-MAP-PORT-PLAN.md`).
  - The rules are now yours, from chart1's `seekh/11` and `seekh/12`. My v3 rules A–G
    are dropped.
  - §2 maps each of your rules onto the new map.
  - §8 lists 6 decisions, each with a default.
- **Golden format 2** (`tools/mtfmap_golden.py`).
  - The file now also holds each frozen map once (`snapshots`), and how its floats were
    added (`float_sum`).
  - The readings are byte-identical to format 1.
  - 4 new tests:
    - every snapshot rebuilds from its own canvas;
    - the snapshots are exactly the ones the readings stand on;
    - no NaN or infinity is written;
    - the file says how its floats were added.
- **T2, in chart1:** `packages/mtf-map`, a new package. The only existing file that
  changes is `pnpm-lock.yaml`, by one entry.
  - It ports `adaptive`, `structure`, `hierarchy` and `snapshot` (core).
  - `src/num.ts` copies Python's number rules:
    - 28-digit half-even decimals, in a private decimal.js clone (chart1's global one is
      40-digit HALF_UP);
    - Python 3.12's Neumaier float `sum()`;
    - `min` / `max` keeping the first of equals;
    - half-even `,.0f`.
  - Nothing in chart1 uses it yet. It gets wired in at T5, behind a setting.

### Found

- **Each number rule matters.** Breaking a rule makes snapshot tests fail:

  | Broken rule | Snapshot tests that fail |
  |---|---|
  | plain float sum | 24 |
  | 40 digits | 6 |
  | no session split | 24 |

- **The goldens alone did not catch three rules:**
  - a HALF_UP tie;
  - `toFixed` rounding a tie up;
  - min-by keeping the last of equals.

  `test/num.test.ts` now pins all three with values Python printed. Breaking them fails
  2, 3 and 1 tests.
- **A golden made on Python 3.11 would differ in the last bit of its float sums.** The
  file now says how it added them, and the TypeScript test refuses any other way.

### Next

- T3: the live frontier and the interpreter (core), checked against every reading.
- Your answers to plan §8: 6 decisions. Each default holds until you say otherwise.

## 2026-12-14 — T1: the map's golden file, for the chart1 port

**You asked for step T1 of `CHART1-MAP-PORT-PLAN.md`: a tool that writes down the map's
output, so chart1's TypeScript copy can be checked against it.**

```
1069 passed · 23 failed · 1 skipped · 203 errors
```

- **The failed and errored tests are the same 226 as before.** They come from data files
  and modules missing in this checkout.
- **21 new tests** in `tests/test_mtfmap_golden.py`.
- **ruff:** no finding under the classic rule set (`E4,E7,E9,F`).
- **Secret scan:** clean.

### Built

- `tools/mtfmap_golden.py`. Candles go in: the synthetic market, a chart1 recording, or
  a candles JSON. The golden JSON comes out, into `reports/golden/` (gitignored).
  - It holds everything the map decides at each moment: boxes, breaks, states, the
    ladder, the reader's lines.
  - It also holds the input candles, the params, the ported modules' constants and the
    decimal context, so the TypeScript copy needs nothing else.
  - `--lean-check` rebuilds every reading with micro, route and corridor switched off.
- `MTF-MAP.md` §9, and T1 marked done in the plan.

### Found

- **Switching off what the port leaves out changes nothing.**
  - Synthetic market: 0 of 60 readings differ.
  - chart1's recorded Bank Nifty minutes: 0 of 60 readings differ.
  - All three were really called (318, 26 and 60 times over 8 readings), so the check
    is not empty.
- **chart1's recording has only 39 sessions.** The 15m frame is READY. The daily and
  weekly frames are INSUFFICIENT_HISTORY.
- The map itself is unchanged. Nothing here measures a market.

### Next

- A golden with all three frames READY on real data needs real daily bars, from chart1's
  daily cache.
- T0: read the local chart1, including its uncommitted work. Then T2, the box engine in
  TypeScript, checked against these files.

## 2026-12-13 — the multi-timeframe box map (observation only)

**You asked for weekly, daily and 15m boxes on one chart. Each frame should build its
boxes from where they start, freeze them, and move in its own time. Each should also have
limits on how far back it looks, so it can see the market's flow.**

```
1048 passed · 23 failed · 1 skipped · 203 errors
```

- **The failed and errored tests are the same 226 as on the untouched checkout.** They
  come from data files and modules missing in this checkout.
- **42 new tests:**
  - `test_mtfmap` 34
  - `test_session_gap` 5
  - `test_frontier` 2
  - `test_livemap_quarantine` 1
- **ruff:** no new finding under the classic rule set (`E4,E7,E9,F`).
- **Secret scan:** clean.

### Built

- `src/mtfmap/`. Three frames, one detector: the same `boxes` / `frontier` /
  `interpreter` runs on weekly, daily and 15m bars.
  - Each frame freezes at the start of the previous parent period, and after that moves
    only on its own closes.
  - **Flow-anchored lookback.** A child looks back to where its parent's current flow
    began, clamped to `mtfmap.<frame>.lookback_{min,max}_bars`.
  - **The reader** gives, per frame, where today's price is against that frame's box.
    It also gives the 15m side, box-inside-box nesting, and a ceilings/floors ladder
    with CONFLUENCE rungs.
- `tools/mtfmap.py`, the chart page, with `--synthetic` for a labelled demo.
- `MTF-MAP.md` and D-032.

### Found — four bugs in shared code, each pinned by a test that fails on the old code

1. **The frontier re-adopted the oldest of two overlapping shelves.** It now picks the
   best-fitting one: intersection over union, with ties going to the most recent. This
   changes the 5m live map too, and its tests pass.
2. **Duplicate node ids.** Parent ranges restarted at `R01`.
3. **Daily bars were treated as session gaps.** Daily migration read `0.0`, and daily
   chains were cut apart.
4. **A partial daily bar looked closed mid-session.** This was a look-ahead. The
   visibility rule now reads the scheduled 15:30 close.

### Next

- Run it on real data. The weekly frame needs about 14 months before it says anything:
  ```bash
  python tools/mtfmap.py --symbol "NIFTY BANK" --day 2026-03-04
  ```
- Nothing here is measured. Before anything uses it, register the claims (CONFLUENCE
  rungs, nesting, the 15m side) in `tools/hypothesis.py` and measure them on the teach
  split, net of costs.

## Session 5 — 2026-08-12 — the hypothesis pipeline

**You asked for the mechanism that takes what you see on a chart, checks whether the code
already does it, decides whether it *can* be done, tests it immediately, and judges it —
including telling you when you are wrong and when something is dangerous for you.**

```
306 tests · 0 failed · 0 skipped
ruff clean · secret scan clean
```

### Built

- `tests/data_split.yaml` + `tools/make_split.py` — **spec 11 §D1's split, which did not
  exist.** 37 months → teach 27 / validate 5 / holdout 5, drawn before the first
  measurement, digest-protected against hand editing (D-028).
- `src/learning/split.py` — `holdout()` demands a written reason and appends to
  `HOLDOUT-ACCESS.md`. Spec 11 §8.
- `src/reasoning/vocabulary.py` — 18 capabilities with **derived** status
  (`ACTED_ON` / `PLANNED` / `BLIND_SPOT` / `NOT_BUILT`) plus 5 `UNOBSERVABLE` entries.
- `src/learning/hypothesis.py` + `tools/hypothesis.py` — `vocab` → `new` → `translate` →
  `register` → `measure` → `validate` → `ledger`, each step refused until the one before
  it happened.

### Found — four real things, none visible from reading

1. **The outcome definition manufactured an 8× edge out of a random walk.** `expansion`
   was normalised by the span's own mean range — the quantity the predicate selected on.
   On pure noise: 12.0% vs a 1.5% base, p < 1e-40. Caught by
   `test_reports_no_edge_on_noise`, fixed by normalising against the ATR *before* the
   span (D-029). **This is the bug that would have made every number the tool prints a
   lie, and only a test demanding silence on known-null data could find it.**
2. **`levels.swing_lookback_bars_{1m,5m,15m}` was decorative.** The value lived in
   `params.yaml` *and* as `DEFAULT_K` in `indicators/swings.py`; both engines used the
   Python one. Tuning the config changed nothing — on the swing lookback, which every
   level and every BOS depends on. Wired to config; `test_every_params_key_is_read_
   somewhere` now scans all 130 keys (D-031).
3. **`volume` is unobservable, not a missing detector.** 1,120,535 candles, four
   instruments, **zero** with non-zero volume — Bank Nifty is an index. `record.py` had
   been inviting a detector that could never work (D-030).
4. **The verdict logic called a backwards result a success.** The first real run scored
   4.1% against a 16.5% base — significant and pointing the *opposite* way — and printed
   "SURVIVES teach". Direction is now part of the verdict.

### First real run, on real data

`coil-expansion` — spec 11 §5's own candidate rule, that compression precedes expansion.
543 teach sessions, 185,706 spans:

```
predicate fired  1,093 (0.59%)
YOUR RATE        4.1%      BASE RATE 16.5%      edge -12.4pp      p < 1e-28
VERDICT          CONTRADICTED
```

At this threshold and horizon, compression on Bank Nifty is followed by **less**
expansion than average, not more. Recorded in the ledger as `measured`, not deleted.

### Next

P3 — setups A/B/C. Gate: the detection-count block from BUILD-BRIEF §4b, and
`signals may be zero; detections may not be`.

**Still blocked on you, and now blocking more than before:** the 10 marked charts in
`reports/charts/INDEX.html`. Every month containing one is quarantined into `teach`
(D-028), so those charts are the only thing that turns 27 months of teach data into
something the loop can learn from.

---

## Session 4 — 2026-08-12 (overnight, autonomous, continued)

**P1.5 tooling COMPLETE. P2 gate GREEN.**

```
266 tests · 0 failed · 0 skipped · 0 xfail
ruff clean · secret scan clean
```

### P1.5 — the teaching loop's tools (specs 12 and 13)

| tool | what it does |
|---|---|
| `tools/ask.py` | spec 13's per-candle reasoning record — what it saw, what changed, where its attention was, what it expects, and **what it cannot see** |
| `tools/chart.py --levels` | the engine book overlaid, Grade A solid / B dashed / C dotted (spec 12 §8) |
| `tools/annotate.py` | `new` · `check` · `measure` · `regress` — the full spec 12 pipeline |
| `src/reasoning/record.py` | the blind-spot probes, derived from `params.yaml` |

Three disciplines are **enforced, not trusted**:

**The `false_positive` bucket is mandatory.** `check` fails a session that only lists
missing levels. Spec 12 §3.1: an annotation with an empty `false_positive` bucket *"is
not calibration, it is inflation"* — it pushes the engine toward more lines every
session, and more lines means more ALERT means more trades.

**The engine may disagree with you.** `measure` cross-checks numeric claims in the prose
against the data and stops when they conflict. On a test annotation claiming *"price
yahan 4 baar ruki"*, it answered: **8 separated touches, 21 raw candles touching** — and
refused to go further. Without that the tool *"sirf tumhari galtiyon ko code me likh
dega, extra steps ke saath."* It stays silent when there is no numeric claim to check;
a cross-checker that guesses produces noise, and noise gets ignored.

**Blind spots are derived, not hardcoded.** Each probe names the `params.yaml` keys a
detector for it *would* own; it is a blind spot exactly while none of them exists. Add a
compression detector and the admission retires itself. A test asserts that, and another
asserts that a measurement used only for *grading* (time-at-price) is still a
**detection** blind spot — spec 13's own example.

`chart.py --levels` **refuses** to run on the P1 gate selection, detected from the
file's `purpose` rather than its filename so a renamed copy is caught too.

### P2 — guards, modes, session state, reachability

**Reachability first**, as BUILD-BRIEF §2 demands. 16 assertions, `16/16` on the shipped
config, and — the part that matters — **17 tests that inject the real dry-run bugs and
assert the engine refuses to start**:

```
grade_a_min_score 5           -> some_kind_can_reach_grade_a FAILS   (Bug 1)
grade_a_min_score 4           -> anchor_can_reach_grade_a    FAILS   (Bug 1 + spec 06)
touch_separation 0            -> touch_separation_positive   FAILS   (Bug 2)
htf exemption removed         -> every_setup_has_a_window     FAILS   (Bug 3)
r_max_atr_mult 0.5            -> setup_b_r_is_achievable      FAILS   (Bug 4)
b_entry_max_extreme 1.2       -> b_entry_cap_fits_under_r_max FAILS   (the author's own)
round_100 -> medium           -> space_gate_is_satisfiable    FAILS   (REVIEW-v2 §5)
journey_gates_trades true     -> journey_does_not_gate_trades FAILS   (D-011b)
```

One test states an honest limit rather than coverage:
`test_reachability_cannot_catch_bug_4_as_it_actually_happened`. The real 09:58 sweep gave
R = 69 against a 40.7 ceiling not because the parameters were unreachable, but because a
genuine sweep's geometry was wider than any config could describe. No startup assertion
substitutes for running the thing.

**The Bug 3 fix is structural.** `htf_close_proximity` no longer touches the mode. It
returns which setups it blocks — A and C, never B — so the detector still runs in the
tail. That is the whole of spec 05 §3b: the guard's reason (*HTF candles reverse shape in
their final minutes*) is an argument about continuation entries, and Setup B is the trade
that profits from that reversal.

**Session state survives a restart.** The exact REVIEW-v2 §4 sequence is a test: two
losses, process dies, restart — and `trades_taken 2 / consecutive_losses 2 /
cumulative_r -2.00` comes back off disk. Starting fresh needs `--force-fresh-session`,
and `test_no_silent_counter_reset_path_exists` parses the AST to prove no other path
zeroes a counter.

### P2 gate
```
restart test .......................... PASS
reachability at startup ............... 16/16
htf tail blocks A and C, never B ...... PASS
19 reachability + guard gate tests .... PASS
```

`python tools/startup_check.py` prints the spec 10 §4 banner and **exits 1** — refusing
to start on the three config blockers that are yours to fill. That refusal is the design
working.

### Still blocked on you
Unchanged, and the first row is still the critical path: the 10 marked charts, the
volatility-gate form, the L3 backstop question, `risk_per_trade_rupees`, `events.yaml`.

### Next
P3 — setups A/B/C. Its gate is the detection-count block from BUILD-BRIEF §4b, and
`signals may be zero; detections may not be`.

---

## Session 3 — 2026-08-12 (overnight, autonomous)

**Phase: P1 BUILT. Gate NOT closed — it needs your 10 marked charts.**

That distinction is the whole report. The level engine runs, its internal tests pass,
and it has never been compared to a chart. Until it has, nothing below should be read as
"the level engine is right".

```
197 tests · 0 failed · 0 skipped · 0 xfail
ruff clean · secret scan clean
```

### Built
| module | what |
|---|---|
| `src/indicators/atr.py` | ATR14 + ATR20, session-scoped, history kept so `departure_speed` divides by the ATR **at birth** rather than the ATR now |
| `src/indicators/swings.py` | fractal pivots, confirmed-only. Neutral package so `levels/` and `structure/` share one rule instead of drifting apart |
| `src/levels/detectors.py` | the four births — swing pivot, wick cluster, LAUNCH, round-number grid |
| `src/levels/engine.py` | spec 03 §10's update order, grading, dormancy, the 8-cap, obstacle strength |
| `src/structure/engine.py` | swings, BOS, trend, regime, legs, ladder, HTF forecast. **Never imports `levels/`** |
| `src/journey/ladder.py` | D1–D4, logged only. Its own package so `setups/` can never reach it |
| `src/state/board.py` | the 8 variables, two-step anticipation line, deterministic digest |
| `src/p1_pipeline.py` | steps 1–4 of CLAUDE.md §3 wired together |
| `tools/level_report.py` | spec 10 §3.1/§3.2 health checks over any sample of sessions |

### Seven bugs, all found by running on real sessions

Not one fails a unit test written from the spec text, and not one is visible from
reading the code. They are distribution problems that only appear at scale — the same
class as everything in `prototype/FINDINGS.md`.

| # | bug | measured effect |
|---|---|---|
| 1 | breaks were non-directional | every level broke twice → **523 axes/session** |
| 2 | round numbers sat inside the book | 89% of it Grade B; a full-looking empty book |
| 3 | capped-out levels were frozen | stopped ageing, returned stale when the cap widened |
| 4 | a broken axis minted another axis | **62% of all breaks were axes eating axes** |
| 5 | wick clusters counted extremes, not wicks | spec 03 §2b says "wicks whose TIPS" |
| 6 | acceptance was non-directional | book starved to 2.1 of 8; **dormancy was dead code** |
| 7 | a gap-down open "broke" PDL and PDC | book left with 1 anchor, nearest level 1,231 pts away |

Bug 6 is the one worth reading twice. A support was being killed for having price above
it — which is a healthy untested support. The book ran at 2.1 levels against a cap of 8,
and the dormant pool (spec 03 §8b, the entire v2.1 "level memory" idea) **never
activated once in 30 sessions**. Every run printed `0 sleeps / 0 revivals` and nothing
about that looked wrong.

Bug 7 is Bug 6's cousin and matters most on exactly the days spec 05 §1c was written for.

### Where it stands, measured over 30 random sessions

```
                    first run    now      spec 10 §3.1/§3.2
levels born/session      442      211     —
axis-creating breaks     174       32     need <= 15   ← still 2x over
book at close            2.6      8.0     need >= 2    ok
Grade A reached/session   77       71     need >= 1    ok
LAUNCH levels/session      0     0.07     need >= 1    ← see below
sessions with 0 Grade A    0        0     FAIL if any  ok
largest grade share      91%      59%     need <= 90%  ok
```

Two warnings survive, and **both are deliberately left alone.**

**LAUNCH fires 0.07 times per session.** Measured over 40 sessions: the impulse rule is
fine (7.8 candles/session clear 2.0 × ATR20), but the quiet-base rule at 0.8 × ATR20 sits
at the 5th percentile of what actually precedes an impulse. Raising it to 1.0 would give
1.3/session, to 1.2 would give 2.3. **Not changed** — spec 03 §3 says of that rule *"This
is the correct outcome; do not relax it"*, and whether 0.07 is the rule working or the
threshold being wrong is precisely what P1.5 exists to answer. The full distribution is
in DECISIONS.md.

**Axis-creating breaks at 32 vs spec 10's ceiling of 15.** Down from 174, driven now by
`axis_min_broken_grade: "B"` and by how many levels reach Grade B. That is a threshold
question, not a bug, and it belongs to P1.5.

### New decisions
D-023 (time-at-price window, ATR20 absent at birth) · D-024 (acceptance consecutive **and
directional**) · D-025 (`broken` subsumes `accepted_through` — open, raise at P1.5) ·
D-026 (a broken axis dies, mints nothing) · D-027 (a wick cluster needs an actual wick) ·
plus two OPEN CALIBRATION entries: the LAUNCH base rule, and
`pullback_control_flip_ratio` sitting on the median of its own distribution.

### Blocked on you — unchanged and now the critical path
| what | blocks |
|---|---|
| **mark your levels on the 10 charts** in `reports/charts/INDEX.html` | the P1 gate. Nothing after P1 is trustworthy until this is scored |
| the volatility-gate form (BUILD-PLAN §1.1) | P4, and what P9 can claim |
| the L3 backstop question (BUILD-PLAN §1.2) | what P6's gate means |
| `session.risk_per_trade_rupees` · `config/events.yaml` | P2 startup |

### Next
P1.5 tooling — the chart with engine lines overlaid, `tools/ask.py` (spec 13's per-candle
reasoning record, including "main ye dekh hi nahi sakta"), and the annotation pipeline.
Then P2: guards, ModeMachine, session_store, and the reachability assertions from spec
10 §3.3, which are the cheapest defence in the whole build.

---

## Session 2 — 2026-08-12

**Phase: P0 COMPLETE.** Gate green. Stopped at the boundary, per `KICKOFF.md` §4.

### P0 gate
```
test_no_lookahead_by_truncation ......... PASS   (54 truncation points, real 375-candle session)
aggregator exact on a real session ...... PASS   (75 x 5m, 25 x 15m, each the fold of its own 1m)
test_replay_skips_abbreviated_sessions .. PASS   (D-018, 5 known days)
static prohibitions ..................... PASS   (13 checks)

104 tests, 0 failed, 0 skipped, 0 xfail
```

### Built
- `src/domain/models.py` — spec 02. Frozen, `Decimal`, tz-aware. The `close > high` candle
  from `prototype/gen.py` is now rejected rather than measured.
- `src/config/loader.py` — refuses to start on all three fail-closed conditions at once,
  plus the Setup B reachability constraint `params.yaml` documents inline.
- `src/feed/aggregator.py` — `PartialCandle` is a **separate type** with no `body`,
  wicks or `close_third`, so a detector reaching for a forming candle breaks on the first
  line (spec 01 §4).
- `src/feed/replay_feed.py` — D-014 conversion, D-018 sessions, D-022 gaps, `prev_close`
  and PDH/PDL resolved from the previous session that actually happened.
- `tests/test_static_prohibitions.py` — CLAUDE.md §6 as tests.
- `reports/charts/` — 10 blank sessions chosen mechanically (seed 20260812), quota per
  spec 09 §3.2b, with hover readout and click-to-mark.

---

## Session 1 — 2026-08-11

**Phase:** pre-P0 — the data pipeline (KICKOFF.md §1). No engine code.

### Done
- `tools/fetch_kite.py`, `tools/verify_data.py`, `tools/check_no_secrets.py`,
  `.env.example` (D-017), pre-commit hook installed.
- **The download ran.** 147 months, 0 failures, all four instruments
  (BANKNIFTY 260105, NIFTY 50 256265, FINNIFTY 257801, SENSEX 265). 2023-08-01 →
  2026-08-11, 746 normal sessions and ~280,000 candles each. `data/DATA-REPORT.md`.
- `DECISIONS.md` D-001…D-018.

### Found
- `atr_min 12 / atr_max 60` are **well placed on Bank Nifty** — p1.4 and p98.5.
- As absolute points they block **84.3% of Nifty 50** candles and 65.5% of FinNifty,
  which makes the four-instrument P9 in `CLAUDE.md` §8 impossible as designed.
- `prototype/session.json` has 2 candles with `close > high` — both planted sweeps.
- Tests were reading real credentials; a failing assertion printed the live API key.
