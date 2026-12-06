# Option close marks and option market making

**Options v1 nearly doubles hybrid v2 in official bot-only replays: 1,815,912 against 940,588 on days 22–36 (+875,324, ahead on all 15 days, +784,335 without the best day).** It keeps hybrid v2's pricing, quotes every option one tick inside the bots (20 lots a side), and triples the spot, basket and futures quote sizes. Option market making alone, at 5 lots and no other change (`opt_v1`), added +623,887. Selling expensive options, the idea that started this study, has no edge under the exchange's daily marks. [Trader](../../../../strategies/forward-test/harvest_options_v1.py) · [Replays](results/replays.csv) · [Figures](../../../plots/options-mm/README.md) · [Earlier options charts](../../../plots/options/README.md)

Claude Code (Opus 5.5) ran this study on December 6, 2026 at Marco's request. All 15 days had been used in earlier research, and the quote sizes were chosen on six of them (23, 26, 29, 32, 34, 36), so every number here is in-sample. At Marco's request, options v1 was submitted as the Day 37 entry on December 6 at 4:26 PM Eastern ([submission ledger](../../../../submissions/README.md)).

## How the exchange marks options at the close

**Hypothesis, written before the probe.** If the exchange's hidden mark volatility is lower than the quoted implied volatility, a short option is marked at a gain on the day it is sold, and selling CARROT and POTATO options (quoted about 25 vol points above realised volatility on 11 of 15 days) pays.

**Probe.** One official backtest per day bought one lot of every option at its first ask and held it to the close ([probe_options.py](probe_options.py); the runs used [../futures-curve/probe_marks.py](../futures-curve/probe_marks.py), which also buys futures). Close mark = fill price + product P&L / position. The compact marks are in [option-close-marks.txt](results/option-close-marks.txt): per day and series, the parity forward and discount factor of the marks and the call marks by strike (put marks follow by parity to within 0.01).

**Findings.**

- The marks satisfy put–call parity exactly. Their forward equals the forward implied by the closing option midpoints within ±2.1 on all 78 series-days.
- The marks are Black-76 prices with a smile. Their at-the-money volatility differs from the market's closing at-the-money volatility by a series-day amount: mean +1.8 vol points for CARROT, +0.5 for POTATO, +0.2 for BROCCOLI; SD 12.5, 13.6 and 4.5 ([mark-vol.csv](results/mark-vol.csv)). Per strike, mark minus midpoint ranged from −19 to +29 price units.
- The next morning the market's volatility moves toward the mark: next open minus close regressed on mark minus close has r = 0.66 (0.84 BROCCOLI, 0.82 POTATO, 0.44 CARROT). The gap was not predicted by the day's volatility trend (r = 0.07) or by realised minus implied volatility (r = −0.06).

**Decision · selling rich options rejected.** Every day starts flat, so a short option is only ever held from sale to that day's close. Its expected mark-to-market gain is about one day of the volatility premium, 1–2 per lot at the money, while the mark's own volatility surprise moves an at-the-money option by 10–30 per lot. The hidden volatility has no lasting bias below the market's.

## Option market making

**Hypothesis.** Bots trade 26,000–28,000 option lots a day in the archive, about as many as spot crops or futures, against bot quotes 3–15 wide. A quote one tick inside both sides fills before the bots' quotes and earns about half the spread minus one tick per lot. Close marks are unbiased against the market (above), so leftover inventory should cost nothing on average.

**Rule (`opt_v1`).** Hybrid v2 unchanged, plus for every option not expiring today with a two-sided book wider than 2: center = midpoint − 4 × position / 50; bid = min(best bid + 1, int(center − 0.5)); ask = max(best ask − 1, int(center + 0.5) + 1); 5 lots a side, capped by the ±50 limit. Comparator: hybrid v2's official replays from the [futures-curve study](../futures-curve/README.md). Days 22–36. Success: positive summed gain and more than half the days ahead.

**Outcome · passed.** `opt_v1` made 1,564,475 against 940,588: +623,887, ahead on all 15 days (smallest gain +10,478 on day 33, when only the new series traded) and +551,740 without the best day. Options made 628,609: CARROT 280,935, BROCCOLI 225,638, POTATO 122,036. Spot, basket and futures P&L moved by a few thousand a day even though their orders' rules were unchanged, because the bots react to what the trader does. Each lot earned about half the bot spread minus one tick, and 85 of 88 options made money ([per-option table](results/per-option-opt_v1.csv), [figure 3](../../../plots/options-mm/README.md#3-wider-option-spreads-pay-more-per-lot)).

## Quote-size screens

Bots trade a median of 4–5 lots per tick and symbol, but the 99th percentile is 14–29, so the original sizes (5 BROCCOLI, 10 CARROT, 12 POTATO, 4 basket) leave flow on the table ([figure 4](../../../plots/options-mm/README.md#4-bigger-quotes-catch-more-of-each-ticks-flow)). Each screen changes one setting of the previous winner, on days 23, 26, 29, 32, 34 and 36, where hybrid v2 made 412,153.

| Arm | Change | Six-day P&L | Gain vs hybrid v2 | Days ahead of the previous winner |
|---|---|---:|---:|---:|
| `opt_v1` | options, 5 lots a side | 686,443 | +274,290 | 6/6 vs hybrid v2 |
| `opt10` | options, 10 lots | 717,946 | +305,793 | 6/6 vs `opt_v1` |
| `opt20` | options, 20 lots | 730,200 | +318,047 | 5/6 vs `opt10` |
| `opt10_size2x` | options 10 lots; spot, basket and futures sizes doubled | 765,084 | +352,931 | 6/6 vs `opt10` |
| `opt20_size2x` | options 20 lots; sizes doubled | 776,995 | +364,842 | 6/6 vs `opt20` |
| **`options_v1`** | **options 20 lots; sizes tripled** | **785,418** | **+373,265** | **5/6 vs `opt20_size2x`** |
| `opt20_size4x` | sizes quadrupled (days 23, 26, 29 only) | 400,130 | | +689 vs `options_v1` on those three days |
| `opt10_join5` | 5 more lots joined at the bots' price (days 23, 26 only) | 254,894 | | +1,057 vs `opt10` on those two days; dropped |

At triple size a futures quote already reaches or nearly reaches each contract's limit (30, 40, 15), and the fourfold arm's futures P&L was identical, so it changed only spot and basket fills in practice. Two `opt20` runs (days 26 and 29) were halted by the exchange ("Trader.run took longer than 2000ms") while it was overloaded; they were discarded and rerun.

## Options v1 on all 15 days

| Day | Hybrid v2 | `opt_v1` | Options v1 | Gain vs hybrid v2 | Option P&L | Mean CPU µs |
|---|---:|---:|---:|---:|---:|---:|
| 22 | 57,329 | 104,562 | 119,097 | +61,768 | 54,753 | 159 |
| 23 | 51,888 | 124,035 | 142,877 | +90,989 | 88,279 | 132 |
| 24 | 48,248 | 98,126 | 112,310 | +64,062 | 54,453 | 176 |
| 25 | 68,518 | 117,650 | 140,405 | +71,887 | 61,219 | 156 |
| 26 | 66,915 | 114,720 | 128,987 | +62,072 | 50,212 | 149 |
| 27 | 52,484 | 99,996 | 116,177 | +63,693 | 53,276 | 138 |
| 28 | 77,110 | 127,797 | 150,380 | +73,270 | 61,297 | 162 |
| 29 | 68,937 | 110,933 | 127,577 | +58,640 | 52,265 | 132 |
| 30 | 69,769 | 115,628 | 135,156 | +65,387 | 59,748 | 161 |
| 31 | 49,325 | 63,216 | 72,726 | +23,401 | 18,125 | 180 |
| 32 | 74,618 | 111,767 | 127,202 | +52,584 | 40,889 | 142 |
| 33 | 31,689 | 42,167 | 60,621 | +28,932 | 13,052 | 126 |
| 34 | 74,087 | 114,601 | 130,132 | +56,045 | 49,155 | 95 |
| 35 | 73,962 | 108,890 | 123,622 | +49,660 | 42,389 | 100 |
| 36 | 75,708 | 110,387 | 128,643 | +52,935 | 39,068 | 99 |
| **Sum** | **940,588** | **1,564,475** | **1,815,912** | **+875,324** | **738,180** | |

Options v1 by product group: options 738,180 (CARROT 321,407, BROCCOLI 268,279, POTATO 148,494), futures 660,723 (hybrid v2: 622,920), spot crops 321,099 (276,627) and basket 95,638 (40,906). Option P&L was negative only for CARROT on day 31 (−8,137), when the CARROT forward rose 35%. The basket lost on days 23 and 33, as it did in hybrid v2. The exact committed file, run on day 36, reproduced the arm's 128,643.

Mean exchange CPU was 95–180 µs per call against about 42 µs for hybrid v2: the option loop visits 46–88 more books per tick. Reported per-call maxima ranged from 0.3 ms to 66 ms; the large ones occurred while the exchange was slow for every run. Days 25, 27, 28 and 32 of `opt_v1` each lost one tick to a 1.1–1.3 s exchange stall ("orders ignored this tick"); the hybrid v2 thread saw the same stall in Marco's own runs.

## Limits

- **In-sample.** All 15 days were used before, and the sizes were picked on six of them. Days 37 onward are the first fair test.
- **Other players.** Replays contain bots only. On counted days another player quoting options or larger sizes one tick inside would split the flow. Same-price ties go to the player with less CPU time, and options v1 uses 2–4 times hybrid v2's CPU, which could also cost spot and futures ties against fast players.
- **Inventory.** Options v1 ends days holding 475–1,230 option lots in total (sum of absolute positions). They are marked at the hidden close volatility, which adds day-to-day noise but showed no bias.
- **Untested refinements.** The inventory lean strength, a portfolio delta lean (finite-difference deltas from the option chain), and quoting both sides of 3-wide option books were written but not screened before this handoff.

## Handoff

- **Author:** Claude Code (Opus 5.5), December 6, 2026. **Revision:** this branch; trader [harvest_options_v1.py](../../../../strategies/forward-test/harvest_options_v1.py), SHA-256 `faf9118904bae6e5c939c728b166d86433c5cee432527fc8bc342417b69aad36`.
- **Data:** official bot-only backtests of days 22–36, run one at a time from the signed-in exchange page (`POST /algo/api/backtest` with `{code, day}`, the call behind the editor's Run backtest). Arms other than the shipped file were built in the page by string replacement of `OPT_SIZE`, `OPT_SKEW` and `QUOTE_SIZE` in the same source.
- **Per-day results:** [results/replays.csv](results/replays.csv) (P&L by product group, end-of-day absolute option position, option volume, mean and max CPU, rejected batches, tick errors).
- **Reviewer question:** rerun options v1 on days 23 and 31. Do total and option P&L match, and does the day-31 CARROT option loss come from a net option delta carried through the 35% forward rise? If so, the delta lean is the first refinement to test.
