# Runtime and order parity for the Day 37 trader

**Marco submitted optimized faster-center for Day 37.** It retains the original pricing rule, order sizes and inventory controls while reducing time per tick. The two fixed-day official replays produced identical fills and P&L. [Submitted trader](../../../strategies/validated/speed.py) · [Original faster-center](../../../strategies/validated/center.py) · [Issue 6 protocol](https://github.com/Mianmalol/ascend-harvest/issues/6)

## How an order is decided

1. **Read the book.** On each exchange tick, visit each listed product, skip calls and puts, and require both a bid and an ask. Take the highest bid and lowest ask. Their average is the current midpoint, and their difference is the spread. Each day starts flat.
2. **Update the price memory.** Each product has an exponential moving average. Initialize it to the first valid midpoint, then update it by one twentieth of the difference between the new midpoint and the prior average. Save this unadjusted value. A narrow spread still updates the memory.
3. **Set the quote center.** For CARROT, POTATO and BROCCOLI spot, average that updated EMA with the current midpoint. For VEGGIE_BASKET and the quoted futures use the updated EMA. The trader does not use weather, public trade flow or counterparty identity to decide a price.
4. **Adjust for inventory.** Subtract `2 × position / position_limit` from the center. A long position lowers both target prices, tending to discourage more buys and encourage sells. A short position raises them. Half the long limit therefore moves the center down one price unit. This adjustment works alongside the hard size caps.
5. **Build passive prices.** If the public spread exceeds two price units, try one unit above the public bid and one below the public ask. Cap the bid at `int(center - 0.5)` and floor the ask at `int(center + 0.5) + 1`. These are the Python integer-rounding rules in the frozen code. Emit a buy only below the public ask and a sell only above the public bid.
6. **Size the orders and repeat.** The normal spot quantities are 10 CARROT, 12 POTATO, 5 BROCCOLI and 4 baskets. A future uses its underlying's normal quantity and its own position limit. Cap each side by the remaining capacity in that direction. For example, at +77 CARROT against a limit of 80, the largest buy is three. Return the orders, zero conversions and the product EMAs. Orders expire at the end of the tick and are recalculated on the next one.

**Worked example.** Suppose CARROT is flat, the same midpoint of 100 has held long enough for its EMA to be 100, and the public book then moves from 98 / 102 to 102 / 106. The new midpoint is 104 and the EMA becomes 100.2. The starter centers at 100.2 and posts **99 / 105**. Faster-center centers at 102.1 and posts **101 / 105**. The full-midpoint experiment centers at 104 and posts **103 / 105**. For an incoming seller who would trade at 101, the first change can make a fill possible. A rapid reversal can also make a more aggressive bid expensive. The example illustrates order placement and assumes no particular fill.

## Speed, orders and fills

The original builds sorted bid and ask lists, tracks counterparties in serialized state, and periodically formats diagnostics. The optimized version reads the best levels directly, retains only the EMA memory and skips work that does not affect an order. The source SHA-256 is `24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d`.

| Official day | Fills in each version | Official portfolio P&L in each | Original mean CPU | Optimized mean CPU |
|---|---:|---:|---:|---:|
| 29 | 9,699 | 67,678.40 | 111.0 µs | 72.3 µs |
| 36 | 9,785 | 75,877.53 | 106.7 µs | 65.3 µs |

Both complete fill CSVs matched their same-day controls byte-for-byte, including timestamps, signed quantities, prices and counterparties. Day 36 also matched the prior release. Across eight interleaved local benchmark repetitions, median per-call CPU fell from 65.54 to 39.46 µs and the 99th percentile fell from 88.42 to 55.54 µs (medians of the repetition statistics). A separate worker repeated those timing improvements, checked 1,500 adversarial ticks, and verified the complete official exports. A supplemental actual-inventory run checked **5,498,439 ordered quotes across 150,000 ticks** on days 22–36, with zero differences in orders, conversions or the per-product EMA. [Timing and parity methods](speed.md) · [Independent review](review.md) · [Official replay table](results/replays.csv)

## Where the edge comes from

On days 30–36 the original faster-center earned 24,397.37 more than the starter (+6.19%, seven wins). It traded 127,574 spot crop units against 111,547. The average five-tick markout per unit was slightly lower for every crop, but more units traded. In a four-day quote reconstruction at identical inventory, the faster estimate narrowed the pair on 44.1% of two-sided crop quotes. Separately holding width fixed retained 18.8% of the four-day incremental P&L. These observations support more competitive posting as one source of edge. They do not assign a precise causal share of profit to width. [Original market-making research](../../hypotheses/crop-pricing/README.md)

The speed change establishes a separate potential benefit. Bots have priority, and CPU breaks same-price ties among players. Historical bot-only P&L for the equivalent implementations is identical. Faster live priority can increase exposure to both favorable and adverse fills. In the fixed-path stress check, uniformly removing 88.3% of the observed inside-spread five-tick markout contribution from both earlier policies erased the observed faster-center markout advantage. This is a sensitivity of a fill statistic on historical paths. Actual competition changes later inventory and quotes. [Queue diagnostic and assumptions](../queue-priority/README.md)

## The separate full-midpoint challenger

Using only the current midpoint as the three spot crops' center produced **461,659.67** versus **435,265.88** for the incumbent across the eight standalone days 22–29. The paired gain was **26,393.79 (+6.06%)**, with seven daily wins. Dropping its best day left +17,856.32. Its one losing day, day 29, cost 2,064.22. Of the combined crop P&L gain of +26,388.18, CARROT contributed +12,438.79, POTATO +14,456.38 and BROCCOLI −506.99. The study fixed all three crops together before scoring.

| Eight-day measure | Faster-center | Full midpoint |
|---|---:|---:|
| Spot crop units traded | 145,927 | 161,996 |
| Five-tick markout per eligible crop unit | 1.6166 | 1.5633 |
| Total five-tick crop markout, labeled fills | 235,814 | 253,152 |
| End-of-tick observations at a crop position limit | 2,298 | 1,621 |

The midpoint trader gained aggregate markout while earning less per filled unit. Official P&L also reflects subsequent inventory movements and the exchange's marking and carrying rules. These eight days were used for prior research. The candidate's new head-to-head comparisons justify running it alongside the incumbent on fresh data. Monday's pricing remains the 50/50 blend under the decision rule set before the tests. [Midpoint diagnostics and daily results](../../hypotheses/crop-pricing/full-midpoint/README.md)

## Day 37 submission and forward comparison

The exchange accepted Marco’s entry at 12:46 AM Eastern on December 6 for the December 7 noon Eastern run. The editor export matched the optimized source byte-for-byte. Day 37 results are pending. [Submission receipt and source fingerprint](../../../submissions/README.md) · [Current results and handoff](../../../STATUS.md)

For the future comparison keep the [midpoint source](../../../strategies/forward-test/midpoint.py) at SHA-256 `2c2df36af88894a6359210c9d22c7d86a0432485bb555b3a4517919199fefa03`. Evaluate days 37–39 together once released, comparing with the frozen incumbent economics on identical official days. Require positive summed portfolio and combined spot-crop increments, at least two of three daily portfolio wins, positive pooled portfolio gain after removing the best day, and compliance with the position limits. Track the starter separately. Do not retune between the three days.

The [private release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs) includes `ascend-issue6-fills.zip` with 19 full exchange CSVs. The ZIP digest is `16f86225d158ad4df3d94960d65218093baa2e0b6141ddf75316495162f240c3`. The [replay manifest](results/replays.csv) provides one hash per raw fill file, official portfolio and per-crop scores, positions, volumes and CPU readings. The implementation and reviewer reports give the commands for reproducing the checks.

## Claude's post-study review

Claude Code read the frozen speed source, official replay manifest, eight-day economic table, primary CPU CSV and actual-inventory parity CSV. It recomputed the two portfolio sums and the 26,393.79 difference, verified the daily win count and checked matching official fill hashes and P&L for the speed pairs. Claude recommended optimized faster-center for Day 37 and the unchanged midpoint challenger for forward testing. Its review used local files and hand calculations. The separate Codex reviewer compared the raw fill bytes, rebuilt midpoint inventory paths, and reran the timing harness.

Claude flagged noise in the final two timing repetitions and correctly separated faster execution from realized bot-only P&L. The 1,750 local benchmark states per repetition came from days 30–36. The visible fall from 107 products per tick on day 33 to 65 on day 34 is accounted for by a fall from 88 to 46 option books in the archive, with four spots and fifteen futures on each day. The smoothing weight is exactly 1/20 under the exchange sample's EMA convention. On queue priority, the contest rule explicitly orders equal-price players by CPU after bots. Whether faster execution actually increases competition P&L is unknown. The lead independently reran the prior-fill queue calculation and reproduced every output row and its 88.28% break-even statistic.
