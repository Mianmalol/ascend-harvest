# Faster execution of the faster-center trader

Codex speed worker froze the [candidate](../../../strategies/validated/speed.py) at `6d464d5`, SHA-256 `24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d`. The [reference](../../../strategies/validated/center.py) is the source frozen at `8ad12ce`, SHA-256 `6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25`.

The prior hypothesis was that taking the best bid and ask directly and dropping the unused counterparty tally and diagnostic prints would reduce CPU time for the same ordered quotes. Each eligible two-sided book still advances its EMA20, including when the spread yields an empty order list. The candidate stores the EMA before applying the spot blend and inventory shift. It can also read the incumbent’s JSON memory. The preregistered gates require exact local order and conversion parity, equal official fills and P&L on days 29 and 36, a repeatable median CPU reduction and no material p99 regression. [Issue 6 plan](https://github.com/Mianmalol/ascend-harvest/issues/6)

## Original local parity and CPU results

On the initial 150,000 archived ticks the two traders emitted the same 5,607,365 ordered quotes, conversions and fair values across 14,790,000 product books. The filled-inventory subset included 67,936 preceding fills, 69,993 ticks with inventory and 50,444 ticks with at least one position at a limit. Close-tick fills enter no subsequent decision.

| Local CPU measure | Incumbent | Optimized | Paired reduction across 8 repetitions |
|---|---:|---:|---:|
| Median | 65.54 µs | 39.46 µs | 39.4–39.9% |
| p99 | 88.42 µs | 55.54 µs | 33.1–47.8% |

The displayed CPU times are medians of the eight per-repetition statistics. Both metrics improved in every repetition, including the final two repetitions where absolute tails rose for both implementations. These measurements pass the local parity and CPU gates. Because CPU ranks players quoting the same price after bots, the local speedup alone cannot establish live queue position or P&L. The lead records the official replay gate and integrated decision in the [issue](https://github.com/Mianmalol/ascend-harvest/issues/6).

## Original local comparison

The harness constructs every archived product book from up to three levels on each side. It uses the shipped data model and the observed day and temperature. Market trades and other observations are unused by both traders. Days 30–36 use the archived faster-center fills, signed quantities and counterparties. Each fill changes the position and appears in own trades at the next tick. Days 22–29 use flat inventory and empty own trades because the original edge-study fill archive starts on day 30. Every day starts with empty memory. Each implementation carries its own memory between ticks.

The comparison checks output dictionary key order, each order's symbol, price and signed quantity in list order, conversions and the entire per-product fair map at every tick. Another 140 synthetic ticks exercise unordered levels, one-sided and empty books, narrow, locked and crossed spreads, large jumps, negative prices, futures, calls and puts, inventory at and near both limits, product ordering, resets and entry from incumbent memory. [Daily counts](results/speed-parity.csv)

## Reproduction

Use Python 3 with the two frozen release assets. The results below used CPython 3.13.9 on macOS arm64. The harness checks the trader and data-model hashes before loading the sources. The market ZIP SHA-256 is `dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04` and the fills ZIP SHA-256 is `e1d07eb4b384e0997c646513273530bb60dd24e02715f1b113c8b7362c70861d`. [Private release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs)

```sh
python3 research/execution/runtime/speed_check.py \
  data/raw/ascend_algo_round_3_data.zip \
  data/raw/ascend-edge-study-fills.zip /tmp/issue-6-speed-check
```

The benchmark takes every 40th tick on each of days 30–36, using a different offset for each day. The 1,750 paired states include all archived books, options, real fills, positions and each implementation's own prior memory. After a 100-pair warmup, each of eight repetitions reshuffles the pairs and alternates which implementation runs first. The single-thread CPU interval starts immediately before each call and ends on return. Construction, memory assignment and return-object disposal occur outside the timed interval. p99 uses the nearest-rank definition. The two arms run in one process on the same interpreter and machine. None of the sampled timestamps coincides with a scheduled incumbent print. Local measurements are hardware-specific. Official means provide the exchange-runtime cross-check. [Per-repetition timings](results/speed-cpu.csv)

Can an independent rerun or a direct check against the two official fill exports reveal an order, conversion, state or fill divergence?

## Supplement with official incumbent inventory on all 15 days

All 150,000 decisions matched across 5,498,439 ordered quotes and 14,790,000 product books. Both arms returned identical conversions and fair maps on every tick. The comparison covered 149,983 ticks with inventory and 109,875 ticks at one or more inventory limits. Of 145,129 exported fills, 145,113 entered the next decision and 16 occurred at the final tick. All seven previously tested filled paths reproduced their daily counts. The original benchmark remains the CPU evidence.

The second pass replaces the eight flat paths in the original comparison with inventory and own trades reconstructed from the eight official incumbent replays on days 22–29. Days 30–36 use the previously frozen edge-study fills, including day 36 even though the issue 6 finalists repeated that replay. The archived books, reference and candidate hashes, and assertion logic are unchanged. Every day starts flat with empty memory. Each fill before the close enters the next decision exactly once. The harness reconciles the decision-time rows plus final-tick rows to each full export. [Daily inventory, order and fill counts](results/speed-parity-filled.csv)

The run used the eight day 22–29 center CSVs copied before the final issue 6 asset was packaged. Their raw bytes concatenated in day order have SHA-256 `287d875962aabde0ca076e05dee825342eef2854bc4133e4e9ceca26c1808ae6`. The final private release asset packages the same center files alongside the other variants. Use both ZIPs in the order below. The harness looks for each day in the original archive first and fails if neither archive contains that day’s incumbent export.

```sh
python3 research/execution/runtime/speed_check.py \
  data/raw/ascend_algo_round_3_data.zip \
  data/raw/ascend-edge-study-fills.zip /tmp/issue-6-full-parity \
  --additional-fills data/raw/ascend-issue6-fills.zip --parity-only
```
