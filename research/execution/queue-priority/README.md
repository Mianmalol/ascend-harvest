# How concentrated was the historical crop edge in inside-spread fills?

Across days 30–36 the incumbent's three spot crops earned **22,056.5 more units of five-tick fill markout** than the starter. Removing an equal hypothetical fraction of inside-spread markout from both fixed paths would erase that difference at **88.28%**. This threshold describes the sensitivity of these particular fills. Live queue competition, the distribution of lost fills and portfolio P&L after changed inventory are unknown.

| Observed placement against public touch | Starter volume | Incumbent volume | Starter five-tick contribution | Incumbent five-tick contribution | Paired difference |
|---|---:|---:|---:|---:|---:|
| Inside | 109,195 | 126,079 | 176,592.5 | 201,577.5 | +24,985.0 |
| At touch | 1,298 | 1,162 | 2,712.0 | 2,342.0 | −370.0 |
| Behind touch | 1,054 | 333 | 3,558.0 | 999.5 | −2,558.5 |
| **All** | **111,547** | **127,574** | **182,862.5** | **204,919.0** | **+22,056.5** |

The hypothetical paired difference equals `22,056.5 − 24,985h`, where h is the fraction of inside volume lost at unchanged average markout in each arm. The endpoints are +22,056.5 at zero loss and −2,928.5 at complete loss. The same formula also assumes every at-touch and behind-touch contribution stays intact. Fill quality could change if another player selectively takes profitable or adverse fills. Inventory, subsequent quotes, future fills, carry and closing marks would then need to be recomputed to estimate portfolio P&L.

| Day | Difference with all observed fills | Inside contribution difference | Difference after removing all inside contribution |
|---|---:|---:|---:|
| 30 | +3,843.5 | +4,412.5 | −569.0 |
| 31 | +2,816.5 | +3,143.5 | −327.0 |
| 32 | +2,884.5 | +3,258.0 | −373.5 |
| 33 | +3,169.0 | +3,568.0 | −399.0 |
| 34 | +3,038.5 | +3,493.0 | −454.5 |
| 35 | +2,961.0 | +3,306.0 | −345.0 |
| 36 | +3,343.5 | +3,804.0 | −460.5 |

## Computation and handoff

The Codex independent reviewer froze the method at `17157a5` using main `3f2e8f5`, then ran the seven previously studied days for CARROT, POTATO and BROCCOLI. Each original quote used that arm's own pre-tick inventory and fair estimate. All 57,034 observed crop fill rows matched their reconstructed limit prices. Fills on each side and tick fit within posted quantity. Placement is measured against the original same-side public touch. Markout equals signed quantity times the difference between midpoint five ticks later and fill price. A missing same-day midpoint excluded 46 starter and 60 incumbent units from markout. The volumes include those units. All 42 product/day/arm results reproduce published total crop volume, end position, eligible units and markout per unit. [Protocol](../runtime/review-plan.md) · [Product and day breakdown](results/queue-daily.csv) · [Published diagnostics](../fill-quality/results/replay-fill-diagnostics.csv) · [Issue 6](https://github.com/Mianmalol/ascend-harvest/issues/6)

The history archive SHA-256 is `dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04`. The historical official fill archive hashes to `e1d07eb4b384e0997c646513273530bb60dd24e02715f1b113c8b7362c70861d`. Run with Python 3 from the repository root after retrieving these two archives. [Private release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs)

```sh
python3 research/execution/queue-priority/queue.py data/raw/ascend_algo_round_3_data.zip data/raw/ascend-edge-study-fills.zip /tmp/queue-daily.csv
diff -u research/execution/queue-priority/results/queue-daily.csv /tmp/queue-daily.csv
```

The reviewer question for the lead is whether treating buy improvements above the best bid and sell improvements below the best ask as inside reproduces every placement group and the paired break-even. A separate check of the raw exports for both traders found that all 37,671 noncrop fill rows per arm matched in price, quantity, counterparty, timestamp, product and order across the seven days. All observed differences between arms therefore came from crop fills. The official parity and speed tests supported the submitted Day 37 trader. The midpoint challenger has a separate forward comparison on days 37–39. [Runtime results and forward criteria](../runtime/README.md)
