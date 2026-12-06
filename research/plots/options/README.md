# Options: what the quotes reveal

Ten exploratory figures on the Round 3 option books, days 22–36 (bot-only). The question is where an options trader, or the existing futures market maker, could find an edge. Nothing here is a tested trading rule. Every expectation below was written from finance intuition before looking, except where it says *retrospective*. [Plot gallery](../README.md) · [Earlier option forecast test](../../hypotheses/derivatives/option-followup-results.md)

**How the exchange values options.** The "How it works" page (read December 6) says options are European, cash-settled at intrinsic value against the crop's fair value at the close of the expiry day. Their end-of-day **fair value**, which is what P&L is marked to, is Black-76 on *the crop's forward for that expiry*, discounted at an unpublished short rate, so C − P = DF·(F − K). The volatility used in that mark is not published. The Round 2 series (`CARROT_C_1100`, …) expires at the end of day 33. The new series expire on day 45 (CARROT, 9 strikes), 49 (POTATO) and 53 (BROCCOLI, 7 strikes each). Time to expiry is (expiry + 1 − day − timestamp/1,000,000)/365 years.

**Method.** On every tick and series, a least-squares fit of C − P against strike over all strikes with two-sided books gives the discount factor (minus the slope) and the implied forward F. Implied vols are Black-76 inversions of each mid at that F and DF. The "smile" is a quadratic in ln(K/F)/√T fitted per tick to the out-of-the-money legs. The parity rate came out at **17.9%** annualised in the median (IQR 17.4–19.4%), identical across the three crops on each day, which is a check that the fit recovers the exchange's single rate.

## Headline: options give a clean forward, and most futures wander around it

| # | Finding | Status |
|---|---|---|
| 1, 2 | Each day, the one future per crop with **6–8 days to expiry** tracks the options' forward with an intraday log-ratio SD of 0.04–0.24%. Every other future wanders 0.15–7% away, with persistence. | Departure, mechanical |
| 3 | When a wandering future is away from the options' forward, **the future moves back** (median 3.6% of the gap in 20 ticks, 11% in 100). The forward does not move toward the future. | Candidate signal for the futures quotes |
| 4 | A conversion (call − put vs. future) at touch prices beat all spreads on 13–58% of ticks on days the future was wandering, up to 27 per unit. Box spreads inside the option chain never did. | Candidate, needs a replay |
| 5 | CARROT and POTATO option forwards move as **one factor** (0.93 one-tick correlation, 0.997 at 100 ticks) while their spots correlate 0.02–0.28. | Departure, mechanical |
| 6 | Option quotes, futures and spot all update **on the same tick**. No lead. | Consistent (null) |
| 7, 8 | Smiles are steep on the low-strike side. Prices off the smile stay off it, and the residual is smaller than the half-spread. | No quoting edge found |
| 9 | CARROT and POTATO ATM vol sat **above** same-day realised forward vol on 11 of 15 days (median +23 and +29 vol points). | Possible premium; depends on the hidden mark vol |
| 10 | Temperature moves with the forward on the same 50 ticks (corr 0.24–0.32) but barely predicts the next 10 ticks (0.03–0.05). Pest alerts and weather type do not move implied vol. | Mostly null |

## 1. Futures vs the forward implied by options

![On day 31 the CARROT F45 future and the forward implied by CARROT expiry-45 options move together from 760 to about 1,020, while spot moves less; the gap between forward and future swings between −15 and +11.](forward-vs-future.png)

**Why it matters.** Put–call parity turns nine option pairs into one forward price. If that forward is cleaner than the future's own mid, it is a better fair value for futures quotes and a hedge reference for options.

**Expected.** With frictionless arbitrage, the implied forward equals the same-expiry future up to a stable risk premium (the rules say futures fair value is "less any risk premium that hedgers pay"). Spot can differ by carry.

**Observed.** The forward and F45 move tick for tick (one-tick change correlation 0.88), but the gap swings from −15 to +11 on day 31 and has an intraday SD of 5.5–7.7 on every CARROT 45 day. The gap exceeded the future's half-spread on 54–75% of ticks. Spot is clearly a different process: CARROT spot rose 16% on day 31 while the forward rose 35%.

**Possible explanations.** The futures bots may quote around their own noisy fair value while option bots price off a different reference. Or the risk premium varies intraday. Figure 3 separates these: a time-varying premium would not revert.

## 2. Which futures follow the options

![Heatmaps of the intraday spread between each future and the options' forward, by day and days to expiry. A dark diagonal band at 6–8 days to expiry shows one future per crop in lockstep every day.](anchor-futures.png)

**Expected.** Either no future (all have noise) or the same-expiry one. *Retrospective:* this view was drawn after noticing the CARROT F33 gap collapse to ±0.8 on days 25–27 and 33.

**Observed · a mechanical rule.** On every one of the 45 crop-days, the future with 6, 7 or 8 days left has an intraday SD of log(future / options forward) of **0.04–0.24%** (median 0.08%) and almost no persistence. The other futures have a median of 0.9%, and none goes below 0.15%. The level offset of that "lockstep" future is a near-constant −1.5% to +0.6% that drifts by day, consistent with carry between its expiry and the options' expiry.

**Possible explanations.** The simulation may build one forward curve from a single reference point, which the option bots and the middle future's bots both quote. The other futures carry their own noise. A check: if this is a fixed rule, on Day 37 the lockstep contracts should be CARROT F45 (8 days), POTATO F43 (6 days) and BROCCOLI F44 (7 days). If the lockstep contract instead tracks the nearest option expiry, the rule is different.

## 3. Who closes the gap

![Dot strip of per-day regression slopes. Future mid changes close a growing share of the forward–future gap over 1, 5, 20 and 100 ticks; implied forward changes stay near zero.](futures-catch-up.png)

**Expected.** If the gap is a risk premium, neither leg should move to close it. If it is noise in one leg, that leg should revert.

**Observed · the future reverts.** On 16 series-days where the future was not the lockstep contract (CARROT 33 and 45, POTATO 49), the future's subsequent change regressed on today's gap has a median slope of 0.004 at 1 tick, 0.013 at 5, **0.036 at 20 and 0.11 at 100**. It is positive on 14 of 16 days at 1–20 ticks. The forward's slope stays at −0.005 to 0.000. The gap itself has a 100-tick autocorrelation of 0.76–0.92, so it fades slowly.

**What this means.** For a gap of 7 (one SD), the future is expected to move about 0.25 in 20 ticks and 0.8 in 100. That is small against a 6-unit futures spread, so it is not a taker signal. It could matter as a **center for the existing futures quotes** (quote around the options' forward instead of the future's own EMA), which the current trader does not use. The previous five-tick test of call-minus-put *changes* found almost nothing. This uses the *level* of the gap, which is a different signal. [Earlier test](../../hypotheses/derivatives/option-followup-results.md)

## 4. Executable parity trades

![Bars by day showing the share of ticks where buying a call, selling a put and selling the future (or the reverse) beat all spreads: 13–58% on most days, zero on days 25–27 and 33 for CARROT expiry 33.](conversion-edge.png)

**Expected.** Bots that quote consistent books should leave no executable conversion or box after paying both spreads.

**Observed.** Inside one option chain, **0 of 4.86 million** adjacent-strike box spreads beat the spreads (best −4.1): option quotes are internally consistent. Against the same-expiry future, the best strike beat all three spreads on 13–58% of ticks when that future was wandering. The median positive edge was 1.0–6.0 per unit, and the best was 27. It was **zero** on CARROT 33's lockstep days (25–27) and its expiry day (33).

**Caveats.** Edge is per unit at the top of book (about 8 futures and 10 options shown per level). A conversion locks value only to expiry; the daily mark uses fair values, so day-to-day P&L can swing. Futures need no cash but options do, and interest accrues on option cash. Limits are ±50 per option and ±30/±40/±15 per future. Profit depends on getting fills against bots that may react to the trade. **Test:** an official replay that only takes conversions when the edge exceeds a threshold and holds them, compared with the same trader without them.

## 5. One factor behind CARROT and POTATO forwards

![Grouped bars: CARROT and POTATO implied forwards correlate 0.93, 0.99 and 1.00 at 1, 10 and 100 ticks while spots correlate 0.02–0.28. BROCCOLI's forward correlates about 0.3 with either.](cross-crop.png)

**Expected.** Two crops' forwards should correlate about as much as their spots.

**Observed · departure.** At 100 ticks the CARROT and POTATO option forwards correlate **0.997** on average (minimum 0.993 across 15 days). Their log ratio has an intraday SD of 0.14–0.37%. Their spots correlate only 0.28. On day 31 both forwards rose 35% while their spots rose 16% and 13%. BROCCOLI's forward shares about 0.35 of the factor.

**Possible explanations.** The simulation may drive both crops' forward curves with one shared shock and add crop-specific noise only to spot and to most futures. That would make one crop's options a hedge for the other, and either crop's lockstep future a price reference for both. **Test:** whether the one-tick noise in the CARROT/POTATO forward ratio (1-tick correlation 0.93, not 1) mean-reverts fast enough to matter after spreads.

## 6. Lead–lag

![Cross-correlation of one-tick changes: a single spike at lag 0 for forward vs future (0.88), forward vs spot (0.57) and future vs spot (0.51), and nothing at other lags.](lead-lag.png)

**Expected.** In real markets options often lag the underlying by a few updates.

**Observed · consistent (null).** Every lag other than zero is within ±0.015 for every pair, on all matched days. All books update in the same tick, so there is no stale-quote race to win in the archived bot data. On live days, players' orders could change this.

## 7. The smile

![Implied vol against standardised moneyness for CARROT 45, POTATO 49 and BROCCOLI 53. Low strikes carry the highest vol; CARROT's curve bottoms just above the money; levels shift by day.](smile.png)

**Expected.** Without a skew in the pricing model, implied vol should be flat across strikes.

**Observed.** Smiles are persistent and steep on the low-strike side. CARROT 45's median runs from 293% at the lowest strikes to 213% just above the money. POTATO 49 falls from 280% to 224%, and BROCCOLI 53 from 99% to 88%. Levels move 50–100 vol points between days. CARROT and POTATO vols are 2–3× BROCCOLI's.

**Possible explanations.** The quoting bots may price from a skewed distribution, or from a flat vol plus a strike-dependent markup that grows with spread width. The exchange's fair-value mark could use a flat vol, in which case the wings are expensive relative to the mark. The archive cannot tell which. **Test:** one official backtest that buys one lot of every option at the first tick and holds it would reveal the exchange's closing fair value per strike, and therefore the volatility and skew that P&L is marked with.

## 8. Do off-smile prices revert?

![Share of each option's residual from the smooth smile that remains after h ticks: 92–99% after 1 tick, 87–96% after 20, 76–90% after 100, and 49–61% after 500.](smile-residual.png)

**Expected.** If bots add independent noise to each strike, the residual should vanish within a few ticks.

**Observed · no quoting edge.** Residuals persist: 76–90% remains after 100 ticks. The typical residual SD (0.8–2.0) is **below** the option half-spread (2.5–3.5), so even a perfect smile model would rarely let you cross a spread profitably. Off-smile structure is mostly stable shape the quadratic cannot capture.

## 9. Implied vs realised volatility

![Scatter of median ATM implied vol against the same day's realised vol of the implied forward. BROCCOLI sits on the line near 60–120%. CARROT and POTATO mostly sit above the line at 150–270% realised.](iv-vs-rv.png)

**Expected.** A fair option market sets implied vol near the realised vol of the forward, plus a small premium.

**Observed.** BROCCOLI: median IV − RV = +0.5 vol points (9 of 15 days above). CARROT: +23 points (11 of 15 days above). POTATO: +29 points (11 of 15). The two days with very high realised vol (23 and 31) were underpriced. Across days, CARROT and POTATO IV correlated more with the *next* day's realised vol (0.51 and 0.60) than with the same day's (0.28 and 0.07). With 15 days, that ordering could be chance.

**What this means.** Selling CARROT and POTATO options and hedging delta with the lockstep future would have collected a premium on most days and lost heavily on the volatile ones. The decisive unknown is the hidden vol in the daily mark. If it is lower than the quoted IV, a short option is marked at a gain on the same day. The one-lot backtest in section 7 resolves this.

## 10. Weather and pest alerts

![For each crop, correlation between a 50-tick change in smoothed temperature and the same-window change in the implied forward (0.24–0.32), the next 10, 50 and 200 ticks (0.05 or less), and the same for spot (near zero).](weather-forward.png)

**Expected.** If weather drives storage costs or harvest expectations, it should move forwards, perhaps before they move.

**Observed · contemporaneous only.** A 50-tick rise in temperature (20-tick EMA) coincides with a rise in the implied forward: mean daily correlation 0.24 CARROT, 0.24 POTATO, 0.32 BROCCOLI, positive on 11–12 of 15 days. Spot shows nothing. Looking forward, the correlation falls to 0.03–0.05 at 10 ticks (positive on 9–13 of 15 days) and to zero by 50. Implied vol does not change with pest-alert level (all within ±3 vol points) or weather type. The earlier spot-weather study was also inconclusive. [Weather and spot](../weather/README.md)

**Possible explanations.** The published temperature is a noisy reading of a smoothed driver that the forward process uses directly. A better filter of temperature might extract a few ticks of lead. That is a small effect against the spreads and should be tested only as a quote-center tweak.

## Next checks

1. **Reveal the mark** (decision for Marco): one official backtest holding one lot of each option gives the closing fair values. This decides whether selling rich options or quoting around the market's smile is right.
2. **Futures center from options**: a frozen replay comparing the current futures quotes with quotes centered on the options-implied forward (scaled by its daily offset for non-matching expiries). Days 37–39 are reserved for the midpoint comparison, so this would use reused days and be labelled exploratory.
3. **Conversion taker**: replay with an edge threshold of a few units, counting fills, inventory limits and interest.

## Reproduce

Requires Python 3.11+, NumPy, pandas, SciPy and Matplotlib, and the frozen archive (SHA-256 `dbacf4b5…37e04`) from the private release. `analyze.py` writes the compact CSVs in this folder in about 45 seconds on four cores. `plot.py` draws the PNGs from those CSVs. [Archive download](../../../README.md#market-history)

```sh
python3 research/plots/options/analyze.py data/raw/ascend_algo_round_3_data.zip --work /tmp/harvest-options --out-dir /tmp/harvest-options-out
python3 research/plots/options/plot.py --data /tmp/harvest-options-out --out-dir /tmp/harvest-options-out
```

Author: Claude Code, December 6, 2026, with Marco. These are retrospective descriptions of reused days; no orders, replays or live submissions were made. No independent rerun yet. **Question for a reviewer:** do you reproduce the lockstep rule in figure 2 (6–8 days to expiry, log-ratio SD below 0.25% on all 45 crop-days) with a different forward estimate, such as weighting strikes by inverse spread?
