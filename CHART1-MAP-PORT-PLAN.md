# 🗺 chart1 mein TRADING ka mapping system + aapke rules

**Tareekh:** 2026-12-14 · **v3** · **Status:** sirf plan. chart1 mein koi code nahi badla.
**Kiske liye:** aap, aur woh session jo chart1 mein ye kaam karega.

**Pichhle versions:**
- v1 (commit `1cfb7f0`): TRADING ka poora engine port, purane Box naksha ke saath-saath.
- v2 (commit `b99b18b`): maine galat samjha tha — chart1 ke apne boxes rakh kar sirf TRADING ke rules.

**Aapka matlab (14 Dec):** *"mujhe TRADING wala mapping system lagana tha, usme rules add karne the."* Saath mein pichhli
baat: dono system rakhe to dikkat, aur itna bhaari kyun. **v3 yahi hai:** TRADING ka map hi chart1 ka ek box map banega,
utna hi port hoga jitna map ka output banata hai, aur aapke rules uske upar judenge.

> **⚠ Ye plan chart1 ki GitHub copy par bana hai, aapki local copy par nahi.**
> Padhi gayi: `claude/box-scan-ft` (commit `73e0d7e`, 10 Dec ko deploy hui). Aapka local folder is cloud session ko nahi
> dikhta. chart1 ke notes kehte hain ki bahut kaam local mein uncommitted hai, aur `docs/soch-naksha/seekh/11_BOX_NAKSHA.md`
> + `12_BOX_SCAN_WATCH_PLAN.md` GitHub par nahi hain. Isliye **pehla kadam T0 hai: local copy se milan.**

---

## 0. Seedhi baat

| Sawaal | Jawab |
|---|---|
| Kaunsa map? | **TRADING ka** — structure boxes, box ke andar box, W / D / 15m, har TF ka freeze, live toot / wapas andar, seedhi (kiski support + ◆ CONFLUENCE), 15m SIDE, 5 soch lines. Wahi jo TRADING ki tasveer mein dikha. |
| Kitne system? | **Ek.** Purana 📦 percentile Box naksha hatega. Bas ek dum nahi: jab tak naya map aapke chart par verify na ho (T6), purana setting se chalu rahega. Verify ke baad purana code delete (T9). Chart par dono kabhi saath nahi. |
| Bhaari kyun nahi? | Poora TRADING nahi jaayega, sirf woh hissa jo map ka output banata hai (§1). micro, route, corridor, anchors, swings, config loader, replay feed nahi jaayenge. |
| Size | ~2,000 statements (v1 mein ~3,000). |
| Wahi soch kaise rahegi? | Python se golden JSON, TS ka output usse milana (parity tests). Box ka ek bhi id / edge alag = test fail. |
| Rules | Aapke rules map ke upar (§2): kiski support, scan list, Nazar kahan, watch alerts, soch lines, Soch Naksha ko levels. |
| Kya kabhi nahi? | Koi order nahi, LIVE nahi, Quick Setup wahi, chalta setup / watch chupke se nahi badlega, option premium ka koi level nahi. |

---

## 1. Kya jaayega, kya nahi

**Naap (14 Dec, Python, synthetic market):** map ka output — har frame ke boxes (id, kind, low, high, current, parent),
pichhla pakka toot, map status / market state / arrival, aur reader ki saari lines — 260 alag `now` par do baar banaya:
ek baar jaisa hai, ek baar micro observer, route aur corridor band karke.
**Nateeja:** 260 mein se 260 bilkul same — **0 farak.** T1 mein asli data par bhi chalaya (chart1 ki Bank Nifty 1m
recording, 60 readings): wahan bhi **0 farak.**

| Module (Python) | Statements | Jaayega? | Kyun |
|---|---|---|---|
| `boxes/adaptive.py` | 199 | ✅ | window chunna (8…75), ATR step, stability |
| `boxes/structure.py` | 319 | ✅ | shelf / move ki chain, touches, traverses, 2-close toot |
| `boxes/hierarchy.py` | 393 | ✅ | box ke andar box (parent / child / zone) |
| `boxes/snapshot.py` | 170 | ✅ core | freeze kiya hua naksha; rebuild-diff wala audit hissa nahi |
| `boxes/frontier.py` | 274 | ✅ micro ke bina | freeze ke baad: toot, wapas andar, naya box |
| `livemap/interpreter.py` | 276 | ✅ ~150 | sirf pool, status, market state, arrival; route / corridor / anchors nahi |
| `mtfmap/bars, frame, params, reader` | 539 | ✅ | W / D / 15m, kab dikhe, freeze, lookback, seedhi, nesting, SIDE, text |
| `domain/models.py` (hissa) | ~40 | ✅ | Candle, session gap |
| `boxes/micro.py` | 229 | ❌ | sirf dekhne ke liye; frontier ke faisle use nahi padhte |
| `livemap/route.py` | 120 | ❌ | corridor / route; map ka output use nahi karta |
| `boxes/anchors.py` + `indicators/swings.py` | 121 | ❌ | measurement mode; map anchors deta hi nahi |
| `config/loader.py`, `feed/replay_feed.py`, `feed/aggregator.py` | 373 | ❌ | chart1 ke apne settings, candles, aggregation |

**Kul:** ~2,000 statements jaayenge, ~1,000 chhootenge. Jo chhoota, woh golden tests se pakka hoga ki output nahi badla.

**Bhaari hissa kyun bachega:** TRADING ke boxes ka dimaag hi `adaptive` + `structure` + `hierarchy` + `frontier` hai.
Inhe chhota likha to boxes TRADING jaise nahi rahenge, aur pata bhi nahi chalega. Isliye ye chaar poore aur parity ke saath.

**Numbers:** box engine ke constants (`WINDOWS`, `STABILITY_RUN`, `MIN_TOUCHES`, `MIN_TRAVERSES`, `CORE_SHARE`,
`BREAK_CLOSES = 2`, `ATR_BARS = 20` …) ek `MapParams` object mein, default = Python wali values, har ek par HYPOTHESIS.
`MIN_STEP = 0.05` (tick) → instrument master ka tick (har stock ka 0.05 nahi hota). MTF: W 52–156, D 60–250, 15m 100–500
bars; rung width 0.5 × 15m ATR20; ladder 3 per frame. Scan mein 15m frame nahi hota, to wahan rung width
0.1 × D ATR20 — ye naya HYPOTHESIS hai (TRADING ka reader bina 15m ke chalta hi nahi).

---

## 2. Aapke rules — map ke upar

Map sirf batata hai **kahan** (boxes, seedhi) aur **kya** (15m SIDE). Rules batate hain ki us se **kya karna** hai.
Neeche woh rules hain jo maine aapki baaton se samjhe. **Aur koi rule ho to batao — ye list pakki nahi.**

| # | Rule | Kya karta hai | Kahan |
|---|---|---|---|
| A | **Kiski support** | har support / rok par TF tag (W / D / 15m), kaunsa box, kaunsa edge; 2+ TF ek rung par = ◆ CONFLUENCE; wazan W = 3, D = 2, 15m = 1 (sirf kram) | reader ki seedhi (tag + CONFLUENCE pehle se hai; wazan naya) |
| B | **Scan: "🗺 Zameen par"** | price kisi W ya D floor rung ke paas (0.5 D ATR upar tak, 0.25 D ATR neeche tak), us box ka pakka toot nahi hua; "◆ Confluence" filter. Row: rung, kiski, doori, upar ka pehla rung + room %, galat line | `boxwatch-service.ts` scan |
| C | **Nazar kahan** | sabse paas ke 2 floor + 2 ceiling rungs par "👁 Nazar yahan" chip; tap → Nazar ki jagah pehle se bhari (band = rung ± buffer) → aap ✓ Apply. Nazar ke events wahi: andar close = ruka · wick bahar + close andar = fake-out · close bahar = faisla | web chart + Nazar |
| D | **Watch alerts** | aaj wale PAR / LAUTI / KACHCHA / PAKKA / ROK, level ki jagah rung; text mein 15m SIDE | `bnWatchEvents` jaisa, rungs par |
| E | **5 soch lines** | W kahan · D kahan + pichhla toot · box ke andar box · 15m kya kar raha · kiski zameen / chhat (Hinglish) | card |
| F | **Soch Naksha ko levels** | rungs ko Naksha v2 mein naye level kinds (W / D / 15m box high / low, wazan 3 / 2 / 1). Naksha v2 khud zone aur darwaza banata hai, to Soch Naksha tak apne aap pahunchega. Naksha v2 ke wazan naap ke saath aaye the → setting ke peeche + dobara naap | `snazar-map.ts` |
| G | **Shabd ki hadd** | 5 lines mein BUY / SELL / ENTRY / TARGET / STOP / SIZE / LONG / SHORT / EXIT aur "kharido", "becho" nahi — test | test |

Card kaise sochega (banawati udaharan, asli stock nahi):
```
1. Sabse bada (Week): price W box 1,420–1,580 ke andar, neeche se 35% par.
2. Ek neeche (Daily): price D box 1,455–1,510 ke andar. D ka pichhla pakka toot UP tha (25 Nov, 1,452 ke upar),
   price abhi bhi upar.
3. Box ke andar box: 15m box ⊂ D box ⊂ W box.
4. 15m kya kar raha: BACK_INSIDE — 15m ne 1,498 ke upar toda tha, ab wapas andar.
5. Kiski zameen, kiski chhat: neeche 1,455 (D box low · W neeche wale box ka high 1,452) ◆ CONFLUENCE;
   upar 1,510 (D box high).
```

**"Ek line" wala jawab (support kiski):** dono ki. Seedhi har TF ke box edges ek saath rakhti hai aur har rung par likhti
hai ki kiska hai. chart1 ke REPORT_D0 ke hisaab se bade TF ka edge *jagah* batata dikhta hai (deewar par pullback 70% sahi,
doori se 45%), *disha* nahi ("bada UP → top tootega" 44%, doori se 63%). Isliye rule B mein disha ka filter nahi.

---

## 3. Kaise — port + golden parity

1. **T1 — TRADING mein export tool** (`tools/mtfmap_golden.py`): candles (JSON) → golden JSON: har frame ka status,
   lookback, freeze time, har box (id, kind, low, high, parent, current), toot, map status / market state / arrival,
   reader ki seedhi + nesting + SIDE + lines. Saath mein upar wala "lean" check ek test ban jaaye, taaki TRADING mein
   kabhi micro / route map ke output ko chhune lage to pata chale.
   **✅ Ho gaya (14 Dec).** File mein input candles, params, port hone wale modules ke saare constants aur decimal
   context bhi hai. Har reading ek line mein, to badlav ka diff padha ja sakta hai. 21 tests: same input = same bytes,
   file ki apni candles se wahi readings, synthetic golden ka hash (map ka output badla to test fail, jaan-boojh kar),
   lean check (teeno hisse sach mein call hote hain, phir bhi 0 farak), look-ahead, chart1 ki candle quality
   (GAP = synthetic, LIVE_PARTIAL = mana). Tarika `MTF-MAP.md` §9 mein.
2. **Golden sets:** TRADING ka synthetic market (W, D, 15m teeno READY) ✅; chart1 ki recorded candles
   `tests/fixtures/recorded/kite-nifty-bank-1m-60d.json` (asli data, 15m READY; 39 din hi hain, to D aur W
   INSUFFICIENT) ✅; 2–3 asli stocks ki daily (W / D) ⏳ — asli daily bars chahiye: chart1 ka daily cache
   (`DAILY_KEEP = 320` kaafi hai, W ke liye bas kinare par), aur saath mein kuchh 15m bars, kyunki reading ka price
   aakhri 15m close se aata hai. Ye T0 ke baad.
3. **chart1 mein vitest:** wahi candles TS mein → JSON compare. ids / kinds / status / toot **exact**; prices ±1 tick.
4. **Decimal vs float:** Python `Decimal`, chart1 `number`. Engine ke andar price integer ticks mein, saare comparisons ek
   jagah se. Golden mismatch batayega kahan zaroorat hai.
5. TRADING ka engine baad mein badla → goldens dobara → chart1 ka test fail → wahi badlav port.

---

## 4. Scan → Boxes → 👁 Nazar

```
08:45 IST   📦 scan (aaj jaisa: F&O + aapki list, daily cache, bnAdjust)
   └─ har stock: daily → W bars → TRADING map ke W + D frame → seedhi
        → "🗺 Zameen par" list (rule B)
   ▼
Aap 10 tak stock chunte ho (aaj jaisa) → watch
   ├─ 15m frame (100–500 bars = 4–20 sessions), har 15m close par SIDE
   ├─ seedhi = W + D rungs (din bhar same) + 15m rungs
   ├─ alerts rungs par (rule D)
   └─ chart: W / D / 15m boxes, box ke andar box, seedhi; card mein 5 lines (rule E)
   ▼
👁 "Nazar yahan" chips (rule C) → ✓ Apply. Apne aap kabhi arm nahi, kabhi LIVE nahi.
```

**History:** W frame ko pura lookback (156 hafte) chahiye to ~3 saal daily; aaj cache `DAILY_KEEP = 320` bars. 15m frame
ko canvas ke 4–20 sessions + pichhla session + aaj; aaj watch `HISTORY_SESSIONS = 5` (minimum ke kinare par) → ~22.
Flattrade 1 call / s; zyada history sirf pehli baar.

**Speed (naapa, Python, synthetic, ek stock):** W 0.01 s, D 0.02 s, 15m 0.2 s. 200 stocks × (W + D) ≈ 6 s; 10 watched ×
15m har 15m close par ≈ 2 s. TS par T5 mein dobara naapna.

---

## 5. Phases

| Phase | Kya | Done kab |
|---|---|---|
| **T0 Local milan** | local chart1 padhna: uncommitted kaam, `seekh/11`, `seekh/12`, koi naya scanner; plan update | plan v4; jahan code aur plan alag, aapse sawaal |
| **T1 Golden export** (TRADING) ✅ | `tools/mtfmap_golden.py` + lean check test; 3 golden sets (2 bane, teesra asli daily ke baad) | Python tests green — **ho gaya, 21 naye tests** |
| **T2 Boxes** | adaptive, structure, hierarchy, snapshot (core) → `packages/mtf-map` | boxes ka parity green |
| **T3 Live** | frontier (micro ke bina), interpreter (core) | toot / state ka parity green |
| **T4 MTF + soch** | bars, frame, reader, 5 soch lines (Hinglish), shabd test; scan ke liye bina 15m ki reading (price = quote) | reading parity + look-ahead + shabd tests green |
| **T5 Server** | scan (rule B) + watch (rule D) naye map par, setting ke peeche (nahi = purana Box naksha) | typecheck + tests; setting OFF = aaj ka output bilkul same |
| **T6 Web** | chart par W / D / 15m boxes + seedhi, card (rule E), 👁 chips (rule C) | typecheck + tests + Replay mein browser screenshots; **aap apne chart par verify karo** |
| **T7 Soch Naksha** | rule F, setting ke peeche | tests; setting OFF = Naksha v2 bilkul same |
| **T8 Naap** | rungs vs random levels; CONFLUENCE vs akela TF; W / D vs 15m — kharche ke baad | chart1 ka gate (`docs/CLAUDE_SMART_NAZAR_PRO_PLAN.md:398`): n ≥ 60, random se ≥ +0.10R, kharche ke baad ≥ 0, dono halves mein |
| **T9 Purana hatao** | aapke "haan" ke baad percentile Box naksha ka code delete, setting hata kar naya map default | tests green; ek hi system |

Har kadam ke baad (chart1 ke niyam): `pnpm typecheck` + jo tests chhuye, browser check screenshot ke saath, report:
implemented / browser-verified / pending. Pura `pnpm test` sirf cloud mein. Commit sirf aapke kehne par.

---

## 6. Tests

1. **Parity:** TS = Python, teeno golden sets par.
2. **Lean:** micro / route band karke Python ka output same (TRADING mein test).
3. **Look-ahead:** kisi `now` ke baad ki candles kaat do → `now` tak ki reading same. 1D bar din ki close se pehle nahi,
   1W bar agle hafte se pehle nahi.
4. **Freeze:** canvas wahi khatam jahan parent period shuru hua (15m → pichhla session, D → pichhla hafta,
   W → pichhla mahina).
5. **Lookback:** hadd ke andar; history kam → "history kam", kabhi aadha map nahi.
6. **Seedhi:** 3 per frame, rung width, chaining nahi, CONFLUENCE sirf 2+ TF par.
7. **Shabd:** 5 lines mein trade shabd → test fail.
8. **Setting OFF:** scan, watch, card, Naksha v2 — sab aaj jaisa.

---

## 7. Khatre aur dhyan

| Khatra | Kya karenge |
|---|---|
| Decimal vs float se alag box | integer ticks + parity tests |
| Tick 0.05 hard-coded | instrument master ka tick |
| Corporate action (split / bonus) | map `bnAdjust` wale bars par |
| Special session (Muhurat, Saturday budget) | 1D visibility chart1 ke session calendar se; test |
| History kam | ek baar ka fetch, broker limits ke andar; kam ho to "history kam" |
| Watch alerts ka text badlega (naye boxes) | setting ke peeche; aap verify karke switch karo |
| Edge na nikle | T8 fail = map dekhne / alert ka tool rahe, kisi setup mein nahi |
| Local code GitHub se alag | T0 pehle |

---

## 8. Aapse faisle chahiye

1. **Local chart1 ka access** — do raaste:
   - Claude desktop app → Settings → Claude Code → Remote Control mein folder share karo. (Ho sakta hai us page par
     folder jodne ka option na ho, aur list mein aane ke baad bhi cloud session se kaam na kare.)
   - Ya local se ek branch `local-snapshot` push karo — pehle `git status` dekh lo ki `.env` / tokens commit na hon.
2. **Rules:** §2 ki list (A–G) theek hai? Aur kaunse rules jodne hain?
3. **Purana Box naksha:** T6 mein aapke verify karne ke baad delete — theek?
4. **Rule F** (Soch Naksha ko TRADING ke levels) abhi T7 mein, ya naap ke baad?
5. **chart1 par branch + push** ki permission — abhi mere paas chart1 ka sirf read access hai.

T1 (golden export) ho gaya, TRADING repo mein. Agla kadam T0: aapka local chart1 — uske bina T2 shuru nahi
karunga, kyunki wahan ka uncommitted kaam mujhe dikhta nahi.
