# Futures close marks, the far curve and conversions

**Hybrid v2 quotes each crop's three longest-dated futures around their shared level and keeps everything else from speed.py.** On days 22–36 it beat speed.py by +87,030 in official bot-only replays (12 of 15 days won). Centering futures on the options-implied forward lost 44,568. Conversions on the same-expiry future added +1,755 on days 31–36, with day-to-day swings far larger than their entry edge. [Hybrid v2 trader](../../../../strategies/forward-test/harvest_hybrid_v2.py) · [Official replay results](results/replays.csv) · [Close marks](results/close-marks.csv) · [Figure](../../../plots/futures-marks/README.md)

Claude Code (Opus 5.5) ran this study on December 6, 2026 at Marco's request, starting from the [options gallery](../../../plots/options/README.md). Days 22–36 had all been used before, and the inventory lean was chosen on the same days, so these are in-sample results. No live submission was made.

## How the exchange marks futures at the close

A probe trader bought one lot of every future and option at its first ask and held it ([probe_marks.py](probe_marks.py)). For each held contract, the close mark is the product P&L plus the cost, divided by the position. All 15 days produced 225 futures marks (day 29 needed a second run after an exchange timeout) ([close-marks.csv](results/close-marks.csv)).

- **Futures with 7 or more days to expiry share one mark per crop and day.** Their marks differ from the crop-day mean by at most 4.4 (SD 1.6, 135 contracts). Futures with 1–6 days left differ by up to 208 (SD 68).
- **Far-futures midpoints do not sit on that mark.** At the close, the far futures of a crop sit a shared distance from their mark (SD 26.9 across 45 crop-days, range −74 to +83, mean +8.2) plus a contract-specific part (SD 7.0, range −17 to +20).
- **The options forward is not the futures mark either.** Option marks reproduce the parity forward from option midpoints within about 1, but the far futures mark sat 72 *above* that forward on day 22 and 38 *below* it on day 28 (CARROT). The rules describe futures fair value as expected crop value minus a hedger risk premium; that premium changes from day to day.

Two consequences follow. A position held across several far futures of one crop marks at their common level, so **long cheap / short rich within the far curve is marked as an arbitrage at the close** while the shared offset cancels. A position that is net long or short a crop's far futures, or that pairs a future with options, carries the shared offset (SD about 27) into the close.

![Left: close mark minus the crop's far-futures level by days to expiry. Futures with 7–15 days left sit within ±4.4; shorter-dated futures scatter by up to ±200. Right: for each crop-day, far-futures close midpoints minus their mark; points of a day cluster together but the cluster moves from −80 to +90 between days.](../../../plots/futures-marks/close-marks.png)

## Component tests

Each arm is speed.py with one change. Spot crops, the basket and the two nearest futures per crop keep speed.py's orders, so their P&L is identical across arms. The comparator is speed.py, which emits the same orders and fills as the original faster-center reference; days 22–36 use the existing official faster-center scores, and speed.py reruns on days 31, 33 and 36 matched them to the cent; only those three speed.py rows carry product splits ([runtime replays](../../../execution/runtime/results/replays.csv), [crop-pricing replays](../../crop-pricing/results/replays.csv)).

- **Afwd: futures center on the options forward.** For futures with at least 7 days left, quote around the put–call-parity forward of the crop's longest option series (median over strikes of K + (C − P)/DF, rate 18.5%), plus a lean against the crop's net far position.
- **Amid: futures center on the far curve.** Quote each far future around the mean midpoint of its crop's far futures (with the small close-mark slope: CARROT 0.4, BROCCOLI 0.6 per day of expiry), minus a lean of 4 × net far position / (contracts × limit), minus speed.py's own inventory skew.
- **B: conversions.** When the same-expiry future is listed (CARROT F45 from day 31, POTATO F49 from day 35), cross all three touches when call − put against the future beats every spread by more than 2 per unit, five lots at a time, and hold.

| Arm | Days | n | Gain vs speed.py | Days ahead | Gain without best day | Exchange CPU µs |
|---|---|---:|---:|---:|---:|---:|
| Forward center | 22–36 | 15 | -44,568 | 6/15 | -76,186 | 101 |
| Curve center (hybrid v2) | 22–36 | 15 | +87,030 | 12/15 | +69,075 | 42 |
| Conversions | 29–36 | 8 | +1,755 | 4/8 | -3,596 | 105 |
| Curve + conversions | 31–36 | 6 | +26,032 | 4/6 | +5,964 | 88 |
| Curve, lean 2 | 22–36 | 15 | +84,098 | 13/15 | +65,372 | 74 |
| Curve, lean 8 | 22–36 | 15 | +85,755 | 11/15 | +68,844 | 75 |

| Day | speed.py total | Far futures, speed.py | Far futures, hybrid v2 | Hybrid v2 total | Change | Forward center change | Conversions change |
|---|---:|---:|---:|---:|---:|---:|---:|
| 22 | 57,566 | 33,731 | 33,470 | 57,329 | -237 | +31,619 | no F45/F49 |
| 23 | 33,934 | 10,733 | 28,645 | 51,888 | +17,954 | +6,166 | no F45/F49 |
| 24 | 34,241 | 12,279 | 26,276 | 48,248 | +14,007 | -18,311 | no F45/F49 |
| 25 | 62,892 | 24,135 | 29,761 | 68,518 | +5,626 | +5,056 | no F45/F49 |
| 26 | 64,074 | 22,027 | 24,881 | 66,915 | +2,841 | -14,030 | no F45/F49 |
| 27 | 41,833 | 14,740 | 25,414 | 52,484 | +10,651 | -17,169 | no F45/F49 |
| 28 | 73,047 | 23,489 | 27,559 | 77,110 | +4,062 | -18,376 | no F45/F49 |
| 29 | 67,678 | 29,052 | 30,307 | 68,937 | +1,259 | -13,589 | no F45/F49 |
| 30 | 69,182 | 29,623 | 30,213 | 69,769 | +587 | -19,332 | no F45/F49 |
| 31 | 52,443 | 29,170 | 26,047 | 49,325 | -3,118 | -3,968 | +2,769 |
| 32 | 73,798 | 26,216 | 26,983 | 74,618 | +820 | -5,859 | -93 |
| 33 | 22,711 | 19,451 | 28,391 | 31,689 | +8,978 | +16,789 | -7,101 |
| 34 | 60,325 | 14,478 | 28,239 | 74,087 | +13,763 | +5,840 | +5,351 |
| 35 | 63,956 | 21,341 | 31,351 | 73,962 | +10,006 | +1,469 | +308 |
| 36 | 75,878 | 30,349 | 30,172 | 75,708 | -170 | -873 | +522 |
| **Sum** | 853,558 | 340,814 | 427,709 | 940,588 | +87,030 | -44,568 | +1,755 |

The shipped `harvest_hybrid_v2.py` (arm `v2`) produced exactly the `Amid` development arm's P&L on every day. speed.py's far-futures column is its total minus hybrid v2's identical spot, basket and near-futures P&L. The conversions arm traded nothing on days 29–30, before CARROT F45 listed. Adding conversions to the curve (`hf_conv`) gave 4,247 less than the curve alone on days 31–36. The lean of 4 was picked from 2, 4 and 8 on these same days; all three gained 84–87k.

## Why the forward center lost and the curve center gained

The options forward is a clean, slowly moving number, and the futures do drift back toward it intraday. But quoting all far futures around it makes the trader buy or sell all of them together whenever the curve sits away from the forward, so the book ends the day with a large net futures position. That position is marked to the futures curve, not to the forward, and the gap between them is the day's premium. Afwd's far-futures P&L fell on 9 of 15 days.

The curve center only asks which far future is cheap relative to the others. Its inventory nets toward zero within each crop, and the close mark values the remaining long–short pairs at the shared level.

## Conversions

At the close, a conversion's synthetic leg is marked at the options forward and its future at the futures curve. Its P&L for the day is therefore the entry edge (1–6 per unit at the touch) plus the day's premium on the futures leg, which swings by tens per unit. The arbitrage only locks at expiry. The B arm's option legs ranged from −10,475 to +8,665 per day. Hybrid v2 keeps the code behind `CONV = False`. Turning it on adds premium exposure, not a locked spread, until positions can be carried to expiry.

## Limits and next test

- All 15 days were used earlier and the NET_SKEW choice used them again. Days 37–39 are reserved for the frozen midpoint comparison; a fresh-day test of hybrid v2 should be recorded separately from that rule.
- The probe gives marks only at the close. Intraday fair values are inferred, and the slope was fitted on the same days.
- Official replays include bots only. Live players can trade against the same mispriced far futures and change fills.
- Reviewer question: does a rerun of `v2` on two days reproduce the far-futures P&L exactly, and does the long–short inventory of the far futures at the close (net position by crop) stay near zero as claimed?

## Reproduction

The trader variants are in [variants.py](variants.py) (`CURVE`, `LEVEL`, `CONV` switches) and the shipped trader is [harvest_hybrid_v2.py](../../../../strategies/forward-test/harvest_hybrid_v2.py). Each figure in [replays.csv](results/replays.csv) is one official backtest (`POST /algo/api/backtest` with the code and day, the same call the editor's Run backtest makes) on the bot-only data day. Product groups: spot crops, basket, futures with fewer than 7 days left at the start of the day, futures with 7 or more, options. The figure is drawn with `python3 research/plots/futures-marks/plot.py research/hypotheses/derivatives/futures-curve/results/close-marks.csv research/plots/futures-marks`.
