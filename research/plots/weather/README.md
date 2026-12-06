# Rain onset and spot prices

**Question.** When the published weather changes to rain or storm after at least 20 consecutive sunny or cloudy ticks, does the next 20-tick price move differ from the 20-tick move leading into the event? The comparison is the same crop, day and event. Without a shift in short-term drift, the expected average difference is zero. A sustained positive difference could be consistent with traders pricing in supply disruption.

![Daily changes in spot midpoint movement over 15 days. Rain onsets show mixed directions for every crop, with a negative average for all three.](weather-prices.png)

**Observed.** There were 238 distinct qualifying onsets, with 13–20 on each of the 15 days. Each onset supplied one observation for each of the three crops. Averages below give each day equal weight. Positive values in the before and after columns mean that the midpoint rose over that window.

| Crop | 20 ticks before onset | 20 ticks after onset | After minus before | Days with a positive difference |
|---|---:|---:|---:|---:|
| CARROT | +0.26 | +0.17 | −0.08 | 7/15 |
| POTATO | +0.28 | −0.19 | −0.47 | 5/15 |
| BROCCOLI | +0.13 | −0.31 | −0.43 | 6/15 |

All figures are midpoint price units per unit of crop, rounded independently. [Daily values behind the figure](weather-prices.csv)

**Inconclusive.** POTATO had the largest negative average of the three crops examined. We noticed its change from a small rise into rain to a small decline afterward when reviewing all three. Its daily contrast ranged from −2.43 to +1.57. All three crops had days on both sides of zero. Ordinary price reversal or time-of-day effects could produce this pattern. The count of 238 describes coverage. Showing the 15 daily comparisons makes the variation across days visible despite shared events and overlapping windows.

**Design.** Use every eligible onset on reused historical days 22–36. If the first published wet tick is `t`, compare `mid[t+20] − mid[t]` with `mid[t] − mid[t−20]`. Any repricing already visible at `t` enters the earlier move. Keep all events regardless of the weather after `t`. Require all three midpoints to come from valid two-sided books that day. Neighboring before-and-after windows can overlap. Average paired differences within each crop and day, then weight the days equally. This exploratory display uses a single horizon and has no trading-strategy selection rule.

**Next check.** Match rain onsets to still-dry ticks with a similar time of day and preceding price move. Fix the matching rule before looking at further outcomes. A directional trading hypothesis would also need a comparison with realistic spread and fill costs. An earlier weather-feature forecast on these historical days missed its selection threshold. [Earlier forecast and evaluation](../../hypotheses/crop-forecasts/spot.md)

## Reproduce

Run from the repository root with Python 3.11+, NumPy, pandas and Matplotlib. The script checks the archive fingerprint and writes the figure and its daily values to the supplied directory. The archive is available in the [private data release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs).

```sh
python3 research/plots/weather/plot_weather.py data/raw/ascend_algo_round_3_data.zip --out-dir /tmp/harvest-weather
```

A separate calculation counted prior dry ticks sequentially and read the archive's published midpoint column. It reproduced the event counts and all three price-change columns for all 45 crop-day rows to the saved precision.
