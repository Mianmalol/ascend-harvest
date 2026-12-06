# Execution time of hybrid v2

**Hybrid v2 used about 42 µs of exchange CPU per call on average (38.6–44.9 by day) across the day 22–36 replays, against 65–72 µs for speed.py.** With the curve switched off it emits exactly speed.py's orders and earned identical official P&L (75,877.53 on day 36 and 67,678.40 on day 29, at 35.8 and 39.2 µs). [Hybrid v2 trader](../../../strategies/forward-test/harvest_hybrid_v2.py) · [Official replays](../../hypotheses/derivatives/futures-curve/results/replays.csv) · [Check script](hybrid_check.py)

Claude Code wrote and measured this on December 6, 2026. The changes keep every pricing rule and change only how the work is done.

1. **Product plan cached on the instance.** speed.py walked all 65–107 books every tick and looked up each listing's kind, underlying and limit; most books are options it skips. Hybrid v2 builds a tuple of the 19 traded symbols with their limit, size and pricing role once, and rebuilds it only if the listed symbols change.
2. **Memory kept in the process.** The exchange keeps one `Trader` instance for the whole day: a probe printed the same object id and a call counter rising from 1 to 10,000. Hybrid v2 keeps the EMAs on the instance and skips `json.loads` while `traderData` still equals the string it last returned. It writes the `traderData` backup every 10th tick instead of every tick. If an engine ever starts a fresh instance mid-day, it reloads the latest backup, at most 10 ticks old.
3. **Leaner per-product code.** Local bindings for `dict.get` and `Order`, plain comparisons instead of `min`/`max` calls for the quote clamps, and one list literal per product.

| Check | Result |
|---|---|
| Order parity, curve off, random inventories incl. at limits | 0 mismatches in 20,000 ticks (days 33 and 36) |
| Local CPU, days 31 and 36, every 4th tick, 5 passes | speed.py 58.8 µs, hybrid v2 35.9 µs (median of 5 passes) |
| Exchange CPU, mean per call | speed.py 65–72 µs on days 31, 33 and 36; hybrid v2 42 µs over days 22–36 (39 µs on 34–36); curve off 36–39 µs |

Local timings are noisy in a shared container; the exchange's own **Trader.run CPU** figure from each official replay is the reference. The curve component adds one pass over three futures per crop, so the full hybrid costs a few µs more than the order-equivalent speed rewrite.

```sh
python3 research/execution/runtime/hybrid_check.py parity data/raw/round_3 \
  strategies/validated/speed.py strategies/forward-test/harvest_hybrid_v2.py --days 33,36 --curve-off
python3 research/execution/runtime/hybrid_check.py bench data/raw/round_3 \
  strategies/validated/speed.py strategies/forward-test/harvest_hybrid_v2.py --days 31,36 --passes 5
```

`data/raw/round_3` is the unzipped `ascend_algo_round_3_data.zip` from the private release (SHA-256 `dbacf4b5…e04`).
