# 🗺 chart1 mein MTF soch — halka raasta: Box naksha + Soch Naksha mein rules

**Tareekh:** 2026-12-14 · **v2** · **Status:** sirf plan. chart1 mein koi code nahi badla.
**Kiske liye:** aap, aur woh session jo chart1 mein ye kaam karega.

**v1 se kya badla:** v1 (13 Dec, commit `1cfb7f0`) ka sujhaav tha ki TRADING ka poora box engine TypeScript mein port ho
(~3,000 statements). Aapne kaha ki dono system rakhe to dikkat aayegi, itna bhaari kyun chahiye, bas chart1 ke map aur
Soch Naksha mein kuch rules jod do. **Ye v2 wahi raasta hai.** Bhaari port ab sirf §9 mein hai, "agar naap kahe" ke liye.

> **⚠ Ye plan chart1 ki GitHub copy par bana hai, aapki local copy par nahi.**
> Padhi gayi: `claude/box-scan-ft` (commit `73e0d7e`, 10 Dec ko deploy hui). Aapka local folder is cloud session ko nahi
> dikhta. chart1 ke notes kehte hain ki bahut kaam local mein uncommitted hai, aur `docs/soch-naksha/seekh/11_BOX_NAKSHA.md`
> + `12_BOX_SCAN_WATCH_PLAN.md` GitHub par nahi hain. Isliye **pehla kadam L0 hai: local copy se milan.** Rules
> `box-naksha.ts` mein judenge; agar aapke local mein woh file badli hui hai, to GitHub par likha code takrayega.

---

## 0. Seedhi baat

| Sawaal | Jawab |
|---|---|
| Ho sakta hai? | Haan, aur abhi ke liye yahi sahi raasta hai. |
| Kitne system? | **Ek.** chart1 ka 📦 Box naksha, apne boxes ke saath ("jahan price sabse zyada ruka"). Usme TRADING ke **soch ke rules** judenge. Chart par do tarah ke box kabhi saath nahi dikhenge. |
| Kaunse rules? | freeze, pakka toot / wapas andar, lookback ki hadd, box ke andar box, 🪜 seedhi (kiski support + ◆ CONFLUENCE), 15m SIDE, 5 soch lines. Soch Naksha (Naksha v2) mein box edges naye level ki tarah. (§3) |
| Kitna code? | ~400 lines + tests (andaza), bhaari port ke ~3,000 statements ki jagah. |
| Kya chhootega? | TRADING ke structure boxes (swing se bane shelves, adaptive window), ek TF ke andar ki hierarchy, frontier ka har-bar record. Boxes TRADING wali tasveer se alag dikhenge; soch ke rules wahi rahenge. |
| Kaunsa box better? | Kisi ne naapa nahi. chart1 ke REPORT_V3 mein zyada level sawaal "doori jaisa" nikle (random walk se behtar nahi). Isliye pehle halka, phir naap (L6). |
| Purana? | Har naya rule ek optional setting ke peeche. Setting nahi = aaj jaisa. Naap ke baad jo haare, uska code hatega. |
| Kya kabhi nahi? | Koi order nahi, LIVE nahi, Quick Setup wahi, chalta setup / watch chupke se nahi badlega, option premium ka koi level nahi. |

---

## 1. TRADING wala itna bhaari kyun hai

- Uska bhaari hissa box **dhundhna** hai: adaptive windows (8…75 bars), stability, shelf / move ki chain, hierarchy
  (parent / child / zone), frontier ka har-bar record, snapshot versions. Ye 1m Bank Nifty research ke liye bana tha,
  audit trail ke saath.
- MTF ki **soch** chhoti hai: `src/mtfmap` ke `bars` + `frame` + `params` + `reader` = ~540 statements.
- chart1 ke paas box dhundhne ka apna tareeka pehle se hai. To wahan sirf soch ke rules chahiye.

---

## 2. Support kiski — boxes ki apni, ya bade TF ki?

**Dono ki.** chart1 aaj bhi 15m view ki support / rok mein 15m + Daily + Week boxes ke edges aur bada level ek list mein
milata hai (`packages/chart-authoring/src/box-naksha.ts:434`, `edgesOf([f, ...bigger], big)`). Daily view mein Daily +
Week, Week view mein sirf Week. Kami ye hai ki "kiski hai" sirf shabdon mein likha hai, na tag, na CONFLUENCE, na wazan.

chart1 ka apna data (REPORT_D0, "doori se" = random walk ka chance):
- deewar (bade TF ka zone) par "sirf pullback": **70% sahi, doori se 45%** → bade box ka edge *jagah* batata dikhta hai;
- "bada UP → top tootega": sirf **44% sahi, doori se 63%** → bade TF ki *disha* se aage ka andaza fail.

Matlab: W aur D batate hain **kahan**, sirf 15m batata hai **kya**. Rule R6 har support par TF tag, CONFLUENCE aur wazan
lagata hai, aur L6 isko naapta hai.

---

## 3. Rules — kya jodna hai, kahan

| # | Rule (TRADING se) | chart1 mein aaj | Kya jodna | Kahan |
|---|---|---|---|---|
| R1 | **Kab dikhe:** W bar hafta poora hone ke baad, D bar din ki close ke baad, 15m close par | ✅ hai: `bnNaksha` pichhle hafte / pichhle din tak ki poori candles hi leta hai | sirf test | `bnNaksha` |
| R2 | **Freeze:** har TF ke boxes parent period ki shuruaat tak ki candles se | ❌ boxes har nayi candle par dobara bante hain (`frameOf` ko aakhri candle); sirf watch ke day levels din bhar ruke | `freezeIndex()`; `frameOf` ko canvas ka aakhri index | `frameOf`, `bnNaksha` |
| R3 | **Pakka toot / wapas andar** (freeze ke baad) | aadha: `pick()` ka LEFT / `leftAt` / `side` (1 close, `buf` paar) | 2 closes (param), toot ki tareekh + edge, "abhi bhi bahar?" | `pick`, `viewOf` |
| R4 | **Lookback ki hadd:** W 52–156, D 60–250, 15m 100–500; chhota TF bade TF ke current box ki shuruaat tak dekhe | fixed: W 52, D 120, 15m 125 | "box kab se" + hadd | `BN_PARAMS.look`, `profOf` |
| R5 | **Box ke andar box:** 15m ⊂ D ⊂ W | ❌ (sirf "bada level": W ka edge D box mein) | `nestOf()` | nayi fn |
| R6 | **🪜 Seedhi:** har rung par TF tag, 2+ TF = ◆ CONFLUENCE | aadha: `edgesOf` + `beyond` (0.15 ATR par jodta hai, naam jodta hai, anchored) | tag, har TF ke 3 edge, CONFLUENCE, wazan | `edgesOf`, `beyond` |
| R7 | **15m SIDE:** UP / DOWN / BACK_INSIDE / NO_BREAK | aadha: `jaa` (swing se), `dir`, `galat` | R3 se SIDE | `viewOf`, `jodOf` |
| R8 | **5 soch lines** | `pos / aayi / jaa / agar / inv` + `jod` | card ke upar 5 lines | nayi fn, `BoxNakshaChip.tsx` |
| R9 | **Shabd ki hadd** | — | 5 lines mein trade shabd nahi (test) | test |
| R10 | **Soch Naksha mein box edges** | ❌ | Naksha v2 mein naye level kinds | `snazar-map.ts` |

### R1 — Kab dikhe (look-ahead)
- W bar = hafta poora hone ke baad; D bar = din ki close ke baad; 15m = apni close par.
- chart1 ka `bnNaksha` ye pehle se karta hai. Sirf test: kisi waqt ke baad ki candles kaat do, us waqt tak ka jawab same rahe.

### R2 — Freeze
- Har TF ka canvas (jis se boxes bante hain) parent period ki shuruaat par khatam:

  | TF | Canvas yahan khatam | Uske baad ki candles |
  |---|---|---|
  | W | pichhle calendar mahine ki shuruaat | live (sirf R3) |
  | D | pichhle hafte (Monday) ki shuruaat | live |
  | 15m | pichhle session ki shuruaat | live |

- Live candles se boxes nahi badalte, sirf R3 (toot / wapas andar) chalta hai.
- **Asar:** kal bani nayi range kal box nahi banegi; agle period mein canvas mein aayegi. Ye stable vs taaza ka chunav
  hai — TRADING stable chunta hai.
- chart1 ka 15m grid already din bhar same ATR rakhta hai (`gridAtr`); R2 usse aage jaakar boxes ko bhi rok deta hai.

### R3 — Pakka toot / wapas andar
- Freeze ke baad, current box ke edge se `buf` (0.1 ATR, aaj wala) paar **2 lagaatar closes** apne TF ki = pakka toot:
  UP / DOWN, tareekh, kaunsa edge. (TRADING `BREAK_CLOSES = 2`; chart1 aaj 1 close leta hai. Number setting mein,
  HYPOTHESIS.)
- Toot ke baad close wapas box mein = **BACK_INSIDE**. Bahar hi hai = "abhi bhi upar / neeche".
- chart1 ka kachcha (chhote TF ki close) waisa hi rahega.

### R4 — Lookback ki hadd
- **W:** jitna mile, 52–156 hafte. 52 se kam = W map nahi, "history kam" (aaj jaisa).
- **D:** W ka current box jab se chal raha hai, utne din; 60–250 ke andar.
- **15m:** D ka current box jab se chal raha hai, utni 15m candles; 100–500 ke andar.
- "Box kab se" = freeze se peeche jaate hue pehli close jo us box ke ± `buf` se bahar thi. **Ye naya niyam hai**
  (TRADING ke box ki apni shuruaat hoti hai, chart1 ke percentile box ki nahi) — HYPOTHESIS, test ke saath.
- History: W ke liye ~3 saal daily (aaj cache `DAILY_KEEP = 320` bars); 15m ke liye ~22 sessions (aaj watch
  `HISTORY_SESSIONS = 5`).

### R5 — Box ke andar box
- 15m ka current box D ke current box ke andar? D ka W ke andar? Sirf price se, chhote TF ke ½ ATR ki chhoot ke saath
  (TRADING jaisa).
- Text: "15m box ⊂ D box ⊂ W box", ya "D box W box ke upar (+X)", ya "15m ka abhi koi box nahi".
- chart1 ka "bada level" (`bigOf`) waisa hi rahega.

### R6 — 🪜 Seedhi (kiski support)
- Har TF ke boxes ke edges, har taraf 3 sabse paas (TF ke hisaab se).
- Rung = jo edges **0.5 × 15m ATR** ke andar hain; 15m na ho (scan) to **0.1 × D ATR** (naya HYPOTHESIS). Anchor =
  sabse paas wala edge, chaining nahi (chart1 ka `beyond` already anchored hai).
- Har rung par: TF tag + naam (`D box low · W neeche wale box ka high`), **2+ TF = ◆ CONFLUENCE**, wazan W = 3,
  D = 2, 15m = 1 (sirf kram ke liye, kuch rokta nahi).

### R7 — 15m SIDE
- R3 se: pichhla pakka toot UP aur price abhi bhi upar = **UP**; DOWN waise hi; toot ke baad wapas andar =
  **BACK_INSIDE**; freeze ke baad koi pakka toot nahi = **NO_BREAK**.
- Aaj ke `jaa`, `dir`, `galat` waise hi rahenge.

### R8 — 5 soch lines (card ke upar)
1. Sabse bada (W): kis box mein / upar / neeche, kitna.
2. Ek neeche (D): kahan + D ka pichhla pakka toot.
3. Box ke andar box (R5).
4. 15m kya kar raha (R7).
5. Kiski zameen, kiski chhat (R6 ka sabse paas floor + ceiling rung).

Banawati udaharan (asli stock nahi):
```
1. Sabse bada (Week): price W box 1,420–1,580 ke andar, neeche se 35% par.
2. Ek neeche (Daily): price D box 1,455–1,510 ke andar. D ka pichhla pakka toot UP tha (25 Nov, 1,452 ke upar),
   price abhi bhi upar.
3. Box ke andar box: 15m box ⊂ D box ⊂ W box.
4. 15m kya kar raha: BACK_INSIDE — 15m ne 1,498 ke upar toda tha, ab wapas andar.
5. Kiski zameen, kiski chhat: neeche 1,455 (D box low · W neeche wale box ka high 1,452) ◆ CONFLUENCE;
   upar 1,510 (D box high).
```

### R9 — Shabd ki hadd
- 5 soch lines mein BUY, SELL, ENTRY, TARGET, STOP, SIZE, LONG, SHORT, EXIT (TRADING ki list) aur "kharido", "becho" nahi —
  test. Card ki purani lines (jaise "CE ki soch") waisi hi rahengi.

### R10 — Soch Naksha mein box edges
- Soch Naksha, Naksha v2 (`snazar-map.ts`) ke zones aur darwaze padhta hai (`snazar-soch.ts` `SnzMapBook` import karta hai).
- Naksha v2 ke `snzLevels` mein naye level kinds: W box high / low (wazan 3), D box high / low (2), 15m box high / low (1) —
  Box naksha ke frozen boxes (R2) se.
- Naksha v2 khud levels ko zones mein jodta hai aur darwaza chunta hai (strength ≥ 4 ya ≥ 2 kinds). To "PDH + D box low"
  jaisa milan apne aap Soch Naksha tak pahunchega. Alag CONFLUENCE code nahi chahiye.
- **Dhyan:** Naksha v2 ke wazan naap (P1) ke saath aaye hain. Naye kinds se zones aur darwaze badlenge, isliye ye
  setting ke peeche (nahi = aaj jaisa) aur L6 mein dobara naap.

---

## 4. Scan → Boxes → 👁 Nazar

```
08:45 IST   📦 Box scan (aaj jaisa: F&O + aapki list, daily cache, bnAdjust)
   │
   ├─ purani W / D / ★ lists ─────────────────────────── jaisi hain waisi
   └─ rules ON: har stock ka W + D map (R2–R6) → nayi list "🗺 Zameen par"
        row: rung, kiski (TF tag), ◆ CONFLUENCE, doori, upar ka pehla rung + room %, galat line
   ▼
Aap 10 tak stock chunte ho (aaj jaisa) → watch
   ├─ 15m map (R2–R4), har 15m close par 15m SIDE (R7)
   ├─ day levels = seedhi ke 2 floor + 2 ceiling rungs (W / D din bhar same)
   ├─ alerts aaj wale (PAR / LAUTI / KACHCHA / PAKKA / ROK), sirf level ki jagah rung
   └─ card mein 5 soch lines (R8) + seedhi
   ▼
👁 "Nazar yahan" chip — har dikhte rung par
   └─ tap → Nazar ki jagah pehle se bhari (band = rung ± buffer) → aap ✓ Apply
      (apne aap kabhi arm nahi, kabhi LIVE nahi. Nazar ke events wahi:
       andar close = ruka · wick bahar + close andar = fake-out · close bahar = faisla)
```

"🗺 Zameen par" list (sab HYPOTHESIS, naam aapka):
- Price kisi W ya D floor rung ke paas: 0.5 D ATR upar tak, 0.25 D ATR neeche tak. (Aaj ki W list yahi 0.5 / 0.25
  **W** ATR se leti hai; yahan rung D ka bhi ho sakta hai, isliye D ATR.)
- Us rung ke box ka pakka toot nahi hua (R3). Disha ka koi filter nahi — D0 mein disha wala andaza fail hua tha.
- "◆ Confluence" = wahi list, sirf CONFLUENCE floor wale.

Nazar ki jagah teen raaston se aa sakti hai, sab ✓ Apply ke saath: chart chip; Smart Nazar Auto jagah mein optional
`MAP` kind (settings `places.sources.MAP`, nahi = band; aapki apply ki hui jagah hamesha jeetegi); box watch alert se
chart par rung highlight. Nazar bharne wala exact function L0 mein local code dekh kar tay hoga.

---

## 5. Phases

| Phase | Kya | Done kab |
|---|---|---|
| **L0 Local milan** | local chart1 padhna: uncommitted kaam, `seekh/11`, `seekh/12`, koi naya scanner; plan update | plan v3; jahan code aur plan alag, aapse sawaal |
| **L1 Freeze + toot + lookback** | R1–R4 `box-naksha.ts` mein, setting ke peeche | tests green (§6 1–4); **setting OFF = aaj ka output bilkul same** |
| **L2 Soch** | R5–R9 | tests green (§6 5–8) |
| **L3 Server** | scan: "🗺 Zameen par"; watch: rung alerts + zyada history | typecheck + tests; setting OFF same |
| **L4 Web** | card mein 5 lines + seedhi; chart par rungs; 👁 chips (✓ Apply) | typecheck + tests + Replay mein browser screenshots |
| **L5 Soch Naksha** | R10 | tests; setting OFF = Naksha v2 bilkul same |
| **L6 Naap** | rungs vs random levels; CONFLUENCE vs akela TF; W / D vs 15m; freeze ke saath vs bina — kharche ke baad | chart1 ka gate (`docs/CLAUDE_SMART_NAZAR_PRO_PLAN.md:398`): n ≥ 60, random se ≥ +0.10R, kharche ke baad ≥ 0, dono halves mein |
| **L7 Aapka faisla** | jo rule pass, woh rahe; jo fail, uska code hate | aap bolo |

Har kadam ke baad (chart1 ke niyam): `pnpm typecheck` + jo tests chhuye, browser check screenshot ke saath, report:
implemented / browser-verified / pending. Pura `pnpm test` sirf cloud mein. Commit sirf aapke kehne par.

---

## 6. Tests

1. **Look-ahead (R1):** kisi waqt ke baad ki candles kaat do → us waqt tak ka jawab same.
2. **Freeze (R2):** canvas wahi khatam ho jahan parent period shuru hua; live candles se boxes na badlein.
3. **Toot (R3):** 1 close bahar = toot nahi; 2 closes = pakka toot; wapas andar = BACK_INSIDE.
4. **Lookback (R4):** hadd ke andar; history kam → "history kam", kabhi aadha map nahi.
5. **Nesting (R5):** andar / upar / neeche / edge ke paar — har case ka fixture.
6. **Seedhi (R6):** per TF 3, rung width, chaining nahi, CONFLUENCE sirf 2+ TF par.
7. **SIDE (R7):** UP / DOWN / BACK_INSIDE / NO_BREAK — har ek ka fixture.
8. **Shabd (R9):** 5 lines mein trade shabd → test fail.
9. **Setting OFF:** Box naksha, scan, watch, Naksha v2 — sabka output aaj jaisa.

---

## 7. Khatre aur dhyan

| Khatra | Kya karenge |
|---|---|
| Boxes TRADING wali tasveer se alag | ye jaan-boojh kar hai: boxes chart1 ke, soch ke rules TRADING ke |
| Freeze se nayi range der se box banti hai | L6 mein "freeze ke saath vs bina" naap |
| "Box kab se" (R4) naya niyam | fixtures + naap |
| Naksha v2 ka purana naap (R10) | setting ke peeche + dobara naap |
| History kam (W ~3 saal, 15m ~22 sessions) | ek baar ka fetch, broker limits ke andar (Flattrade 1 call / s) |
| Local code GitHub se alag | L0 pehle |
| Edge na nikle | L6 fail = sirf dekhne / alert ka tool, kisi setup mein nahi |

---

## 8. Kya NAHI le jaana

- TRADING ka box detector (structure, hierarchy, frontier, micro, adaptive, snapshot) — §9 dekho.
- TRADING ka trade path: setups, risk, sizing, cost gate, exits, PaperBroker, session store, watchdog.
- Python ka ReplayFeed / KiteFeed, `params.yaml` loader, HTML tool.

---

## 9. Bhaari raasta — abhi nahi

v1 ka plan: TRADING ka poora engine TypeScript mein, Python golden JSON se parity tests ke saath (commit `1cfb7f0` mein).
Ise tab sochna jab L6 mein chart1 ke percentile boxes fail hon **aur** lage ki box dhundhne ka tareeka hi kamzor hai.
Tab bhi sirf box detector port karna, poora engine nahi. R1–R9 ke rules tab bhi wahi rahenge.

---

## 10. Aapse faisle chahiye

1. **Local chart1 ka access** — do raaste:
   - Claude desktop app → Settings → Claude Code → Remote Control mein folder share karo. (Ho sakta hai us page par
     folder jodne ka option na ho, aur list mein aane ke baad bhi cloud session se kaam na kare.)
   - Ya local se ek branch `local-snapshot` push karo — pehle `git status` dekh lo ki `.env` / tokens commit na hon.
2. **Pakka toot:** 2 closes (TRADING) ya 1 close (chart1 aaj)?
3. **R10** (Soch Naksha mein box levels) abhi L5 mein, ya L6 ke naap ke baad?
4. **Naam:** list "🗺 Zameen par", ladder "🪜 Seedhi" theek hai?
5. **chart1 par branch + push** ki permission — abhi mere paas chart1 ka sirf read access hai.
