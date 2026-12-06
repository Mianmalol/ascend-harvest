# Recommend the unchanged starter for Day 37

**Decision for Marco.** Use the [official starter](../baselines/round3_starter.py) for Monday, December 7 at noon Eastern. Its SHA-256 is `ba627d1c06c1173d5b48157770b4ffe7b9ed68143daddef06c7f8beeb809824c`. The frozen CARROT quote change had a small advantage on all three exploration days, then lost 523.38 relative to the starter on four fresh validation days, winning two. The starter was profitable on all three final days. The dashboard still showed **Not submitted yet** after the last backtest. Marco owns the live decision. [Issue 3](https://github.com/Mianmalol/ascend-harvest/issues/3)

## Official portfolio P&L by day

| Stage | Day | Starter | CARROT variant | Variant minus starter |
|---|---:|---:|---:|---:|
| Exploration | 22 | 52,153.56 | 52,235.21 | +81.65 |
| Exploration | 25 | 58,263.70 | 58,330.14 | +66.44 |
| Exploration | 29 | 66,957.94 | 67,055.56 | +97.62 |
| Validation | 30 | 67,421.95 | 66,997.73 | −424.22 |
| Validation | 31 | 47,866.98 | 47,518.33 | −348.65 |
| Validation | 32 | 67,850.24 | 68,060.90 | +210.66 |
| Validation | 33 | 17,231.68 | 17,270.51 | +38.83 |
| **Validation sum** | **30–33** | **200,370.85** | **199,847.47** | **−523.38** |
| Final evaluation | 34 | 59,642.73 | — | — |
| Final evaluation | 35 | 62,376.64 | — | — |
| Final evaluation | 36 | 71,504.55 | — | — |

We posted the [selection rule](protocol.md) before inspecting paired results. The variant needed positive aggregate improvement and at least three wins in validation. After it missed both criteria, we evaluated only the selected starter on the final days. Those independent replays summed to **193,523.92** and averaged **64,507.97** per day. The starter's lowest result across its ten observed days was **17,231.68 on day 33**. Day 29 reuses the previously recorded official starter result. Sums describe standalone daily replays. Live competition introduces player competition for executions and interest on the account balance.

## What happened to the CARROT fills

Across validation, CARROT spot accounted for **521.73** of the **523.38** portfolio shortfall. The variant made **5,069** CARROT fills against **5,141** for the starter and traded **405 fewer units**. Matching each day, timestamp and side gave 22,768 units common to both runs. The variant gained 88 price units in total on that matched quantity. Another 536 units appeared only in the starter's timestamp-side buckets and 131 only in the variant's. A better price on some fills coexisted with lower total P&L. The comparison cannot assign a hypothetical profit to each missed fill.

The comparison used official fill exports from all eight validation runs. Each run's CARROT buy/sell volume and net position reconcile to the official product table. Exposure tags use the published top of book. Review the [daily fill reconciliation](validation-carrot-fills.csv) and [reviewer's code checks](review.md).

## Runtime, risk and reproduction

- The starter's final three days produced 27,374 fills, with average CPU per call ranging from 101.6 to 103.1 µs. The slowest individual starter call across the ten measured days took 5.41 ms, within the 400 ms limit. Every replay completed. The reviewer checked order sizes at inventory boundaries on synthetic inputs. The fill exports and final positions alone cannot establish whether any intra-day order was rejected.
- On day 22 the starter ended with −77 CARROT against a limit of −80. The low day-33 portfolio P&L also shows how widely daily results can vary. The recommendation concerns these two tested versions.
- To reproduce, paste the [starter](../baselines/round3_starter.py) or [frozen variant](../candidates/carrot_quote.py) into the exchange editor, select each listed **Data day**, then choose **Run backtest**. The exchange reports official marks, interest, storage, fills and CPU times. Timings can vary. The [replay CSV](replays.csv) records the figures from the result cards.
- Download both validation fills for the same day. From the project root, run `python3 research/issue-3/compare_fills.py ARCHIVE.zip DAY STARTER_FILLS.csv VARIANT_FILLS.csv` to reproduce that day's CARROT comparison. The archive checksum is in the [project README](../../README.md).
- A separate Codex agent reviewed the frozen code using 1,350 synthetic states. After reconnecting, Claude checked the CSV arithmetic and supported the same decision. A possible later experiment is to widen an ask only when flat or short, or a bid only when flat or long. This preserves quotes that reduce an existing position. Claude proposed checking those fills explicitly on fresh days. [Claude review](review.md#claude-review-after-sign-in)
