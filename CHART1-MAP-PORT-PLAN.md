# 🗺 chart1 mein TRADING ka mapping system + aapke rules

**Tareekh:** 2026-12-16 · **v4** · **Status:** T1 ✅ (TRADING) · T0 ✅ · T2 ✅ (chart1, nayi branch `claude/mtf-map-t2`) · T3 ✅ (nayi branch `claude/mtf-map-t3`) · T4 ✅ (nayi branch `claude/mtf-map-t4`) · T5 ✅ (nayi branch `claude/mtf-map-t5`, setting `map` ke peeche) · T6 ✅ (nayi branch `claude/mtf-map-t6`, wahi setting; **aapke chart par verify baaki**) · T7 ✅ (nayi branch `claude/mtf-map-t7`, setting `naksha` ke peeche; **aapke chart par verify baaki**) · T8 ❌ **gate fail** (nayi branch `claude/mtf-map-t8`, sirf naap ka tool; §7: map dekhne / alert ka tool rahega, kisi setup mein nahi) · agla: aapka verify aur do faisle (§8 ke neeche), T9 aapke "haan" par.
**Kiske liye:** aap, aur woh session jo chart1 mein ye kaam karega.

**Pichhle versions:**
- v1 (commit `1cfb7f0`): TRADING ka poora engine port, purane Box naksha ke saath-saath.
- v2 (commit `b99b18b`): maine galat samjha tha — chart1 ke apne boxes rakh kar sirf TRADING ke rules.
- v3 (commit `aef7b89`): TRADING ka map hi chart1 ka ek box map, lean port, upar mere likhe rules A–G.

**v4 mein kya badla:** T0 mein aapka local chart1 padha. Aapke apne niyam (`seekh/11_BOX_NAKSHA.md` aur
`seekh/12_BOX_SCAN_WATCH_PLAN.md`) pehle se likhe hain aur production mein bane hue hain. Isliye §2 mein **rules aapke hi
hain**; mere v3 wale A–G unki jagah nahi lenge. Badlega sirf box ka **source**: percentile box ki jagah TRADING ke
structure box.

**Aapka matlab (14 Dec):** *"mujhe TRADING wala mapping system lagana tha, usme rules add karne the."* Saath mein pichhli
baat: dono system rakhe to dikkat, aur itna bhaari kyun. Isliye TRADING ka map hi chart1 ka ek box map banega, utna hi
port hoga jitna map ka output banata hai, aur aapke rules uske upar judenge.

---

## T0 — local chart1 se milan ✅ (14 Dec)

Laptop wale Claude ne local kaam branch `local-snapshot` par push kiya (commit `aa9bb13`, parent `830e4e6`). Maine woh
padha aur GitHub ki branches se milaya.

| Kya mila | Matlab |
|---|---|
| **Do lines hain.** Local folder = `830e4e6` + bina commit ka kaam: doosre session ka stock desk (`apps/server/src/stock-study/*`, apna Flattrade REST), `docs/ek-plan/*`, `seekh/11`, `seekh/12`. Production = `claude/box-scan-ft` (`73e0d7e`, 10 Dec ko deploy, laptop ke `../box-rel` worktree se): Flattrade F1 broker + 📦 Box naksha + box scan + 10 stock watch. | Box naksha, scan aur watch dono lines mein hain. Production wala naya hai (local se port hua: `box-naksha.ts` mein 5 line zyada; `boxscan.ts`, `BoxScanPanel.tsx`, `boxwatch-service.ts` alag; chip aur `naksha/box.ts` same). |
| `claude/box-scan-ft-suite` par poore suite ki report (`73e0d7e`) | typecheck green · 1,730 tests: 1,723 pass, 2 fail (pehle se pata: stock delivery NRML expiry), 5 skip. |
| `seekh/11` aur `seekh/12` | **Aapke rules pehle se likhe aur bane hue:** view V1–V6, jod J1–J5, bada level BL1–BL3, W list W1–W5, D list D1–D4, ★, watch WA1–WA6, alerts A1–A5, aur naye niyam likhne ka dhaancha (11 §7). |
| 12 §11: stock desk se takraav nahi, raasta A (alag `boxwatch` module) | T5 bhi `boxwatch` mein. `stock-study/` ki koi file nahi chhooni. |

**Faisla (aap badal sakte ho):** T2 ka package `packages/mtf-map` bilkul naya hai: koi purani file nahi badalti, bas
`pnpm-lock.yaml` mein ek entry judti hai. Isliye uski branch production line se banti hai: `claude/mtf-map-t2`, jo
`claude/box-scan-ft` se nikli hai. Local line par chahiye to wahi ek commit cherry-pick ho jayega.

---

## 0. Seedhi baat

| Sawaal | Jawab |
|---|---|
| Kaunsa map? | **TRADING ka** — structure boxes, box ke andar box, W / D / 15m, har TF ka freeze, live toot / wapas andar, seedhi (kiski support + ◆ CONFLUENCE), 15m SIDE. Wahi jo TRADING ki tasveer mein dikha. |
| Kitne system? | **Ek.** Purana 📦 percentile Box naksha hatega. Bas ek dum nahi: jab tak naya map aapke chart par verify na ho (T6), purana setting se chalu rahega. Verify ke baad purana code delete (T9). Chart par dono kabhi saath nahi. |
| Bhaari kyun nahi? | Poora TRADING nahi jaayega, sirf woh hissa jo map ka output banata hai (§1). micro, route, corridor, anchors, swings, config loader, replay feed nahi jaayenge. |
| Size | ~2,000 statements (v1 mein ~3,000). |
| Wahi soch kaise rahegi? | Python se golden JSON, TS ka output usse milana (parity tests). Box ka ek bhi id / edge / daam alag = test fail. |
| Rules | **Aapke** (`seekh/11` + `seekh/12`), naye map ke box par (§2). |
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
| `boxes/hierarchy.py` | 393 | ✅ map wala hissa | box ke andar box, origin / exit / role, relations; zone survey (sirf naap) nahi |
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
`BREAK_CLOSES = 2`, `ATR_BARS = 20` …) TS mein Python wali values par, har ek par HYPOTHESIS. `MIN_STEP = 0.05` (tick) →
baad mein instrument master ka tick (har stock ka 0.05 nahi hota). MTF: W 52–156, D 60–250, 15m 100–500 bars; rung width
0.5 × 15m ATR20; ladder 3 per frame. Scan mein 15m frame nahi hota, to wahan rung width 0.1 × D ATR20 — ye naya
HYPOTHESIS hai (TRADING ka reader bina 15m ke chalta hi nahi).

---

## 2. Aapke rules — naye map par

Map batata hai **kahan** (boxes, toot, seedhi) aur **kya** (15m SIDE). Rules aapke hi hain, jaise `seekh/11` aur
`seekh/12` mein likhe hain. Neeche har niyam ke saamne likha hai ki naye map par woh kaise chalega. ⚠ wali lines par
aapka faisla chahiye (§8).

| Aapka niyam | Aaj (percentile map) | Naye map par |
|---|---|---|
| **B1–B8** box banana (11 §1) | 70 percentile, bin 0.1 ATR, look-back W 52 / D 120 / 15m 125 | ❌ hatega. Box TRADING ka: adaptive window, touches, traverses, box ke andar box. Look-back W 52–156, D 60–250, 15m 100–500. Code T9 mein delete. |
| **T1–T5** teen box (11 §2) | abhi wala / toota / upar wala / neeche wala | TRADING ka abhi wala box + pool; upar / neeche = seedhi ke rungs (har frame 3). |
| **F1–F4** freeze (11 §3) | W poora hafta same, D poora din same, 15m har 15m close par naya | ⚠ alag. TRADING: W canvas pichhle mahine tak, D pichhle hafte tak, 15m pichhle session tak frozen; uske baad live frontier har bar par toot / wapas andar / naya box likhta hai. F4 (daam box nahi badalta) dono mein same. |
| **BL1–BL3** bada level (11 §4) | W ka kinara D box ke andar (± 0.25 D ATR) | ⚠ TRADING ka ◆ CONFLUENCE: 2+ TF ke kinare ek rung par (rung width 0.5 × 15m ATR20). |
| **V1–V6** har TF ka view (11 §5) | disha 2-2 swing se, rok, galat line, kachcha / pakka, 👁 watch | ✅ waise hi, naye box par. ⚠ "pakka toot": aapka = apne TF ki 1 close bahar; TRADING frontier = 2 close bahar. |
| **J1–J5** jod (11 §6) | 15m kiske saath | ✅ waise hi; saath mein TRADING ka 15m SIDE aur nesting (15m ⊂ D ⊂ W). |
| **W1–W5** W list (12 §4) | Week support maan rahe | ✅ waise hi; support = TRADING ke W / D floor rungs. |
| **D1–D4** D list + **★** (12 §5–6) | Daily upar rok ≥ 2.5% | ✅ waise hi; rok = pehla ceiling rung (D / W). |
| **WA1–WA6** watch (12 §7) | 10 stock, `boxwatch`, 5 din ki 1m history | ✅ waise hi. 15m frame ko 4–20 session chahiye, to history 5 se ~22 session (§4). |
| **A1–A5** alerts (12 §8) | PAR / LAUTI / KACHCHA / PAKKA / ROK | ✅ waise hi, level = rung; text mein 15m SIDE bhi. |
| **11 §7** naye niyam ka dhaancha | Kab → Matlab → Rok → Galat | ✅ naye niyam isi mein, pehle likhe, phir app mein. |
| **Card** (11 §5 ka aakhri hissa) | har TF: box, abhi, aayi, ja rahi, rok / support, agar–to, galat line, kachcha, watch | ✅ wahi khaane, naye box se bhare. |

**Mere v3 ke teen sujhaav — aapka ✓ chahiye, warna nahi banenge:**
- **👁 Nazar chips** (v3 rule C): sabse paas ke 2 floor + 2 ceiling rungs par "👁 Nazar yahan" chip; tap karne par Nazar ki
  jagah pehle se bhari; aap ✓ Apply. Aapke V6 (toote kinare par 👁 watch) ke saath jud sakta hai.
- **Soch Naksha ko levels** (v3 rule F): rungs ko Naksha v2 mein naye level kinds (W / D / 15m, wazan 3 / 2 / 1), setting
  ke peeche.
- **Shabd ki hadd** (v3 rule G): soch lines mein BUY / SELL / ENTRY / TARGET / STOP / SIZE / LONG / SHORT / EXIT aur
  "kharido", "becho" nahi — test. "CE soch / PE soch" (aapke 11 ke shabd) chalenge.

**"Ek line" wala jawab (support kiski):** dono ki. Seedhi har TF ke box edges ek saath rakhti hai aur har rung par likhti
hai ki kiska hai. chart1 ke REPORT_D0 ke hisaab se bade TF ka edge *jagah* batata dikhta hai (deewar par pullback 70% sahi,
doori se 45%), *disha* nahi ("bada UP → top tootega" 44%, doori se 63%). W / D list mein bhi disha ka daawa nahi, sirf
"dekhne layak".

---

## 3. Kaise — port + golden parity

1. **T1 — TRADING mein export tool** (`tools/mtfmap_golden.py`) ✅ (14 Dec): candles → golden JSON: har frame ka status,
   lookback, freeze, boxes, toot, state, reader ki seedhi + nesting + SIDE + lines; input candles, params, constants,
   decimal context; lean check (micro / route / corridor band = 0 farak). Tarika `MTF-MAP.md` §9 mein.
2. **Golden v2 (T2 ke liye):** file mein ab har bana hua snapshot bhi hai (`snapshots`: TF, canvas ki pehli candle, kitni
   candles, saare nodes aur relations) aur `float_sum`. Sets: TRADING ka synthetic market (W, D, 15m teeno READY) ✅;
   chart1 ki Bank Nifty recording (15m READY; 39 din hi hain, to D aur W INSUFFICIENT) ✅; 2–3 asli stocks ki daily ⏳
   (chart1 ka daily cache `data/` mein hai, jo GitHub par nahi — laptop se chahiye, saath mein kuchh 15m bars).
   **Golden v3 (T3 ke liye):** har snapshot ka live run bhi (`live`): us par sabse lambi live window jo koi reading
   rakhti hai, har candle ki frontier reading (micro ke bina) + interpreter state, aakhir ke finalised / current / left
   node aur pool. `live` hata do to file byte-for-byte v2 hai.
3. **chart1 mein vitest — sab exact:** ids, kinds, daam (Decimal), floats (bit-for-bit), text. v3 mein "daam ±1 tick" tha;
   ab zaroorat nahi, kyunki TS mein bhi Python jaisa Decimal hai.
4. **Number ka hisaab** (T2 mein pakka kiya):
   - Python `Decimal` (28 digit, ROUND_HALF_EVEN) → `decimal.js` (wahi version jo chart1 mein hai, 10.6.0) ka **apna clone**,
     wahi setting. chart1 ka `packages/domain/src/decimal.ts` global decimal.js ko 40 digit / HALF_UP par set karta hai;
     map apna clone rakhta hai aur global ko nahi chhoota.
   - Python 3.12+ ka `sum()` floats ko Neumaier tarike se jodta hai; JS ka seedha jod kabhi aakhri bit alag deta hai. TS
     mein wahi tarika (`pySum`). Golden mein `float_sum: "neumaier"`; purane Python (3.11) ka golden test mana karega.
   - Python `min` / `max` barabari par pehla chunta hai, `sorted` stable hai; `f"{x:,.0f}"` barabari par even ki taraf
     (JS `toFixed` upar ki taraf) — TS mein Python wala.
   - `float(Decimal)` aur Decimal–float tulna dono taraf exact.
5. TRADING ka engine baad mein badla → goldens dobara → chart1 ka test fail → wahi badlav port.

---

## 4. Scan → Boxes → 👁 Nazar

```
08:45 IST   📦 scan (aaj jaisa: F&O + aapki list, daily cache, bnAdjust)
   └─ har stock: daily → W bars → TRADING map ke W + D frame → seedhi
        → W list (W1–W5) + D list (D1–D4) + ★, aaj jaise
   ▼
Aap 10 tak stock chunte ho (aaj jaisa) → watch (WA1–WA6)
   ├─ 15m frame (100–500 bars = 4–20 sessions), har 15m close par SIDE
   ├─ seedhi = W + D rungs (din bhar same) + 15m rungs
   ├─ alerts A1–A5 rungs par
   └─ chart: W / D / 15m boxes, box ke andar box, seedhi; card (11 §5 ke khaane)
   ▼
(aapke ✓ par) 👁 "Nazar yahan" chips → ✓ Apply. Apne aap kabhi arm nahi, kabhi LIVE nahi.
```

**History:** W frame ko pura lookback (156 hafte) chahiye to ~3 saal daily; aaj cache `DAILY_KEEP = 320` bars. 15m frame
ko canvas ke 4–20 sessions + pichhla session + aaj; aaj watch `HISTORY_SESSIONS = 5` (minimum ke kinare par) → ~22.
Flattrade 1 call / s; zyada history sirf pehli baar.
**T5 mein kiya:** setting `map` par daily 1200 din peeche se ek baar (`deep` cache, 850 bars tak; OFF wala 400 din / 320
bars waisa hi). Watch: Kite se 15 sessions ki 1m (`ensureHistory` 15 se zyada nahi deta), to 15m canvas 14 session tak,
~22 nahi. Flattrade par `ensureHistory` nahi chalta: wahan sirf warm-up (default 3 sessions, `KITE_WARMUP_SESSIONS`),
aur 15m map ko pichhle 5 sessions + aaj chahiye, to wahan 15m "history kam" rahega (T6 se pehle aapka faisla).
**T6 mein:** jawab nahi aaya, to default rakha: Flattrade par koi extra 15m history nahi. Chart ka map bhi Kite par hi 15
sessions mangata hai (15m 6 sessions se kam ho to, ek baar). Faisla ab bhi aapka.

**Speed (naapa, Python, synthetic, ek stock):** W 0.01 s, D 0.02 s, 15m 0.2 s. 200 stocks × (W + D) ≈ 6 s; 10 watched ×
15m har 15m close par ≈ 2 s. TS par T5 mein dobara naapna.
**T5 mein naapa (TS, is cloud machine par, 850 daily bars):** ek stock ka W + D card ~430 ms (200 stocks ≈ 86 s CPU,
subah 08:45 par ek baar, har stock ke baad saans); har round ka pricing ~1.7 ms / stock (200 ≈ 0.33 s); memory ~72 KB
/ stock (200 ≈ 14 MB). Watch: pehli reading ~0.84 s, 15m close par avg ~130 ms (max ~360 ms), sirf 5m close par ~6 ms.
Python se dheema (profile: CPU ka ~78% decimal.js ke hisaab mein), par scan din mein ek baar banta hai aur market khulne
se pehle khatam.

---

## 5. Phases

| Phase | Kya | Done kab |
|---|---|---|
| **T0 Local milan** ✅ | local chart1 (`local-snapshot`) padha, production line se milaya, aapke niyam (11, 12) mile | plan v4 — **ho gaya** |
| **T1 Golden export** (TRADING) ✅ | `tools/mtfmap_golden.py` + lean check test; golden sets (2 bane, teesra asli daily ke baad) | Python tests green — **ho gaya, 21 naye tests** |
| **T2 Boxes** ✅ | adaptive, structure, hierarchy, snapshot (core) → `packages/mtf-map`, branch `claude/mtf-map-t2` | har golden snapshot ka parity green — **ho gaya: 28 snapshots bit-for-bit, 63 tests** |
| **T3 Live** ✅ | frontier (micro ke bina), interpreter (core) → branch `claude/mtf-map-t3` (T2 ke upar) | toot / state ka parity green — **ho gaya: 28 live runs (1,238 candles) + 240 READY frames, har candle Python jaisa** |
| **T4 MTF + soch** ✅ | bars, frame, reader, card ki lines (Hinglish), shabd test; scan ke liye bina 15m ki reading (price = quote) → branch `claude/mtf-map-t4` (T3 ke upar) | reading parity + look-ahead + shabd tests green — **ho gaya: 120 readings + 96 scans Python jaisi, line for line; har card par V1–V6 aur shabd; card mein 11 jaan-boojh ki galtiyan, sab pakdi** |
| **T5 Server** ✅ | W / D list + ★ + watch + A1–A5 naye map par, `boxwatch` mein, setting ke peeche (nahi = purana Box naksha) → branch `claude/mtf-map-t5` (T4 ke upar) | typecheck + tests; setting OFF = aaj ka output bilkul same — **ho gaya: OFF par purane box tests bina badle green, OFF → ON → OFF par rows wahi; ON par rows, levels aur alerts asli server (fake Kite) par; W1–W5 / D1–D4 har row par dobara gine** |
| **T6 Web** ✅ | chart par W / D / 15m boxes + seedhi + freeze line, card, setting ka switch (✓ Apply) → branch `claude/mtf-map-t6` (T5 ke upar); 👁 chips nahi (#5: abhi nahi) | typecheck + tests + Replay mein browser screenshots; **aap apne chart par verify karo** — **ho gaya: typecheck, tests, browser (fake Kite + History Replay, desktop + phone 375); aapka verify baaki** |
| **T7 Soch Naksha** ✅ | (✓ mile to) rungs Naksha v2 mein, setting ke peeche → branch `claude/mtf-map-t7` (T6 ke upar); setting `naksha` (sirf `map` ke saath); 👁 Nazar yahan chips | tests; setting OFF = Naksha v2 bilkul same — **ho gaya: OFF par har close ka view, zones aur poori stream (PRO + Soch) same; ON → OFF = kabhi ON nahi jaisa; ON par map ke levels, look-ahead nahi; browser (fake Kite + History Replay, desktop + phone 375); aapka verify baaki** |
| **T8 Naap** ❌ | rungs vs random levels; CONFLUENCE vs akela TF; W / D vs 15m — kharche ke baad → branch `claude/mtf-map-t8` (T7 ke upar), sirf dev tool `scripts/mtfmap-naap.mts` + tests, app mein koi badlav nahi | chart1 ka gate (`docs/CLAUDE_SMART_NAZAR_PRO_PLAN.md:398`): n ≥ 60, random se ≥ +0.10R, kharche ke baad ≥ 0, dono halves mein — **ho gaya: gate fail.** Map ki lines akele: palat −0.17 (n 268), tod −0.17 (n 324), random lines se behtar nahi (−0.09 / −0.05); W / D lines n 6–14, CONFLUENCE n 30 / 33. Darwazon mein 📦 levels: A1 + Auto Pattern −0.08 → −0.06. Isliye §7 |
| **T9 Purana hatao** | aapke "haan" ke baad percentile Box naksha ka code delete, setting hata kar naya map default | tests green; ek hi system |

Har kadam ke baad (chart1 ke niyam): `pnpm typecheck` + jo tests chhuye, browser check screenshot ke saath (T2–T4 mein
UI nahi hai), report: implemented / browser-verified / pending. Pura `pnpm test` sirf cloud mein. chart1 par sirf nayi
branch; koi chalti branch nahi badlegi, merge / deploy aapke kehne par.

---

## 6. Tests

1. **Parity:** TS = Python, saare golden sets par (T2: har snapshot; T3–T4: har reading).
2. **Lean:** micro / route band karke Python ka output same (TRADING mein test).
3. **Look-ahead:** kisi `now` ke baad ki candles kaat do → `now` tak ki reading same. 1D bar din ki close se pehle nahi,
   1W bar agle hafte se pehle nahi.
4. **Freeze:** canvas wahi khatam jahan parent period shuru hua (15m → pichhla session, D → pichhla hafta,
   W → pichhla mahina).
5. **Lookback:** hadd ke andar; history kam → "history kam", kabhi aadha map nahi.
6. **Seedhi:** 3 per frame, rung width, chaining nahi, CONFLUENCE sirf 2+ TF par.
7. **Aapke niyam:** W1–W5, D1–D4, A1–A5 ke aaj wale tests naye map par bhi (sharten, aage ki candle na dekhe, ek alert
   ek baar).
8. **Shabd:** soch lines mein trade shabd → test fail.
9. **Setting OFF:** scan, watch, card, Naksha v2 — sab aaj jaisa.

---

## 7. Khatre aur dhyan

| Khatra | Kya karenge |
|---|---|
| Decimal vs float se alag box | decimal.js clone (Python jaisa), `pySum`, parity tests exact |
| Tick 0.05 hard-coded | instrument master ka tick |
| Corporate action (split / bonus) | map `bnAdjust` wale bars par |
| Special session (Muhurat, Saturday budget) | 1D visibility chart1 ke session calendar se; test |
| History kam | ek baar ka fetch, broker limits ke andar; kam ho to "history kam" |
| Watch alerts ka text badlega (naye boxes) | setting ke peeche; aap verify karke switch karo |
| Edge na nikle | T8 fail = map dekhne / alert ka tool rahe, kisi setup mein nahi — **T8 mein yahi hua (16 Dec): lagu** |
| Do lines (local / production) | T2 sirf naya package; T5+ production line par, aapke kehne par local mein cherry-pick |

---

## 8. Aapse faisle chahiye (default ke saath)

| # | Sawaal | Default (aap na bolo to) |
|---|---|---|
| 1 | Freeze: aapka F1–F3 (W hafta bhar, D din bhar, 15m har 15m close) ya TRADING wala (pichhle mahine / hafte / session tak frozen + live frontier)? | TRADING wala — "TRADING wala mapping system" yahi hai |
| 2 | Bada level (BL1–BL3) ki jagah ◆ CONFLUENCE, naam "Bada level" rakh kar? | haan |
| 3 | "Pakka toot": aapka V4 (apne TF ki 1 close) ya TRADING (2 close)? | alerts A3 / A4 mein aapka V4; chart par map ka toot (2 close) alag naam se |
| 4 | T5 se aage kis line par: production `claude/box-scan-ft` ya local? | production (scan + watch wahin chalte hain) |
| 5 | v3 ke sujhaav: 👁 Nazar chips, Soch Naksha levels | aapne "T7 shuru kar do" kaha → T7 mein bane, setting `naksha` ke peeche (default OFF) |
| 6 | Purana Box naksha: T6 mein aapke verify ke baad delete (T9)? | haan, aapke "haan" ke baad hi |

T0 se T8 ho gaye (T8 = naap, gate fail). T2: TRADING ka box engine TypeScript mein (`packages/mtf-map`, branch `claude/mtf-map-t2`);
dono golden files ke saare 28 snapshots bit-for-bit same. T3: live frontier + interpreter (branch `claude/mtf-map-t3`);
har live run ki har candle aur har reading ka har READY frame Python jaisa. T4: teen frame, reading, scan (bina 15m)
aur Hinglish card (branch `claude/mtf-map-t4`); har reading aur har scan Python jaisa, line for line. T5: server ka
📦 box scan aur 10 stock watch naye map par, setting `map` ke peeche (branch `claude/mtf-map-t5`, production line
`claude/box-scan-ft` ke upar, #4); setting nahi = purana Box naksha, bilkul waisa hi. T6: chart par W / D / 15m boxes,
seedhi aur freeze line, 📦 card, aur setting ka switch (✓ Apply) — branch `claude/mtf-map-t6`; setting OFF par chart,
card, scan sab aaj jaisa; ON par chart par sirf naya map (kabhi dono nahi). Agla: **aap apne chart par verify karo**
(📦 card ya 📦 Scan tab mein "TRADING map" → ✓ Apply); phir #5 (👁 chips, Soch Naksha) ka sawaal; T7 aapke kehne par.
T7 (aapke "T7 shuru kar do" par): map ki seedhi ke Week / Daily / 15m kinare Smart Nazar ke 📍 Naksha v2 (aur 🧭 Soch)
mein naye levels (wazan 3 / 2 / 1), alag setting `naksha` ke peeche (sirf `map` ke saath, ✓ Apply), aur 📦 card mein
👁 Nazar yahan chips (tap = Smart Nazar ki jagah ka draft, ✓ Apply ke bina kuch nahi) — branch `claude/mtf-map-t7`;
setting OFF par Naksha v2, Soch, scan, watch, card sab aaj jaisa. Agla: **aap apne chart par verify karo** (📦 card →
"TRADING map" ✓ Apply → "📍 Smart Nazar: + TRADING levels" ✓ Apply; Smart Nazar PRO chalu ho); phir T8 (naap).
T8 (aapke "T8 shuru kar do" par): naap ka dev tool `scripts/mtfmap-naap.mts` (app mein koi badlav nahi) — branch
`claude/mtf-map-t8`. NIFTY 50 + NIFTY BANK, 160 din ki 1m candles (2026-03-09 … 10-30; 20 warm-up, 140 naape) aur 2020
se daily; map waise hi padha jaise T7 ka server padhta hai; niyam pehle likhe, phir chalaya. **Nateeja: gate fail.** Map
ki lines akele trade nahi deti (palat −0.17, tod −0.17 net R ek trade; random lines −0.09 / −0.05), Week / Daily lines
din mein shayad hi chhooti hain, aur Naksha v2 ke darwazon mein jodne se A1 + Auto Pattern −0.08 se −0.06 (gate se
door). Isliye §7: **map dekhne / alert ka tool rahega, kisi setup mein nahi**; setting `naksha` OFF hi rahe. Badi baat
T8 ke bahar: P1 ke ON setups (A1 + Auto Pattern) P1 ke apne 39 din par +0.17, baaki 101 din par −0.16. Agla: aapka
verify (T6 / T7) aur do faisle (neeche); T9 aapke "haan" par.

**T8 ka nateeja aur aapke faisle:**

| Kya | Kaise |
|---|---|
| Data | aapki local-snapshot branch ki soch-replay `hist-*.json` (160 din, 1m; recorded Kite candles se 39 overlap din bilkul same) + `daily.json` (2020 se) |
| Map padhna | T7 ke server jaisa: har 15m bucket ke shuru par, Week / Daily us din se pehle ki daily par, 15m sirf band candles par (500); naya map = reuse wala map (check kiya) |
| T8a: lines akele | Naksha v2 ki apni yaad (HELD = palat, BROKEN = tod), har line ka din ka pehla event; P1 ka window / gap / SL / manager v2, T2 = 2R; kharcha NIFTY 3 / BANK 8 pts; tulna random waqt aur random levels (map ki lines ± 0.5–2 ATR khiska kar, 8 duniya) |
| T8a nateeja | palat n 268 −0.17, tod n 324 −0.17; random levels −0.09 / −0.05 (edge −0.08 / −0.11). Palat ka hissa map 43.6 %, random 42.8 %. Week n 12 / 6, Daily n 10 / 14, 15m n 246 / 304, CONFLUENCE n 30 (−0.07) / 33 (+0.03). Wazan 3 / 2 / 1 ko sahara nahi, badalne layak bhi kuch nahi |
| T8b: darwaze | P1 ke setups Naksha v2 ke darwazon par, apne levels vs apne + 📦: A0 −0.07 → −0.08, A1 +0.02 → −0.01, Auto Pattern −0.12 → −0.09, A1 + PAT −0.08 → −0.06. Koi row paas nahi |
| Kamzor darwaza (T7 ka sawaal) | 📦 se bana kamzor darwaza: A1 −0.17 (n 75), Auto Pattern +0.05 (n 131), dono −0.03. Milajula; map setup se bahar hai, isliye darwaza niyam aur `MZ_KINDS` waise hi |
| Tool sahi hai? | P1 ke apne 39 din par P1 ke aakhri check (`pro-plan-check-2026-10-29.txt`) jaisa, har setup ka n aur net bilkul same (A1 97 · +0.249, PAT 196 · +0.148) |
| **Faisla 1 (aapka)** | setting `naksha` ka kya: OFF hi rehne do (default), ya switch hata do? Main ne kuch nahi hataya |
| **Faisla 2 (aapka)** | P1 ke ON setups (A1 + Auto Pattern): 160 din mein P1 ke 39 din par +0.17 (n 315), baaki 101 din par −0.16 (n 954). Auto PAPER / LIVE se pehle naye (forward) data par phir naapna — Smart Nazar mein maine kuch nahi badla |

**T7 ke faisle (mere; aapke ✓ ke liye; wazan HYPOTHESIS, T8 naapega):**

| Kya | Kaise |
|---|---|
| Setting | BoxWatch ki alag setting `naksha`, sirf `map` ke saath (bina map 400); map OFF to yeh bhi OFF. `map` mein hi nahi milaya, taaki jo map chala rahe hain unka Naksha v2 chupke se na badle. Smart Nazar ki settings / jagah ki book mein koi nayi key nahi (unka schema strict hai) |
| Levels | har 15m bucket ke shuru par map padha (Week / Daily us din se pehle ki daily par, 15m sirf band candles par); seedhi ke har rung mein har frame ka ek level (us frame ka daam ke paas wala kinara); naye kinds `MAPW` / `MAPD` / `MAP15`, wazan 3 / 2 / 1, naam "📦 Week / Daily / 15m box" |
| Darwaza | Naksha v2 ka niyam nahi badla (taaqat ≥ 4 ya ≥ 2 alag kinds). Isliye 📦 15m (wazan 1) kisi akele apne level ke paas aaye to bhi darwaza ban jaata hai — replay mein dikha ("IB low + 📦 15m box", taaqat 2). T8 mein dekhna; chahein to 📦 ko kinds ki ginti se bahar rakh sakte hain |
| Soch | wahi zones padhta hai; `MZ_KINDS` nahi badle: sirf 📦 wala darwaza LEVEL, PDH / PDL / hafte ka MAZBOOT jaisa pehle |
| Sirf PRO | asar sirf Naksha v2 (PRO) par; Smart Nazar / PRO OFF par source poocha hi nahi jaata |
| Kharcha | ek bucket padhna ≈ 100–250 ms (15m frontier dobara); rebuild mein din ke bucket pehle se padhe jaate hain, har ek ke baad saans; live mein har 15m bucket par ek padhai. OFF par koi naya `await` nahi |
| 👁 chips | 📦 map card mein, jab Smart Nazar isi chart ko padh raha ho: 2 paas ke rok + 2 support. Tap = nayi USER jagah ka draft (band = rung ke kinare, kam se kam ± 0.3 ATR5; 1% se chauda ho to daam ± 0.3 ATR5; upar Resistance / neeche Support; aaj tak); sheet khulti hai, ✓ Apply aapka |
| Flattrade | jawab nahi aaya, default wahi: koi extra 15m history nahi |

**T6 ke faisle (mere; aapke ✓ ke liye):**

| Kya | Kaise |
|---|---|
| Map kahan banta hai | server par (`GET /api/boxscan/map`), ek hi code: Week ko scan wali deep daily milti hai, browser par decimal.js ka bojh nahi |
| Week / Daily | abhi ka box ek patti: jahan se shuru hua wahan se chart ke daayein kinaare tak |
| 15m | har box apni asli chaudai mein; abhi wala bhara, purane dashed; tag sirf abhi wale par |
| Seedhi | daam ke upar 3, neeche 3 sabse paas ke rung; ◆ Bada level (2+ TF) mota dashed |
| Tag | sab baayein kinaare par (naye candles daayein saaf), chips / + CE / logo se bahar; jo level unke peeche ho uski sirf line |
| Freeze line | "frozen \| 15m live" — 15m ka live hissa yahan se (pichhle session ki shuruaat) |
| Daily / weekly chart | 15m nahi (ek candle ke andar hota hai); card mein rehta hai |
| History Replay | asli index ki deep daily, replay ke din se pehle tak (aage ka kuch nahi) |
| Card ke neeche | "Map ka toot 2 close par maana jaata hai; alert aapke V4 niyam se. Sirf soch — trade ka niyam nahi." (#3) |

**T4 ke card ke faisle (mere; aapke ✓ ke liye, sab `CARD_PARAMS` mein HYPOTHESIS):**

| Khaana | Kaise bhara |
|---|---|
| Box | map ka abhi wala box. Apne TF ki 1 close box ± 0.1 ATR ke bahar = "toota" (aapka V2 / V3, #3); map ka toot (2 close) `Map:` line mein alag naam se |
| % waqt | frame ki candles mein se kitno ki close box ke andar thi |
| Rok / Support | map ki seedhi, sirf apne aur bade TF ke kinaare; 2+ TF ek rung mein = "Bada level" (#2); kam pade to 2-2 swings |
| Paas ke levels ek | production ke 0.15 ATR ki jagah seedhi ka rung (0.5 × 15m ATR; scan mein 0.1 × daily ATR); swings ab bhi 0.15 ATR par ek |
| Daam | reading ka daam: aakhri 15m close (scan mein quote) |
| Kachcha / Galat | chhote TF ki close: Week ← Daily, Daily ← 15m, 15m ← 5m. 5m optional; na mile to 15m ka Kachcha / Galat khaali, card yahi likhta hai |
| Haal ke shabd | map ke status (`WAIT`, `BREAK_ATTEMPT_UP`, …) ka Hinglish mera likha hai |

**T5 ke faisle (mere; aapke ✓ ke liye; numbers seekh/12 ke default, production jaise, HYPOTHESIS):**

| Kya | Kaise |
|---|---|
| W1 support | Week ka sabse ooncha level (seedhi ka rung jismein Week ka kinaara ho; Daily ka bhi ho to "Bada level W + D") jo pichhle hafte ki close par ya neeche ho, aur price se 0.25 Week ATR se zyada upar na ho |
| W2–W4 | production jaise: 8 hafte, 1 Week ATR upar se aayi; 0.5 ATR paas; is aur pichhle hafte koi close support − 0.1 ATR ke neeche nahi |
| W5 rok | price ke upar pehla Week level (support + 0.1 ATR se upar); map mein na ho to Week ka swing high |
| D list | Daily card ⬆ aur galat nahi; rok = card ka pehla Rok ⬆ (jagah ≥ aapka minimum); galat line = card ki; R = jagah ÷ risk |
| Din ke levels | Daily card kal ki close par: 2 support + 2 rok, din bhar fixed |
| Alerts | zone ± 0.1 Daily ATR; A2 LAUTI ko 15m ⬆ aur Daily ya Week ⬆ chahiye (poori reading ka card); har text mein 15m SIDE |
| History | daily 1200 din → 850 bars; watch 15 sessions (Kite ki hadd) |
