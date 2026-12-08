# Option marks and option market making

Four figures from the December 6 options study: how the exchange values options at the close, how much options v1 adds over the live hybrid v2, which options pay, and why larger quotes catch more of the bots' flow. All use bot-only days 22–36, which earlier research had already used. [Study, rules and results](../../hypotheses/derivatives/options-mm/README.md) · [Earlier options figures](../options/README.md) · [Plot gallery](../README.md)

## 1. The close mark uses a hidden volatility

![Left: at-the-money volatility inside the exchange's option close marks against the market's closing at-the-money implied vol, one dot per crop, series and day; dots straddle the diagonal. Right: the next morning's change in market vol against the close gap; points rise left to right with r = 0.66.](mark-vol.png)

**Expected.** Written before the probe: the mark uses one flat volatility below the market's (CARROT and POTATO quotes sat about 25 vol points above realised volatility), so short options would be marked at a gain.

**Observed · a departure.** The marks have a smile, use the options' own parity forward (within ±2.1), and their at-the-money volatility straddles the market's: mean gap +1.8 (CARROT), +0.5 (POTATO), +0.2 (BROCCOLI) vol points, SD 12.5, 13.6 and 4.5 across 26 series-days each. The next morning the market's volatility moves toward the mark (r = 0.66).

**Possible explanations.** The simulation may carry a hidden volatility state that it uses for fair value and that the quoting bots track with a lag. Or the mark may average the bots' own reference vols over the last ticks. A probe that closes the same lots at a fixed tick before the close would separate the two.

**Trading use.** None directly. The gap has no lasting sign, and every day starts flat, so selling expensive options earns about one day of premium (1–2 per lot) against 10–30 per lot of mark noise.

**Reproduce.** `python3 research/hypotheses/derivatives/options-mm/analyze_marks.py data/raw/round_3 research/hypotheses/derivatives/options-mm/results`, then `python3 research/plots/options-mm/plot_markvol.py research/hypotheses/derivatives/options-mm/results/mark-vol.csv research/plots/options-mm/mark-vol.png`

## 2. Option market making adds P&L on every day

![Top: daily official replay P&L of hybrid v2 and of options v1; options v1 is higher on all 15 days. Bottom: option P&L by crop and day.](daily-pnl.png)

This figure stays as the record of the two-trader comparison. All nine traders built since are compared on the same 15 days, on the earlier days with players and on Day 37 in the [nine-trader figures](../order-flow/README.md#5-how-do-all-nine-traders-compare-day-by-day).

**Expected.** Written before the replays: if bots take option quotes as often as spot and futures quotes, a quote one tick inside on every option adds roughly as much as a spot crop, tens of thousands a day.

**Observed · consistent, and larger than expected.** Options v1 (option quotes of 20 lots plus three times hybrid v2's other quote sizes) made 1,815,912 against hybrid v2's 940,588 in official bot-only replays: +875,324, ahead on all 15 days. The smallest gains came on day 31 (+23,401), when the CARROT forward rose 35% and CARROT options lost 8,137, and on day 33 (+28,932), when the expiring series were not quoted. Options made 738,180 of the gain; the larger spot, basket and futures quotes made the rest.

**Possible explanations.** The bots' option flow is about as large as their spot or futures flow and nobody else quotes inside it in a bot-only replay. On counted days other players may compete for the same fills, so the replay gain is an upper bound. A counted-day comparison of options v1's option fills with these replays would measure how much of the flow survives.

**Reproduce.** `python3 research/plots/options-mm/plot_daily.py research/hypotheses/derivatives/options-mm/results/replays.csv options_v1 research/plots/options-mm/daily-pnl.png`

## 3. Wider option spreads pay more per lot

![P&L per lot of each of 88 options against its average bot spread, dot area proportional to lots traded. Points rise with spread width along the line of half the spread minus one tick; three options lost money, BROCCOLI_P_2700 the most at 6,103.](per-option.png)

**Expected.** If close marks are unbiased, each lot earns about half the bot spread minus the one tick given up to stand first, so P&L per lot should rise along that line.

**Observed · consistent.** With 5-lot quotes (`opt_v1`) summed over days 22–36, P&L per lot correlates 0.73 with the option's average spread, and most options sit near the line. 85 of 88 options made money. The three losers (BROCCOLI_P_2700 −6,103, BROCCOLI_P_2575 −1,538 and POTATO_C_525 −932) are all day-33-expiry options with mid-size spreads; the per-day data needed to tell inventory losses from adverse fills was not exported.

**Possible explanations.** Inventory carried into the close is marked at a volatility up to 30 points from the market's, which adds noise per option. Options whose spread is wide relative to their volatility pay the most.

**Reproduce.** `python3 research/plots/options-mm/plot_peroption.py research/hypotheses/derivatives/options-mm/results/per-option-opt_v1.csv research/plots/options-mm/per-option.png`

## 4. Bigger quotes catch more of each tick's flow

![Share of the bots' traded volume that a single quote of a given size could absorb, by product group. Options and futures saturate by about 10 lots; spot crops need 20–30 lots to reach 90%. Dots mark hybrid v2's original sizes: 63% CARROT, 74% POTATO, 43% BROCCOLI, 82% options at 5 lots.](flow-capture.png)

**Expected.** Written after the size screens (*retrospective*): if larger quotes earn more, the bots' per-tick trades must often exceed the original quote sizes.

**Observed.** Per tick and symbol, the bots' summed trade quantity has a median of 4–5 lots but a 99th percentile of 14–29. At hybrid v2's original sizes a quote at the front of the queue could absorb 43% (BROCCOLI, 5 lots) to 74% (POTATO, 12 lots) of spot volume. Options absorb 82% at 5 lots and saturate near 15. Spot crops need 20–30 lots to reach 90%.

**Caveats.** This counts volume, not profit: a larger quote also fills on the largest, possibly best-informed trades, and the position limits (CARROT ±80, POTATO ±100, BROCCOLI ±40) cap how much inventory larger fills can build. The replay screens measure the net effect.

**Reproduce.** `python3 research/plots/options-mm/plot_flow_capture.py data/raw/round_3 research/plots/options-mm/flow-capture.png`
