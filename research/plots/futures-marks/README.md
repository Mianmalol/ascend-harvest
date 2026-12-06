# How the exchange marks futures at the close

One figure from fifteen official probe backtests, days 22–36. Each probe bought one lot of every future and held it, so its P&L reveals the close mark the exchange uses for scoring. [Study and trading tests](../../hypotheses/derivatives/futures-curve/README.md) · [Plot gallery](../README.md)

![Left: close mark minus the crop's far-futures level by days to expiry. Futures with 7–15 days left sit within ±4.4; shorter-dated futures scatter by up to ±200. Right: for each crop-day, far-futures close midpoints minus their mark; points of a day cluster together but the cluster moves from −80 to +90 between days.](close-marks.png)

**Expected.** Written before the probe: each future marks near its own closing midpoint, and the same-expiry future marks near the options-implied forward up to a small risk premium.

**Observed · a departure.** Futures with 7 or more days to expiry share one mark per crop and day: their marks differ from the crop-day mean by at most 4.4 (SD 1.6, 135 contracts). Futures with 1–6 days left scatter by up to 208 (SD 68, 90 contracts). The far futures' closing midpoints sit a shared distance from that mark (SD 26.9 across 45 crop-days, mean +8.2) plus a contract-specific part (SD 7.0). The options forward differs from the mark by a premium that changes sign between days.

**Possible explanations.** The simulation may value every far future from one hidden crop forward minus a daily risk premium, while the futures bots quote each contract with independent noise. Alternatively the mark could be an end-of-day average of the bots' own reference price, which would also look flat. A probe that holds the same lots but closes them at a known tick, compared with a probe that holds to the close, would separate a hidden reference from an averaging rule.

**Trading use.** Long–short positions across one crop's far futures are marked at the shared level, so their relative mispricing is captured at the close. Net far-futures exposure and conversions carry the shared offset. The curve-centered quotes in hybrid v2 use the first fact and limit the second.

**Reproduce.** `python3 research/plots/futures-marks/plot.py research/hypotheses/derivatives/futures-curve/results/close-marks.csv research/plots/futures-marks`
