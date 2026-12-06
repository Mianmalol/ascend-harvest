# Option close marks and option market making

**Quoting every option one tick inside the bots adds more P&L than everything else hybrid v2 does.** In official bot-only replays of days 22–36, hybrid v2 plus option quotes of 5 lots a side (`opt_v1`) made 1,564,475 against hybrid v2's 940,588: +623,887, ahead on all 15 days and +551,740 without the best day. Options alone made 628,609. Selling expensive options, the idea that started this study, has no edge under the exchange's daily marks. [Replays](results/replays.csv) · [Figures](../../../plots/options-mm/README.md) · [Earlier options charts](../../../plots/options/README.md)

Claude Code (Opus 5.5) ran this study on December 6, 2026 at Marco's request. All 15 days had been used in earlier research, and the order size was chosen on six of them, so every number here is in-sample. No live submission was made.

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

RESULTS_PLACEHOLDER
