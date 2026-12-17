# 🚀 chart1: stocks scan → 10 ki watch → trade (support + Daily box breakout)

**Tareekh:** 2026-12-16 · **v2** · **Status:** **B1 + B2 + B3 bane** (chart1 branches `claude/breakout-b1`, `claude/breakout-b2`,
`claude/breakout-b3`; neeche "B1 / B2 / B3 ka nateeja"), B4 agla — aapke 16 Dec ke faisle par; neeche "v2" pehle padho.
v1 ke jo hisse v2 se takraate hain, unmein v2 maana jaayega.
**Kiske liye:** aap, aur woh session jo chart1 mein yeh banayega.
**Aadhaar:** TRADING ka map jo chart1 mein aa chuka hai (`CHART1-MAP-PORT-PLAN.md`, T2–T8) aur aapka 📦 Box scan + 10 stock
watch (`docs/soch-naksha/seekh/12_BOX_SCAN_WATCH_PLAN.md`).

---

## v2 — 16 Dec ke badlav (pehle yeh padho)

**Aapke faisle:**
- B0 (purane data par naap) abhi **nahi** — pending. Pehle poora chalta system: B1 → B2 → B3 → B4, PAPER mein.
- 🤖 PAPER auto entry B0 ke bina bhi (sirf PAPER). LIVE ab bhi is plan mein nahi.
- **Retest entry sabse upar.** Breakout ke baad bhi kai din tak dobara entry ka mauka khud dhoondhna.

**Imaandaar baat:** bina naap ke, PAPER ka journal hi pehla saboot hoga — aur 2–4 hafte ke kam trades "paisa banta hai"
sabit nahi karte. B0 baad mein zaroor; LIVE ka sawaal B0 + PAPER dono ke baad hi.

### Retest levels (toot ke baad upar se support) — 5 kism + reclaim

| Priority | Setup | Level | Toota kab maana | Kab tak |
|---|---|---|---|---|
| ⭐⭐⭐⭐⭐ | **Double Support** | do alag kism ke level 0.25 Daily ATR ke andar → ek zone | dono ke apne niyam | — |
| ⭐⭐⭐⭐⭐ | **PWH** (pichhle hafte ka high) | last poore hafte ka high | is hafte ka high ≥ PWH + 0.5 ATR | is hafte |
| ⭐⭐⭐⭐ | **W box top** | Week naksha ke box ka high (daam ke neeche) | Daily close > top + 0.1 ATR | 40 session |
| ⭐⭐⭐⭐ | **D box top** | Daily naksha ke box ka high (daam ke neeche) | Daily close > top + 0.1 ATR | 20 session |
| ⭐⭐⭐ | **PDH** (kal ka high) | kal ka high | aaj ka high ≥ PDH + 0.5 ATR | aaj |
| — | **Reclaim** | upar wala koi level jo toota aur phir wapas upar aaya | §stage dekho | — |

Sab mein: **zone** = level ± 0.1 Daily ATR · **aayi upar se** = toot ke baad high ≥ level + 0.5 ATR · toot ke baad koi
Daily close zone ke neeche nahi (warna 🔴 Failed, ya wapas upar aaye to Reclaim). Saari doori Daily ATR mein.

### Stage — har stock, har level

| Stage | Kab | Kaun dekhta |
|---|---|---|
| WAIT | zone se 1 ATR se zyada upar | scan (list mein nahi) |
| **APPROACHING** (aa raha) | zone ke upar, ≤ 1 ATR — **alert pahunchne se pehle** (≤ 0.5 ATR par) | scan + watch |
| **TOUCH** (chhua) | low zone mein aaya | scan (din ka low) + watch (5m) |
| **REJECTION** | 15m candle zone mein gayi, zone ke upar band hui, candle ke upar wale aadhe mein (neeche wick) | watch (15m) |
| **ENTRY READY** | REJECTION ke baad agli 3 15m candles mein koi close > rejection candle ka high; beech mein zone ke neeche close nahi | watch (15m) |
| **CANCEL** | 15m close zone ke neeche → aaj is level par entry nahi | watch (15m) |
| **RECLAIM** | CANCEL ke baad 15m close wapas zone ke upar → naya setup, phir wahi ENTRY READY niyam; SL dip ke low ke neeche | watch (15m) |

**Sirf chhoone par entry nahi** — reaction (REJECTION + confirm) chahiye. Scan ke paas 15m nahi (har 5 min daam), isliye
woh mota stage deta hai: aa raha · chhua · lauti (din ka low zone mein, daam upar) · toot raha (daam zone ke neeche).
Asli REJECTION / ENTRY READY / CANCEL / RECLAIM sirf watch ke 10 stocks par.

**Neeche se vs upar se:** 🟡 Breakout Coming = daam Daily box ke **andar**, top ki taraf **neeche se** (≤ 1 ATR).
🔵 Retest Coming = daam level ke **upar**, toot ke baad **upar se** wapas support ki taraf.

### 8 lists (📦 Scan tab, ek chip row; 🔵 default khuli)

🟡 Breakout Coming · 🟢 Fresh Breakout (aaj top ke upar, ya pichhle 3 session mein 2 close upar, top se ≤ 1 ATR) ·
🔵 Retest Coming · 🟣 Weekly Support (W box top / PWH) · 🟠 Daily Support (D box top / PDH) · ⭐ Double Support ·
✅ Entry Ready (watch se) · 🔴 Failed (pichhle 5 session mein Daily close support ke neeche, ya breakout wapas box mein).

### Har setup ke saath: Entry · SL · Target · Qty · Risk ₹ (%) · Reward ₹ · R · jagah · fail ka reason

- **Entry:** retest = zone ka top (plan); asli = ENTRY READY candle ka close. Breakout Coming = top + 0.1 ATR.
- **SL:** retest = level − 0.25 ATR (ENTRY READY par wick ke neeche: min(level − 0.25 ATR, wick low − 0.1 ATR)).
  Reclaim = dip ke low − 0.1 ATR. Breakout Coming = top − 0.5 ATR (itna wapas = toot fail).
- **Target:** pehla rok upar — toot ke baad ka sabse ooncha high, ya naksha ka agla Week / Daily level, jo pehle aaye.
  Koi rok nahi = khula aasmaan: aadha entry + 3R par, baaki trail.
- **Qty** = risk ₹ ÷ (entry − SL), neeche round. Risk ₹ ek setting (default ₹1,000 — aap badlo).
- **Gates (✕ reason, row dikhti rahegi):** Week ⬇ `week_against` · risk > 3% `risk_wide` · R < 2.5 `no_room` ·
  kharcha > 0.25R `cost_excessive` · breakout top se 1 ATR se zyada upar `late`. G8 (NIFTY) baad mein — uska data alag se.
- Har number HYPOTHESIS, config mein naam se.

### Watch, alerts, ticket, PAPER — §4–§7 waise hi, in badlav ke saath

- 🤖 seats ka kram: ⭐ Double → PWH → W top → D top → PDH (retest) → Breakout Coming → Fresh. Sirf jinke gate paas.
- Alerts: 📍 aa raha · 👆 chhua · ↩ rejection · ✅ entry ready · ❌ cancel · 🔁 reclaim · 🚀 breakout (Breakout Coming
  wale par 15m close top + 0.1 ATR ke upar). Har alert din mein ek baar.
- B3 ticket draft aur B4 🤖 PAPER: ENTRY READY (aur 🚀) par.
- **Naya kram:** B1 lists → B2 watch + stage + alerts → B3 draft → B4 🤖 PAPER → B0 naap (baad mein) → B5 aapka faisla.

### B1 ka nateeja (16 Dec)

- chart1 ke 📦 Scan tab mein 🚀 Breakout + Retest: 8 list ki chips (🔵 Retest Coming pehle khulti hai), har setup par
  entry / SL / target / share / ₹ risk / reward / R / jagah aur ✕ gate. Setting `breakout` (sirf TRADING map ke saath),
  ✓ Apply se; band = scan bilkul pehle jaisa. "Ek setup ka risk ₹" default ₹1,000. Sirf list — na watch badli, na order.
- ✅ Entry Ready abhi khaali: woh 15m candle se aata hai (B2).
- **Imaandaar baat:** kharcha (delivery ≈ 0.25 %) ke saamne retest ka SL (≈ 0.35 ATR) chhota hai. Daily ATR 2 % wale
  stock par kharcha ≈ 0.36R → ✕. 301 nakli (random-walk) stocks par 147 stock 🔵 list par, unke 182 retest setup mein
  sirf 1 sab gate paas (✕ kharcha 78, jagah 79, Week 24). Gate dheela nahi kiya. Asli market mein kitne paas — B0 batayega; SL / gate badalna aapka
  faisla, naap ke baad.
- Docs: chart1 `docs/breakout-build/README.md`; screenshots `docs/screens/breakout-b1-*.jpg`.

### B2 ka nateeja (16 Dec)

- Watch wale har stock par uske aaj ke zone aur har zone ki stage, **band** 15m candle se: 📍 aa raha (pahunchne se
  pehle) → 👆 chhua (sirf chhoone par BUY nahi) → ↩ 15m zone se lauti → ✅ Entry Ready (agli 3 candle mein 15m close us
  candle ke high ke upar); ❌ 15m close zone ke neeche · 🔁 ek reclaim · ⛔ aaj nahi; 🟡 box top neeche se → 🚀 15m close
  top + 0.1 ATR ke upar. Entry = wahi 15m close · SL = level − 0.25 ATR ya touch ke baad ka low − 0.1 ATR (jo neeche ho).
  09:30–15:00 ke bahar ✅ par ✕ (nayi entry nahi).
- Har event din mein ek alert (app + Telegram), "sirf alert, koi order nahi". ✅ Entry Ready list ab watch se bharti hai,
  paas wale pehle.
- 🤖 Auto seats (setting `autoSeats`, ✓ Apply, max 1–10, sirf 🚀 lists ke saath): subah ek baar ya "Abhi bharo"; ⭐ →
  PWH → W top → D top → PDH → 🟡 → 🟢, **sirf sab gate paas**; 📌 kabhi nahi hilta; 11th stock = sabse neeche wali 🤖
  seat jagah deti hai; 🤖 par ✕ = aaj dobara nahi; restart ke baad wahi seats. 💼 position seat B3 / B4 ke saath.
- **Imaandaar baat:** 750 nakli din (random walk, market nahi) par 450 ✅ / 🚀 aaye, **sirf 45 (10 %) sab gate paas**.
  Din ke ant mein ✅ zone: ✕ jagah 171, risk 54, waqt 17, late 8, kharcha 1, paas 26. Confirmation ki entry zone ke top
  se upar hoti hai, to rok tak jagah ghatti hai (R < 2.5). Gate dheela nahi kiya; B0 batayega asli market mein kitne.
- Docs: chart1 `docs/breakout-build/README.md` (B2 section); screenshots `docs/screens/breakout-b2-*.jpg`.

### B3 ka nateeja (16 Dec)

- Watch par jis zone ka ✅ / 🚀 **sab gate paas** ho, uske neeche 🎫 ticket: `BUY 52 SYN15 · CNC · Carry · entry ≤ 879.09 ·
  SL 860.7 · target 1,110.7 · risk ₹985 · reward ₹12,015 · R 12.2 · backup −10%` aur button **✓ Apply (PAPER)**. Entry ≤ =
  abhi ka daam + 0.05 ATR (pichha nahi); share = risk ₹ ÷ (sabse bura fill − SL), sabse bura fill = entry ≤ + order ke
  reprice tick. Ticket ke daam par har gate dobara.
- ✓ par server sab dobara jaanchta hai: session 09:30–15:00, zone abhi READY + paas, feed LIVE, wahi SL / target jo dikha
  (share kabhi zyada nahi), aur hadein: ek stock ek din ek ticket · stock ka pichhla ticket khula ho to nahi · din mein 3 ·
  5 khule · khule ticketon ka kul risk ≤ 5 × risk ₹. Phir stock ke chart par **PAPER pattern**: BUY CNC Carry, entry daam
  zone ke upar aur ≤ entry, 15m close zone ke neeche = cancel, SL / target stock ke daam par, backup −10 %. PAPER ke alawa
  code mein ban hi nahi sakta. **Kite par koi order nahi.**
- Row par ticket ka haal (⏳ intezaar → 📨 order → 💼 trade mein · 52 @ 878.05 → 🏁 band · trade khatam (SL)), watch ke
  upar hadon ki ginti, ek alert. Ledger DB mein (`boxwatch.tickets`).
- Browser (nakli stock SYN15): ✓ Apply → simulated fill 52 @ 878.05 → chart par 🎫 pattern (PAPER, net ₹ kharche ke baad),
  Positions mein simulated CNC position, Kite account khaali. Test mein daam SL ke neeche = poori exit.
- **Imaandaar baat:** sabse bure fill par share / R naapne se kuch ✅ ✕ ho jaate hain — aapka ₹500 example 503 par paas
  (R 2.66), 505 par ✕ jagah (R 2.03). Gate dheela nahi kiya. CNC stock par broker-side stop nahi (server band = exit
  nahi): PAPER mein farq nahi, LIVE (aapka faisla) se pehle zaroori.
- Docs: chart1 `docs/breakout-build/README.md` (B3 section); screenshots `docs/screens/breakout-b3-*.jpg`.

---

## 0. Aapki baat (16 Dec)

> "me ek invester hu jo unhi stocks me paise lagata hu jo apni ranges bahar nikal kar upper side chalane wale ho ya chal
> chuke ho … tum stocks kaise scan karwate aur trading ke liye stocks kaise chunate aur trade lete small level par turant
> chalane wala ho to uspe dekhte aur trade karte small sl le kar"

> "stocks me invest karne ke liye … ek to wah support par ho aur wah daily box ko nikalne wala ho usme bhi 15 minutes par
> trade dekh kar kahan par lena chahiye"

> "pahle stocks scan karo phir us par hum trade ke liye watching laga de jisme trade milta hai usme trade karenge … automatic
> har 10 par to watching hogi aur me bhi add karu … tum ye final plan bnaoge me usko read karunga"

**Seedhi baat:** haan, yeh is system se banta hai. Teen kadam:

1. **Scan** (roz subah, ~200 F&O stocks): kaunse stock **support par** hain aur **Daily box ke top ke paas** (nikalne
   wale), ya abhi abhi nikle / retest par hain.
2. **Watch** (10 seat): list ke sabse achhe stock **apne aap** watch mein, aur aap **khud bhi** jod sakte ho.
3. **Trade** (sirf watch wale par): 15m candle batati hai **kab** lena aur **SL kahan**. Pehle alert / draft, phir PAPER.

**Ek imaandaar shart:** yeh tarika abhi naapa nahi gaya. T8 mein map ke levels intraday index par fail hue the (yeh alag
cheez hai: stocks, Daily box, kai din ka hold). Isliye **pehla kadam naap (B0)** hai. Naap fail hua to scan aur alert ka
tool rahega, auto trade nahi (jaise T8 ke baad map ke saath hua).

---

## 1. Ek din kaise chalega

| Kab | Kya hota hai |
|---|---|
| Subah 08:45 (ya broker login ke baad) | ~200 F&O stocks ka Week + Daily map (din bhar freeze) → gates G1–G8 → teen list (§3). Watch ki 🤖 auto seats list ke upar wale stocks se bharti hain (§4). |
| 09:15 → 15:30, har 5 min | Sab stocks ka daam (aaj ka 📦 scan jaisa) → list mein haal update. |
| Har 15m close (sirf 10 watch wale) | 15m map naya → entry dekhi jaati hai: **PALAT** (support se palta) ya **NIKLA** (Daily box se bahar) (§5). Mile to alert + ticket ka draft (ya 🤖 PAPER mein trade, §8). |
| Har 5m close (watch wale) | Chhote alerts: support chhua, Daily high chhua, SL ke paas. |
| 15:30 ke baad, Daily close | Khuli position ke niyam (§6): idea tooti? breakout pakka? SL upar khiskao? Kal ki list. |

Yeh sab aaj ke 📦 scan + watch (server par, browser band ho tab bhi) ke upar banega. Aaj ke W list / D list / ★ aur
alerts A1–A5 **waise hi** rahenge; yeh naya hissa unke saath ek alag section hoga.

---

## 2. Kaun sa box kya batata hai

TRADING ka niyam, bas frame bade: **bada frame batata hai KAHAN aur KAUN SA stock; 15m batata hai KAB aur SL KAHAN. 15m
kabhi disha tay nahi karta.**

| Box | Kaam | Kaise |
|---|---|---|
| **Week** | disha aur badi jagah | Week ⬇ (toota) = trade nahi. Agla Week rok = target aur "jagah" ka hisaab. |
| **Daily** | setup | price box ke top ke paas, dabav (higher lows, top baar baar chhua), top = breakout ka level. Daily close = idea sahi / galat. |
| **15m** | timing aur chhota SL | support par 15m palat ya 15m box tod kar Daily high ke upar close = entry. SL 15m box / support ke neeche. |
| **◆ Bada level** (2+ TF ek jagah) | mazboot support | SL iske neeche; iske theek neeche khareedna nahi (rok). |
| **15m SIDE** | 15m ki haalat | ⬆ "upar ka toot tika hai" ho to entry; ⬇ ho to ruko. |

Map ki bhasha (pehle se bani hui, `packages/mtf-map` ka interpreter):

| Haalat | Map ka naam | Is plan mein |
|---|---|---|
| Box ke beech | WAIT | kuch nahi |
| Top ke paas, andar | APPROACHING_UPPER | L1 ka hissa |
| Pehli close top ke upar | BREAK_ATTEMPT_UP | "nikal raha" — pakka nahi |
| 2 close upar | ACCEPTED_ABOVE | breakout pakka → L2 |
| Bahar nikla, phir andar band | BREAKOUT_FAILED | jhootha → list se bahar |
| Nikal kar purane box par laut aaya | PULLBACK / REVISIT | retest → L3 |

---

## 3. List mein stock kaise aata hai (roz subah, scan)

### Gates — har stock, har din (Daily close tak ke data par)

Har gate fail ka **naam** journal mein (TRADING ka niyam #10): mahine baad dikhega kaunsa gate asli kaam kar raha hai.
Is plan ka har number (yahan, §5, §6, §7 mein) HYPOTHESIS hai — config mein naam se rakha jaayega, naap ke baad hi pakka.

| Gate | Sawaal | Fail ka naam |
|---|---|---|
| **G1 Week** | Week saath hai? Week box neeche toota (ACCEPTED_BELOW) ya Week ⬇ = nahi | `week_against` |
| **G2 Top ke paas** | price Daily box ke upar wale hisse mein, top se ≤ 1.0 Daily ATR | `not_near_top` |
| **G3 Dabav** | top ko ≥ 2 baar chhua (0.25 ATR ke andar) · pichhle 2 swing low upar upar · box ≥ 10 din purana · box ≤ 4 ATR chauda | `no_base` |
| **G4 Support** | price ke neeche ≤ 0.5 ATR par support: ◆ bada level (Week + Daily ek jagah) ya Daily higher low. 15m box low sirf watch mein (subah ke scan ke paas 15m data nahi hota) | `no_support` |
| **G5 Risk** | SL = support patti ka low − 0.25 ATR; risk (price − SL) ≤ 3% | `risk_wide` |
| **G6 Jagah** | agla rok (Week rok ya ◆ rok, Daily top ke upar) ≥ 2.5 × risk door | `no_room` |
| **G7 Kharcha** | aana-jaana kharcha ≤ 0.25R (delivery mein risk ≥ ~1%) | `cost_excessive` |
| **G8 Bazaar** | NIFTY 50 ka Daily box pichhle 5 din mein neeche nahi toota (NIFTY 50 index aaj ki scan list mein nahi — uski Daily candles alag se laani hongi) | `market_down` |

### Teen list

| List | Kaun | Gates |
|---|---|---|
| **L1 Support + top ke paas** (aapka mukhya idea) | box ke andar, top ke paas, neeche paas support | G1–G8 sab |
| **L2 Taza nikle** | pichhle 1–3 din mein ACCEPTED_ABOVE, price top se ≤ 1 ATR upar (zyada upar = late) | G1, G5–G8; support = purana top |
| **L3 Retest** | pichhle ≤ 10 din mein nikla, ab purane top ke paas (± 0.25 ATR), koi Daily close wapas andar nahi | G1, G5–G8; support = purana top |

**Kram (ranking):** R (jagah ÷ risk) sabse zyada pehle; barabar ho to dabav (top kitni baar chhua) aur Week saath.
**★** = list mein + neeche ◆ bada level + Week ⬆.

### List se bahar kab

Gate fail · BREAKOUT_FAILED · Daily close support ke neeche · price top se 2 ATR se zyada upar (late) · retest mein Daily
close wapas box ke andar. Row par wajah likhi rahegi ("📉 support toota", "⏳ late").

---

## 4. 10 seat ki watch: apne aap + aap khud

Aaj ki watch mein 10 seat hain, sab aap khud bharte ho (seekh/12 S7: "apne aap bharna — nahi"). **Aapne ab kaha apne aap
bhi ho**, isliye seat teen tarah ki:

| Seat | Kaun bharta hai | Kab hatti hai |
|---|---|---|
| 📌 **Aapki** | aap (list ki row, 📦 card ka "＋ Watch", ya search se) | sirf aap hatate ho |
| 🤖 **Auto** | system, subah ke scan ke baad, list ke upar se (L1, phir L3, phir L2) | agle din ki subah dobara chuni jaati hai; stock list se bahar ho to |
| 💼 **Position** | jis stock mein trade khula hai | trade band hone tak kabhi nahi hatti |

Niyam:
- Auto sirf **khaali** seat bharta hai; aapki 📌 seat kabhi nahi chhoota.
- Aap 11th stock jodo aur koi 🤖 seat ho → sabse neeche rank wali 🤖 seat aapke stock ko jagah deti hai. Saari 📌 / 💼 ho →
  "pehle ek hatao" (aaj jaisa).
- 🤖 stock ko 📌 kar sakte ho (pin).
- Din mein seat nahi badalti (shor kam); sirf subah, ya aap "Abhi bharo" dabao.
- Setting: "Auto seats: band / max __" (default: khaali seats tak). ✓ Apply ke bina kuch nahi badalta.

---

## 5. Trade kab: 15m par entry (sirf watch wale stocks)

Do entry, dono 15m **band** candle par (banti candle kabhi nahi):

| Entry | Kab | SL | Kis list ke liye |
|---|---|---|---|
| **PALAT** (support se palta) | 15m candle support patti mein aaye (low ≤ patti ka top) aur patti ke **upar band** ho, candle ke upar wale aadhe mein; 15m SIDE ⬆ | support patti ka low − 0.25 Daily ATR | L1, L3 (L3 mein support = purana top) |
| **NIKLA** (box se bahar) | 15m close ≥ Daily top + 0.1 ATR, aur 15m ka apna box bhi toota (Daily top ke neeche bana chhota box) | us 15m box ka low − 0.1 Daily ATR | L1 |

Shartein (dono par):
- Entry ka waqt 09:30–15:00 (pehle 15 min ka shor aur aakhri aadha ghanta nahi).
- **Gap:** stock Daily top se 0.5 ATR se zyada upar khule → NIKLA ka peechha nahi; retest (PALAT) ka intezaar.
- Risk phir se gina jaata hai (asli entry par): G5 (≤ 3%), G6 (≥ 2.5R), G7 (kharcha ≤ 0.25R). Fail = trade nahi, wajah ke
  saath.
- Ek stock par din mein ek hi entry. Ek level par fail hua trade usi din dobara nahi (TRADING ki manaahi).
- **Cancel:** 15m close support patti ke neeche → us din watch par entry band ("aaj nahi").

**Ticket** (app ka stock BUY ticket, pehle se bana hua): BUY us stock ke shares, product **CNC** (delivery), holding
**Carry** (ya "date tak"), SL aur target ke saath, aur backup stop (app ka `emergencyDropPct`, SL se neeche). SELL / short
nahi (app mein bana hi nahi).

---

## 6. Trade ke baad: bahar kab

| # | Kab | Kya |
|---|---|---|
| X1 **SL** | price SL chhue | turant bahar. SL hamesha laga rehta hai, kabhi chauda nahi. |
| X2 **Idea toota** | Daily close support patti ke neeche (SL se pehle bhi) | bahar — SL ka intezaar nahi |
| X3 **Jhootha breakout** | nikalne ke baad Daily close wapas box ke andar | bahar |
| X4 **Breakout pakka** | 2 Daily close top ke upar (ACCEPTED_ABOVE) | SL upar: top − 0.5 ATR tak (SL sirf upar jaata hai) |
| X5 **Target** | agla rok (Week rok / ◆ rok) | aadhe shares becho; baaki trail |
| X6 **Trail** | har Daily close | baaki shares: naye Daily higher low − 0.25 ATR ke neeche (sirf upar) |
| X7 **Time stop** | 15 din mein +1R tak nahi gaya | bahar |

---

## 7. Size, kharcha aur hadein

- **Shares** = risk ₹ ÷ (entry − SL), neeche round. 0 aaye = trade nahi (SL kabhi chauda karke size nahi banayenge).
- **Risk ₹ ek trade:** aap tay karo (default capital ka 1%).
- **Hadein:** ek saath max 5 positions · kul khula risk max 5% · 🤖 ke liye din ka max nuksaan ₹ aur hafte ka max nuksaan ₹
  (aapko bharna hoga, Smart Nazar ke 🤖 jaisa) · din mein max 3 nayi entry.
- **Kharcha (delivery):** lagbhag 0.22–0.25% aana-jaana (STT 0.1% kharid + 0.1% bech, stamp, exchange, GST) + DP charge
  har bechne par. **Broker (Kite / Flattrade) ki asli dar se pakka karna hai** — B0 se pehle. Har P&L kharche ke baad hi
  dikhega.

---

## 8. Automatic kitna — teen star (setting, ✓ Apply)

| Star | Kya hota hai | Kab chalu |
|---|---|---|
| **1. Alert** | entry par alert (app + Telegram), link se chart khule — map, support, top, SL, target ke saath | B2 se (default) |
| **2. Draft** | alert ke saath ticket ka draft taiyaar (shares, SL, target, holding) — **✓ Apply aap karte ho** | B3 se |
| **3. 🤖 PAPER** | system khud PAPER mein entry / exit karta hai, journal ke saath, §7 ki hadon mein | B4 se (v2: B0 ke bina — aapka faisla) |

**LIVE:** is plan mein nahi. Main LIVE kabhi chalu nahi karunga; LIVE ka faisla sirf aapka, aur sirf jab naap + PAPER
dono kharche ke baad paas hon.

---

## 9. Misaal (sirf samjhane ke liye, numbers banaye hue)

- **Setup:** Daily box 960–1,000, 15 din purana. 1,000 ko 3 baar chhua; lows 965 → 974 → 982 (dabav). ◆ support 980–985.
  Daily ATR 20. Week ⬆, agla Week rok 1,080. NIFTY theek.
- **Subah scan:** price 990 → G1–G8 paas → **L1**, R ke hisaab se 2nd → 🤖 seat mein.
- **11:15 ka 15m close:** candle 983 tak aayi, 989 par band (upar wale aadhe mein), 15m SIDE ⬆ → **PALAT**.
  - Entry ~990, SL 975 (980 − 0.25 × 20) → risk 15 (1.5%).
  - Kharcha ~0.25% ≈ ₹2.5 = 0.17R ✓. Jagah 1,080 − 990 = 90 = 6R ✓.
  - Risk ₹1,500 → 100 shares. Draft / 🤖 PAPER.
- **2 din baad:** Daily close 1,004, phir 1,011 → **X4**: SL 990 (1,000 − 0.5 × 20), yaani ab entry par.
- **1,080 par:** 50 shares becho (X5); baaki 50 trail (X6).
- **Galat hota to:** price 975 chhuta → bahar, ~₹1,500 + kharcha (X1). Ya Daily close 980 ke neeche → bahar (X2).

---

## 10. Naap — B0 (v2: baad mein, B4 ke baad)

**Sawaal:** L1 / L2 / L3 ke stock, in niyamon se, kharche ke baad paisa banate hain kya — random se behtar?

| Kya | Kaise |
|---|---|
| Data | ~200 F&O stocks ki daily candles, 3+ saal, aur G8 ke liye NIFTY 50 ki bhi. App stocks wala hissa pehle se banata hai: TRADING map ON par 📦 scan `DATA_DIR/boxwatch/daily.json` mein har stock ki ~850 Daily candles rakhta hai (1200 din peeche se). Production wala aaj ka code sirf ~320 rakhta hai, isliye map wali branch chahiye (ya tool khud broker se le). Yeh file aapke laptop / server par banti hai — is cloud machine par broker nahi. Do raaste: (a) aap (ya laptop wala Claude) naap ka tool wahin chalao, ya (b) file ek nayi data branch par bhejo, main yahan chalaun. |
| Niyam | §3, §6 jaise hain, **chalane se pehle likhe** (T8 jaisa) — nateeja dekh kar badlav nahi. |
| Entry (daily data par) | 15m nahi hai, isliye Daily roop: **PALAT-D** = list mein aane ke baad kisi din low support patti mein aaye aur close patti ke upar; **NIKLA-D** = Daily close top + 0.1 ATR ke upar. Dono mein entry **agle din ke open par** (band candle ke baad hi — aage ka data kabhi nahi); G5–G7 us open ke daam par dobara. 15m wali asli entry B4 mein PAPER par naapi jaayegi. |
| Bahar | X1: Daily low SL chhue to SL par — par open hi SL ke neeche khule (gap) to open ke daam par, SL par nahi. Daily close wale (X2, X3, X7) agle din ke open par. X4–X6 jaise §6. Ek hi din SL aur target dono chhue → pehle SL maana jaayega (bura wala hisaab). |
| Kharcha | delivery ka (§7), har trade par |
| Tulna | (1) wahi stock, random din, wahi SL doori; (2) list ke stock, random din (stock chunav vs timing alag) |
| Gate | n ≥ 60 · kharche ke baad ≥ 0 dono halves mein · random se ≥ +0.10R · bazaar ke alag daur (chadhta / girta) mein bhi dekhna |

**Imaandaar baatein:**
- **Survivorship:** aaj ki F&O list purane din par lagana = jo gire aur list se bahar hue woh gayab. Nateeja thoda achha
  dikhega. Random tulna bhi isi list par hogi, isliye "random se behtar" ka hisaab theek rehta hai; par absolute number ko
  kam maanna.
- **Split / bonus:** cache ka 30% gap adjust (`bnAdjust`) wahi lagega. Dividend adjust nahi (chhota asar).
- n 60 se kam aaya to niyam dheele **nahi** karenge — nateeja "pata nahi" likhenge.
- Fail = §8 ka star 3 nahi; lists aur alerts tool rahenge. Ek saath 2 se zyada number nahi badlenge (overfit).

---

## 11. Kadam (v2 kram: B1 → B2 → B3 → B4 → B0 → B5)

| Kadam | Kya | Ho gaya jab |
|---|---|---|
| **B0 Naap** | naap ka tool + tests (chart1, nayi branch, app mein badlav nahi); niyam pehle likhe; report | report: L1 / L2 / L3, PALAT-D / NIKLA-D, gate ke saath; aap padho |
| **B1 Lists** | 📦 Scan tab mein naya section "🚀 Nikalne wale": L1 / L2 / L3, har row par wajah, R, ★; setting ke peeche (OFF = aaj jaisa) | tests (gates, look-ahead nahi, OFF = same), browser screenshot |
| **B2 Watch** | 📌 / 🤖 / 💼 seats, auto bharna, naye alerts (PALAT, NIKLA, PAKKA, RETEST, FAIL), Telegram | tests (seat niyam, ek alert ek baar), browser |
| **B3 Draft** | alert se stock BUY ticket ka draft (CNC, shares, SL, target, holding), ✓ Apply aapka | tests (shares, hadein, kharcha gate), browser |
| **B4 🤖 PAPER** | sirf B0 paas ho to: PAPER mein khud entry / exit, journal, §7 ki hadein; 2–4 hafte | journal: har trade + har "nahi" ki wajah, kharche ke baad |
| **B5 Aapka faisla** | B0 + B4 ki report par: chalu rakho / badlo / band | — |

- Har kadam nayi branch par (map wali `claude/mtf-map-t8` ke upar), pichhle jaisa: typecheck, tests, browser screenshot,
  poora `pnpm test` cloud mein, report: implemented / verified / pending.
- **Production mein aane ke liye** pehle map wali branches (T5–T8) ka merge / deploy chahiye — woh aapka faisla.

---

## 12. Kya nahi hoga

- LIVE order ka koi raasta main nahi kholunga; `LIVE_TRADING_ENABLED` nahi chhuunga.
- Averaging down, nuksaan ke baad size badhana, SL chauda karna, "SL band" ka switch — kuch nahi.
- Short / SELL nahi (app mein bana hi nahi). Index options is plan mein nahi.
- Aaj ke W list / D list / ★ / A1–A5, Quick Setup aur Smart Nazar waise hi.
- `stock-study/` (doosre session ka stock desk) ki koi file nahi badlegi.
- LIVE kabhi nahi (v2 mein 🤖 sirf PAPER, B0 ke bina — aapka faisla). B0 fail ho to 🤖 PAPER bhi band karne ki salah.

---

## 13. Aapke faisle (default ke saath)

| # | Sawaal | Default |
|---|---|---|
| F1 | Style | Investor: CNC delivery, kai din / hafte hold. Intraday (MIS) nahi. |
| F2 | Risk ek trade | capital ka 1% — aap ₹ mein batao |
| F3 | Ek saath max positions / kul risk | 5 / 5% |
| F4 | Watch seats | 10; 🤖 sirf khaali seats bhare; 📌 kabhi nahi chhoota |
| F5 | Entries | dono: PALAT aur NIKLA |
| F6 | Target / trail | agle rok par aadha; baaki Daily higher low ke neeche |
| F7 | Data B0 ke liye | (a) laptop / server par tool chalao, ya (b) `daily.json` data branch par bhejo |
| F8 | Sab numbers (1 ATR, 0.25 ATR, 2.5R, 10 din, 15 din…) | HYPOTHESIS — B0 ke baad hi pakke |

Padh kar jo badalna ho likh do (✎), ya "haan dost B0 shuru kar do".
