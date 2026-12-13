# 🗺 chart1 mein MTF Map le jaana — box ke andar box, Soch aur 👁 Nazar

**Tareekh:** 2026-12-13 · **Status:** sirf plan. chart1 mein koi code nahi badla.
**Kiske liye:** aap, aur woh session jo chart1 mein ye kaam karega.

> **⚠ Ye plan chart1 ki GitHub copy par bana hai, aapki local copy par nahi.**
> Padhi gayi: branch `claude/box-scan-ft` (commit `73e0d7e`, 10 Dec ko deploy hui) aur `claude/box-scan-ft-suite` (`387aeb3`).
> Aapka local folder is cloud session ko nahi dikhta (koi folder share nahi hai). chart1 ke notes kehte hain ki bahut kaam local
> mein uncommitted hai, aur `docs/soch-naksha/seekh/11_BOX_NAKSHA.md` + `12_BOX_SCAN_WATCH_PLAN.md` GitHub par hain hi nahi.
> Isliye **pehla kadam SM-1 hai: local copy se milan.** Jahan local alag nikla, wahan code se pehle plan badlega.

---

## 0. Seedhi baat

| Sawaal | Jawab |
|---|---|
| Kya le jaana hai? | TRADING ka structure box engine (box kaise banta, box ke andar box, freeze, live frontier) + MTF map (W / D / 15m: kab dikhe, kab freeze, kitna peeche dekhe) + reader (WHERE, 15m SIDE, nesting, ladder, CONFLUENCE, 5 soch lines). Python ke 17 modules, ~6,700 lines (~3,000 statements). |
| Kaise? | TypeScript mein port, chart1 ke ek naye pure package mein. Har kadam par Python se "golden" JSON banao, TS ka output usse milao (parity test). |
| Kahan judega? | ① subah ka 📦 Box scan → nayi list, ② 10 stock watch → 15m frame + rung alerts, ③ chart par W / D / 15m boxes + ladder + soch card, ④ "👁 Nazar yahan" chips → aap ✓ Apply karo. |
| Purana kya hoga? | Sab purana waise hi chalega. Naya ek optional setting ke peeche (setting nahi = aaj jaisa). |
| Kya kabhi nahi? | Koi order nahi, LIVE nahi, Quick Setup wahi, chalta setup / watch chupke se nahi badlega, option premium ka koi level nahi. |
| Imaandari | TRADING ka map bhi naapa nahi gaya (observation only). chart1 ke REPORT_V3 mein zyada level sawaal "doori jaisa" nikle (random walk se behtar nahi). Isliye SM6 mein naap. |

---

## 1. "Ek line" wala sawaal — support boxes ki apni milti hai, ya bade TF ke boxes ki?

**Jawab: dono se. chart1 ka aaj ka code bhi dono ko ek list mein mila deta hai. Kami ye hai ki "kiski" hai, woh sirf
shabdon mein likha hai — na wazan, na naap.**

### Aaj chart1 kya karta hai (GitHub copy)
- `viewOf()` har view ki upar / neeche list `edgesOf([f, ...bigger], big)` se banata hai
  (`packages/chart-authoring/src/box-naksha.ts:434`, `edgesOf` line 380):
  - **15m view** ki support / rok = 15m boxes + Daily boxes + Week boxes + bada level
  - **Daily view** = Daily + Week + bada level
  - **Week view** = sirf Week + bada level
- 0.15 ATR ke andar ke do edges ek jagah ban jaate hain, dono naam ke saath ("Daily box (neeche wala) ka low + Week box ka
  high"). Boxes khatam hon to swings list bharte hain.
- **W list** sirf Week support dekhti hai (`wSupportOf`). **D list** Daily view ka pehla rok leti hai (usme Week edges bhi
  hain). **Watch** ke day levels = Daily view ke 2 support + 2 rok, pichhli close par freeze (`bnDayLevels`, line 790).

### TRADING ka ladder kya karta hai (`src/mtfmap/reader.py`)
- Har frame (W, D, 15m) se har taraf ke **3** sabse paas ke box-edge.
- Sab frames ke edges ek seedhi mein: jo edges **0.5 × 15m ATR20** ke andar hain woh ek **rung**. Rung ka anchor sabse
  paas wala edge; chaining nahi.
- Har rung par likha hota hai: kis frame ke kis box ka kaunsa edge (`D box low · W box high`). **2 ya zyada frames ek rung
  par = ◆ CONFLUENCE.**

### chart1 ka apna niyam aur data
- Dhancha spec (`docs/multi-tf-structure-logic/multi-tf-structure-logic.md:45`): chhote TF ka zone = **speed breaker**,
  apne TF ka = **rukawat**, bade TF ka = **deewar**. Taakat: 1D = 3, 15m = 2, 5m = 1 (line 145).
- REPORT_D0 (line 14, "doori se" = random walk ka chance): deewar par "sirf pullback" **70% sahi (doori se 45%)** — bade
  frame ka edge "kahan rukegi" mein kuch batata dikhta hai. Par "bada UP → top tootega" sirf **44% (doori se 63%)** —
  bade frame ki *disha* se aage ka andaza fail.
- Matlab: bade box ka edge **jagah** batata hai, **disha** nahi. Ye TRADING ke niyam jaisa hi hai: *W aur D batate hain
  kahan, sirf 15m batata hai kya.* (Ye ek report hai, ek period ki; dobara naapna hai.)

### Plan mein kya hoga
1. Har support / rok ke saath **kiski** hai, saaf: frame tag (`W` / `D` / `15m`), kaunsa box (current / upar wala /
   neeche wala), kaunsa edge (high / low).
2. Ek rung par 2+ frames → **◆ CONFLUENCE** (TRADING jaisa).
3. Wazan (HYPOTHESIS, sirf list ka kram, kisi cheez ko rokta nahi): W = 3, D = 2, 15m = 1; rung ka wazan = uske frames ka jod.
4. 👁 Nazar ke liye sabse paas ke **2 floor + 2 ceiling** rungs dikhenge, tag aur wazan ke saath. Chunav aapka.
5. Jab tak SM6 ka naap pass nahi, ye sab "dekhne ki cheez" hai.

---

## 2. Dono system aaj — farak

| | chart1 📦 Box naksha (aaj) | TRADING 🗺 MTF map |
|---|---|---|
| Box kya hai | jahan price sabse zyada **ruka**: time-at-price profile, 0.1 ATR bins, 70th percentile se upar wale bins jode | jahan market ne **structure** banaya: shelf (range) jise dono taraf se chhua gaya (touches / traverses), adaptive window (8…75 bars) jo stable rahe |
| Box ke andar box | nahi — har TF ke 3 boxes (current, upar, neeche), flat | haan — hierarchy: parent box, child boxes, zone |
| Freeze | day levels pichhli close par, poora din | har TF apne parent period ki shuruaat par (neeche table) |
| Freeze ke baad | — | **Frontier**: naye bars par break / wapas andar, record ke saath |
| Lookback | fixed: W 52, D 120, 15m 125 bars | flow-anchored (pichhle accepted break ke box se), limits ke andar: W 52–156, D 60–250, 15m 100–500 |
| Look-ahead guard | completed candles | sakht: 1D bar 15:30 ke baad hi, 1W bar agla ISO hafta shuru hone par; truncation test |
| Kiski support | shabdon mein | ladder: frame tag + CONFLUENCE |
| Soch | pos / aayi / jaa / dir / agar / galat / kachcha + W·D·15m jod | 5 sawaal: WHERE (W), WHERE (D) + flow, box ke andar box, WHAT (15m SIDE), kiski zameen / chhat |
| Trade shabd | — | FORBIDDEN: LONG, SHORT, ENTRY, EXIT, BUY, SELL, STOP, TARGET, SIZE — map ke text mein aaye to error |

**Har frame apne time mein chalta hai:**

| Frame | Naya bar kab dikhta | Freeze (canvas yahan khatam) | Din mein badlega? |
|---|---|---|---|
| W | agla ISO hafta shuru hote hi | pichhle calendar mahine ki shuruaat | nahi |
| D | 15:30 ke baad | pichhle ISO hafte ki shuruaat | nahi (15:30 tak) |
| 15m | har 15m close par | pichhle session ki shuruaat | haan, har 15m |

Dono box ki paribhasha alag hain, dono kaam ki ho sakti hain. **Naap se pehle ek ko doosre se mat badlo.**

---

## 3. Kya le jaana hai

### 3.1 Code (TRADING → chart1)

| TRADING (Python) | Lines | Kya karta hai | chart1 (TS, naya) |
|---|---|---|---|
| `src/indicators/swings.py` | 130 | swing high / low | `swings.ts` |
| `src/boxes/adaptive.py` | 429 | window chunna (8…75), ATR step, stability | `adaptive.ts` |
| `src/boxes/structure.py` | 729 | shelf aur move ki chain, touches, traverses | `structure.ts` |
| `src/boxes/hierarchy.py` | 793 | box ke andar box: parent / child / zone | `hierarchy.ts` |
| `src/boxes/snapshot.py` | 398 | freeze kiya hua naksha (badalta nahi) | `snapshot.ts` |
| `src/boxes/frontier.py` | 758 | freeze ke baad ke bars: break, wapas andar | `frontier.ts` |
| `src/boxes/micro.py` | 538 | current box ke andar kya ho raha | `micro.ts` |
| `src/boxes/anchors.py` | 195 | swing anchors (measurement mode) — sirf jo hissa map chalata hai | `anchors.ts` |
| `src/livemap/interpreter.py` | 604 | har close par MapState: kis box mein, kya hua | `interpreter.ts` |
| `src/livemap/route.py` | 348 | aage ka raasta: price aur agle faisle ke beech kya khada hai | `route.ts` |
| `src/mtfmap/bars.py` | 139 | 15m / 1D / 1W bars, kab dikhe | `bars.ts` |
| `src/mtfmap/frame.py` | 314 | ek TF: freeze, lookback, snapshot + frontier | `frame.ts` |
| `src/mtfmap/params.py` | 76 | limits, rung width, ladder_per_frame | `params.ts` |
| `src/mtfmap/reader.py` | 444 | WHERE / SIDE / nesting / ladder / text + FORBIDDEN | `reader.ts` |
| `src/domain/models.py` (hissa) | — | Candle, session gap (daily / weekly ke saath) | chart1 ke apne types |
| `src/feed/aggregator.py` (hissa) | — | 1m → 15m fold | `bars.ts` mein |
| `tools/mtfmap.py` ka `_thinking()` | — | 5 soch lines | `soch.ts` (Hinglish) |

**Naap (Python, synthetic market: 69 W / 340 D / 8,500 15m bars):** map banate waqt in modules (config loader samet) ke 3,185
statements mein se 2,075 (65%) chale; `anchors` ke 32%, config loader ke 17%. Loader aur replay feed ka zyada hissa jaata
hi nahi, to asli port ~3,000 statements ka hai. Jo hissa synthetic
par nahi chala, use asli data ke goldens se test karna hoga — "nahi chala" ka matlab "bekaar" nahi.

### 3.2 Numbers (params)
- Box engine ke constants (`WINDOWS`, `STABILITY_RUN`, `MIN_TOUCHES`, `MIN_TRAVERSES`, `CORE_SHARE`, `BREAK_CLOSES`,
  `ATR_BARS` …) → ek `MapParams` object; default = Python wali values; har ek par `HYPOTHESIS` likha.
- `MIN_STEP = 0.05` (tick) Python mein hard-coded hai → **instrument ka tick** (instrument master se). Har stock ka tick
  0.05 nahi hota.
- MTF limits: W 52–156, D 60–250, 15m 100–500 bars; rung width 0.5 × 15m ATR20; ladder 3 per frame.
- **Naya** (scan ke liye, jab 15m frame nahi hota): rung width = 0.1 × D ATR20. Naya HYPOTHESIS, naapna hai. (chart1 aaj
  0.15 × ATR par jodta hai; TRADING 0.5 × 15m ATR par.)

### 3.3 Docs
`MTF-MAP.md`, `LIVE-FRONTIER.md`, `CLUSTER-RANGE-MAP.md`, `BOX-MODEL.md` → chart1 mein `docs/mtf-map/` (Hinglish saar ke
saath), taaki wahan ka session "kyun" samjhe.

### 3.4 Kya NAHI le jaana
- TRADING ka trade path: setups, risk, sizing, cost gate, exits, PaperBroker, session store, watchdog.
- Python ka ReplayFeed / KiteFeed, `params.yaml` loader, HTML tool `tools/mtfmap.py` (chart1 ka apna chart hai).
- Hypothesis / naap pipeline (chart1 ke apne naap scripts hain).

---

## 4. Kaise le jaana — TypeScript port + golden parity

| Raasta | Fayda | Nuksaan | Faisla |
|---|---|---|---|
| **A. TypeScript port** | ek runtime; server (scan / watch) aur web (chart / Replay) dono mein wahi code; chart1 ke niyam (pure, IST, vitest) | ~3,000 statements port + tests | ✅ sujhaav |
| B. Python sidecar | jaldi | 2 runtime, deploy mein naya process, web / Replay mein nahi chalega, naya failure mode | ❌ |
| C. Idea se naya likhna | sasta dikhta | "kaise sochta hai" chupchaap alag ho jaayega, pata bhi nahi chalega | ❌ |

**Parity ka tareeka:**
1. **SM0 — TRADING mein export tool** (`tools/mtfmap_golden.py`): candles (JSON) → golden JSON: har frame ka status,
   lookback, freeze time, har box (id, kind, low, high, parent, current), frontier ke breaks, MapState, reading (WHERE,
   SIDE, nesting, rungs + frames + CONFLUENCE), soch lines.
2. **Golden sets:**
   - TRADING ka synthetic market — W, D, 15m teeno READY;
   - chart1 ki recorded candles `tests/fixtures/recorded/kite-nifty-bank-1m-60d.json` — asli data, 15m frame;
   - 2–3 asli stocks ki ~3 saal ki daily history — W / D frame (aapke scan cache se, ya ek baar broker se; file commit
     karni hai ya nahi, chart1 ke niyam se).
3. **chart1 mein vitest:** wahi candles TS engine mein → JSON compare. ids / kinds / status / breaks **exact**; prices
   ±1 tick.
4. **Decimal vs float:** Python `Decimal` chalata hai, chart1 `number`. Barabar wale comparisons (close bilkul edge par)
   float mein ulte ho sakte hain. Tareeka: engine ke andar price ko **integer ticks** mein rakho, saare comparisons ek
   jagah se. Golden mismatch hi batayega kahan zaroorat hai.
5. Baad mein TRADING ka engine badla → goldens dobara → chart1 ka test fail → wahi badlav port. Jab tak aap SM7 mein
   faisla na karo, **Python reference rahega.**

---

## 5. Scan → Boxes → 👁 Nazar: pura flow

```
08:45 IST   📦 Box scan (aaj jaisa: F&O + aapki list, daily cache, bnAdjust)
   │
   ├─ purani W / D / ★ lists ─────────────────────────────── jaisi hain waisi
   │
   └─ 🗺 (setting ON): har stock
        daily bars → W bars (ISO hafta) → W frame + D frame (freeze + frontier)
        reader (price = quote): WHERE W / D, D flow, D box ⊂ W box?, ladder (W / D rungs)
        → nayi list "🗺 Zameen par"  (+ "◆ Confluence" filter)
   ▼
Aap 10 tak stock chunte ho (aaj jaisa) → watch
   │
   ├─ 15m frame (100–500 bars = 4–20 sessions)
   ├─ har 15m close: frontier → 15m SIDE: UP / DOWN / BACK_INSIDE / NO_BREAK
   ├─ ladder = W + D rungs (din bhar same) + 15m rungs (har 15m)
   ├─ alerts (setting se) rungs par: PAR / LAUTI / KACHCHA / PAKKA / ROK — aaj wale A1–A5 jaise
   └─ chart: W / D bands, 15m boxes, ladder; card mein 5 soch lines
   ▼
👁 "Nazar yahan" chips — sabse paas ke 2 floor + 2 ceiling rungs
   └─ tap → Nazar / Smart Nazar jagah pehle se bhari (band = rung ± buffer) → aap ✓ Apply
      (apne aap kabhi arm nahi, kabhi LIVE nahi. Nazar ke events wahi rahenge:
       andar close = ruka · wick bahar + close andar = fake-out · close bahar = faisla)
```

### 5.1 Nayi scan list "🗺 Zameen par" (sab HYPOTHESIS, naam aapka)
- Price kisi **W ya D floor rung** ke paas: 0.5 D ATR upar tak, 0.25 D ATR neeche tak. (Aaj ki W list yahi 0.5 / 0.25
  **W** ATR se leti hai; yahan rung D ka bhi ho sakta hai, isliye D ATR.)
- Us rung ke box ka **break accept nahi hua** (frontier "holding"). Disha ka koi filter nahi — D0 mein disha wala
  andaza fail hua tha.
- Row mein: rung (low–high), **kiski** (`D box low · W box high`), ◆ CONFLUENCE, doori (ATR aur %), upar ka pehla ceiling
  rung aur room %, galat line (rung − buffer), room ÷ risk (sirf jaankari).
- "◆ Confluence" = wahi list, sirf CONFLUENCE floor wale.
- History kam (W ke 52 bars se kam) → W frame nahi, row par "history kam" (aaj jaisa).

### 5.2 Watch
- Day levels: aaj `bnDayLevels` = D view ke 2 support + 2 rok. Naya (setting se): **ladder ke 2 floor + 2 ceiling
  rungs**, pichhli close par. W / D frame din mein badalte hi nahi (naya D bar 15:30 ke baad), isliye ye apne aap din bhar
  same rehte hain.
- 15m SIDE har 15m close par card aur alert text mein.
- Alerts ka matlab aaj jaisa (`bnWatchEvents`, line 816): PAR = 5m rung zone mein, LAUTI = 15m chhu kar upar band,
  KACHCHA = 15m close neeche, PAKKA = din ki close neeche, ROK = upar ka rung aaya. Sirf level ki jagah rung.

### 5.3 👁 Nazar kahan lagegi
Teen jagah se, sab ✓ Apply ke saath:
1. **Chart chip:** har dikhte rung par "👁" chip → Nazar ka band pehle se bhara.
2. **Smart Nazar Auto jagah:** ek naya optional place kind `MAP` (`snazar-types.ts` mein `AutoPlaceKind`; settings
   `places.sources.MAP` — nahi hai = band). Priority (HYPOTHESIS): W + D CONFLUENCE = MAJOR, akela W / D = NORMAL, sirf
   15m = MINOR. Aapki apply ki hui jagah hamesha jeetegi (aaj jaisa `layBook`).
3. **Box watch alert** se seedha us stock ka chart, rung highlight.

Exact function jahan Nazar bhara jaata hai, woh SM-1 mein local code dekh kar tay hoga.

### 5.4 Card kaise sochega — 5 lines (banawati udaharan, asli stock nahi)

```
1. Sabse bada (Week): price W box 1,420–1,580 ke andar, neeche se 35% par.
2. Ek neeche (Daily): price D box 1,455–1,510 ke andar. D ka pichhla pakka break UP tha (25 Nov, 1,452 ke upar),
   price abhi bhi upar.
3. Box ke andar box: 15m box ⊂ D box ⊂ W box.
4. 15m kya kar raha: BACK_INSIDE — 15m ne 1,498 ke upar toda tha, ab wapas andar.
5. Kiski zameen, kiski chhat: neeche 1,455 (D box low · W neeche wale box ka high 1,452) ◆ CONFLUENCE;
   upar 1,510 (D box high).
```

Texts Hinglish mein honge. FORBIDDEN list (BUY, SELL, ENTRY, TARGET …) ke saath Hinglish trade shabd bhi (jaise
"kharido", "becho") — map ka text unhe bole to test fail.

---

## 6. chart1 mein kahan kya banega

```
packages/mtf-map/                 (naya, pure TS, koi I/O nahi)
  src/  params.ts  bars.ts  swings.ts  anchors.ts  adaptive.ts  structure.ts
        hierarchy.ts  micro.ts  snapshot.ts  frontier.ts  interpreter.ts  route.ts
        frame.ts  reader.ts  soch.ts  dto.ts  index.ts
  test/ golden/*.json  parity.test.ts  lookahead.test.ts  forbidden.test.ts  bars.test.ts
```

| Jagah | Badlav (sab optional field / setting ke peeche) |
|---|---|
| `packages/chart-authoring` | DTOs mein optional `map?` fields; Auto jagah mein optional `MAP` kind |
| `apps/server/src/boxwatch/boxwatch-service.ts` | scan mein W / D map + nayi list; watch mein 15m frame + rung alerts |
| `apps/server/src/boxwatch/box-sources.ts` | W ke liye zyada daily history; watch ke liye zyada 15m history |
| `/api/boxscan`, `/api/boxwatch` | DTO mein optional `map?` |
| `apps/web/src/naksha/box.ts`, `boxscan.ts` | naye fields padhna |
| `apps/web/src/components/BoxNakshaChip.tsx` | card mein "🗺" section: 5 soch lines + ladder (kiski support) |
| `apps/web/src/components/BoxScanPanel.tsx` | "🗺 Zameen par" tab |
| `apps/web/src/chart/controller.ts` | W / D bands, 15m boxes, ladder; 📦 percentile ya 🗺 structure — ek waqt mein ek |
| Nazar / Smart Nazar | "👁 Nazar yahan" chip → pehle se bhari jagah → ✓ Apply |

**History ki zaroorat (aaj se zyada):**
- W frame ko pura lookback (156 hafte) chahiye to ~3 saal daily. Aaj cache `DAILY_DAYS = 400`, `DAILY_KEEP = 320` bars
  (~64 hafte). 52 hafte ka minimum + mahine bhar ka freeze isme bas fit hota hai. → setting ke peeche ~800 bars, sirf
  missing din, ek baar.
- 15m frame ko canvas ke 100–500 bars (4–20 sessions) + pichhla session (freeze ke baad ka live hissa) + aaj chahiye.
  Aaj watch `HISTORY_SESSIONS = 5` load karta hai (125 bars ke liye) — map ke minimum ke bilkul kinare par.
  → watch ke liye ~22 sessions. Flattrade ki warm-up kaise load karti hai, SM-1 mein dekhna.
- Flattrade: 1 call / s; 200 stocks ka round aaj ~3½ minute. Zyada history sirf pehli baar lagegi.

**Speed (naapa, Python, synthetic, ek stock):** W 0.01 s, D 0.02 s, 15m 0.2 s. 200 stocks × (W + D) ≈ 6 s; 10 watched ×
15m har 15m close par ≈ 2 s. Worker thread abhi zaroori nahi lagta; SM4 mein TS par dobara naapna.

---

## 7. Phases

| Phase | Kya | Done kab | Size |
|---|---|---|---|
| **SM-1 Local milan** | local chart1 padhna: uncommitted kaam, `seekh/11`, `seekh/12`, koi naya scanner; is plan ko update karna | plan v2; jahan code aur plan alag, aapse sawaal | padhna |
| **SM0 Golden export** (TRADING) | `tools/mtfmap_golden.py` + test; 3 golden sets | Python tests green, goldens bane | chhota |
| **SM1 Box engine** | swings, anchors, adaptive, structure, hierarchy, micro, snapshot, frontier | har module ka parity test green (boxes, ids, breaks exact) | sabse bada |
| **SM2 Live map** | interpreter, route | MapState parity green | medium |
| **SM3 MTF + soch** | bars (kab dikhe), frame (freeze, flow lookback), reader (WHERE / SIDE / nesting / ladder), `soch.ts` (Hinglish), FORBIDDEN | parity + look-ahead truncation + forbidden tests green | medium |
| **SM4 Server** | scan mein W / D map + "🗺 Zameen par"; watch mein 15m frame + rung alerts; zyada history — sab setting ke peeche | typecheck + tests; **setting OFF = aaj ka output bilkul same** (snapshot test) | medium |
| **SM5 Web** | chart par map, card mein soch + ladder, scan tab, 👁 chips (✓ Apply) | typecheck + tests + Replay mein browser screenshots (light / dark, phone) | medium |
| **SM6 Naap** | rungs vs random levels; CONFLUENCE vs akela frame; W / D vs 15m; 📦 percentile box vs 🗺 structure box — kharche ke baad | chart1 ka gate (`docs/CLAUDE_SMART_NAZAR_PRO_PLAN.md:398`): n ≥ 60, random se ≥ +0.10R, kharche ke baad ≥ 0, dono halves mein | data |
| **SM7 Aapka faisla** | dono rakho / ek hatao / map kisi setup mein jaaye ya sirf dekhne + alert ka rahe | aap bolo | — |

Har kadam ke baad (chart1 ke niyam): `pnpm typecheck` + jo tests chhuye, browser check screenshot ke saath, report:
implemented / browser-verified / pending. Pura `pnpm test` sirf cloud mein. Commit sirf aapke kehne par.

---

## 8. Kaise pata chalega ki sahi soch raha hai (tests)

1. **Parity:** TS = Python, teeno golden sets par.
2. **Look-ahead:** kisi `now` ke baad ki candles kaat do → `now` tak ki reading same. 1D bar 15:30 se pehle nahi dikhe;
   1W bar agle hafte se pehle nahi.
3. **Freeze:** canvas wahi khatam ho jahan parent period shuru hua (15m → pichhla session, D → pichhla ISO hafta,
   W → pichhla mahina).
4. **Lookback:** limits ke andar; history kam → `INSUFFICIENT` aur "history kam" text, kabhi aadha map nahi.
5. **Ladder:** 3 per frame, rung width, chaining nahi, CONFLUENCE ≥ 2 frames.
6. **FORBIDDEN:** map ke kisi text mein trade shabd → test fail.
7. **Setting OFF:** purana Box naksha / scan / watch ka output bilkul same.
8. **Browser:** Replay par ek din: chart par W / D / 15m + ladder + card + chips → screenshots.

---

## 9. Khatre aur dhyan

| Khatra | Kya karenge |
|---|---|
| Decimal vs float ke farak se alag box | integer ticks + parity tests |
| Tick 0.05 hard-coded | instrument master ka tick |
| Corporate action (split / bonus) | map `bnAdjust` wale bars par |
| Special session (Muhurat, Saturday budget) | 1D "15:30" rule chart1 ke session calendar se; test |
| History kam (W ~3 saal, 15m ~22 sessions) | ek baar ka fetch, broker limits ke andar; kam ho to "history kam" |
| "Box" naam teen jagah (⇅ Box card, 📦 Box naksha, structure box) | naya naam (neeche sawaal) |
| Chart par do box system ek saath = confusion | ek waqt mein ek, card par saaf "kaunsa box" |
| Edge na nikle | SM6 ka naap; fail = sirf dekhne / alert ka tool, kisi setup mein nahi |
| Option premium se mix | map sirf stock / index ke chart price par; premium kabhi nahi |

---

## 10. Aapse faisle chahiye

1. **Local chart1 ka access** — do raaste:
   - Claude desktop app → Settings → Claude Code → Remote Control mein folder share karo. (Ho sakta hai us page par
     folder jodne ka option na ho, aur list mein aane ke baad bhi cloud session se kaam na kare.)
   - Ya local se ek branch `local-snapshot` push karo — pehle `git status` dekh lo ki `.env` / tokens commit na hon.
2. **TypeScript port** (sujhaav) ya Python sidecar?
3. Purane 📦 Box naksha ke **saath**, setting ke peeche (sujhaav), ya uski jagah?
4. **Naam:** system ka (sujhaav: "🗺 Map"; ladder = "🪜 Seedhi") aur phases ka (SM-1 … SM7 theek?).
5. **chart1 par branch + push** ki permission — abhi mere paas chart1 ka sirf read access hai.

SM0 (golden export) TRADING repo mein hai; woh chart1 access ke bina abhi shuru ho sakta hai.
