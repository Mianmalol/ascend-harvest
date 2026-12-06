# CARROT spot, futures and options

Both figures use day 31, the first day of the earlier CARROT F45 matched-options study. These are retrospective descriptions of quoted prices. The date and maturity come from that study's coverage rule. [Original matched-expiry protocol](../../hypotheses/derivatives/option-followup.md) · [Plot gallery](../README.md)

## Spot and futures

![On day 31 the CARROT F45 midpoint opens below spot, rises above it mid-session, and later drops below again.](spot-futures.png)

**Expected.** Spot and the future share an underlying crop. They can move together while the future trades above or below spot. F45 settles on day 45, so its price can reflect expectations about future crop prices, storage, financing and a risk premium.

**Observed · the gap changed sign.** At the opening tick, spot was 929.5 and F45 was 760.5. The *basis* (future midpoint minus spot midpoint) ranged from −178.5 to +85.5 across 10,000 paired ticks. Its median was −19.5. The upper panel plots price levels. The lower panel plots their difference. Both show means over the same consecutive 50-tick blocks. The range and median use unsmoothed ticks.

**Question to test.** After separating contracts by time to expiry, does an unusually large basis predict a subsequent move in spot, the future, or both? A changing gap is a candidate explanation to investigate. Actual spread costs, storage and the unknown interest-rate curve matter for a trade. The earlier five-tick forecast using spot and other maturities missed its improvement threshold. [Curve forecast and results](../../hypotheses/derivatives/curve.md)

## Calls and puts

![Day-45 CARROT calls tend to get more expensive and puts cheaper as spot rises. The relationships are tighter against the same-expiry future.](calls-puts.png)

**Expected.** A higher expected crop price at expiry generally raises call premiums and lowers put premiums, other things equal. The same-expiry future may track that expectation more tightly than today's spot does.

**Observed · same-time prices agreed with the expectation.** Each panel uses the same 10,000 timestamps and the same strike-800, expiry-45 call and put. The dots show the option premiums against either spot or F45. The lines connect the median price coordinates in fixed 10-unit bands. The bars show how many ticks contributed to each band.

| Contemporaneous correlation of price levels | Call | Put |
|---|---:|---:|
| CARROT spot | +0.779 | −0.704 |
| CARROT F45 | +0.991 | −0.976 |

**Question to test.** Do temporary option deviations lead the next move in the future after both option legs update? These correlations mix intraday trends and say nothing about which price moves first. In the earlier test, lagged call-minus-put changes across qualifying strikes improved five-tick F45 forecast error by only **0.0295%** against a **2%** hurdle on reused days 34–36. The call and put midpoints here are quoted premiums. Cash discounting, quote staleness and bid–ask spreads affect any attempt to trade a difference. [Option forecast method and results](../../hypotheses/derivatives/option-followup-results.md)

## Reproduce the figures

The figure script uses the Round 3 prices archive and selects the strike closest to the **opening F45 midpoint** from calls and puts that both had valid two-sided quotes at tick zero (lower strike breaks a tie). F45 opened at 760.5, making 800 the closest shared listed strike. It joins top-of-book quotes by exact exchange timestamp and uses only two-sided, uncrossed books with nonzero size. No quote is carried forward. Unchanged prices can still be stale. The day's median quoted spreads in price units were 5 for spot, 7 for F45, 9 for the call and 5 for the put. A separate standard-library calculation from the raw CSV reproduced the selected strike, tick counts, basis range and all four correlations.

From the repository root, use Python 3.11+ with Matplotlib, NumPy and pandas. The frozen archive SHA-256 is `dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04`. The command writes both PNGs to a scratch directory and prints the summary measurements. To regenerate the gallery copies, set `--out-dir research/plots/derivatives`. [Generation script](plot.py) · [Archive download](../../../README.md#market-history)

```sh
python3 research/plots/derivatives/plot.py data/raw/ascend_algo_round_3_data.zip --out-dir /tmp/harvest-derivative-plots
```
