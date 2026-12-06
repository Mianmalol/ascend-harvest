# Independent review of both frozen traders

The speed candidate produced the incumbent's exact ordered quotes and conversions on all 21,500 tested ticks. The midpoint challenger matched a separately written crop pricing rule on every eligible book and the incumbent on every other product. The independent reviewer was a Codex agent. The source files reviewed were the incumbent at `8ad12ce`, speed at `6d464d5` and midpoint at `64ad430`. [Frozen review plan](review-plan.md) · [Issue 6](https://github.com/Mianmalol/ascend-harvest/issues/6)

| Inputs | Ticks | All product books | Two-sided crop books | Crop entries changed by challenger | Other product entries compared |
|---|---:|---:|---:|---:|---:|
| Synthetic path, empty starting memory | 750 | 6,569 | 1,854 | 808 | 2,462 |
| Synthetic path, prior incumbent memory | 750 | 6,569 | 1,839 | 800 | 2,459 |
| Day 29 public archive, flat positions | 10,000 | 1,070,000 | 30,000 | 8,675 | 160,000 |
| Day 36 public archive, incumbent inventory | 10,000 | 650,000 | 30,000 | 10,293 | 160,000 |

The checker fed each trader its own memory each tick. It checked both order and product iteration order, including empty quote lists and skipped listings. The crop oracle used exact fractions for midpoint, inventory skew and the half-tick offsets before integer truncation. The synthetic books randomized insertion order and changed direction, coverage and spread. Cases included skipped and one-sided books, short and long limits, buy and sell fills, option kinds and futures with distinct crop limits. Reinitialization and old incumbent memory both worked.

The archive checks used each displayed price level. Day 36 supplied the prior tick's complete official incumbent fills and its accumulated positions to every trader. Day 29 used the declared flat path. The harness supplied a day observation and an empty market-trades dictionary. The three implementations do not use market trades or observation values for pricing. These shared-state tests determine whether the policy is implemented as intended. Official execution remains a separate check.

## Reviewer rerun of the CPU benchmark

The reviewer separately ran the speed author's original timing harness on the same machine, with the original 1,750 states on days 30–36 and eight interleaved repetitions. The median of per-repetition medians fell from 66.146 to 39.729 microseconds. The median of per-repetition p99s fell from 82.667 to 51.834 microseconds. Every repetition favored speed on both statistics, with paired improvements of 39.69–40.18% at the median and 34.55–37.80% at p99. This reproduces the timing criterion using the author's code. The separately written order comparison above addresses implementation parity. [Reviewer timings](review-cpu.csv) · [Author's measurements and design](speed.md)

```sh
python3 research/issue-6/speed_check.py data/raw/ascend_algo_round_3_data.zip data/raw/ascend-edge-study-fills.zip /tmp/issue6-cpu-review --days 30 31 32 33 34 35 36
```

## Official fill export check

The lead ran the two official replay pairs. The reviewer independently compared the ordered CSV records, including counterparties, and hashed the raw bytes of each complete export. On day 36 both also reproduced the full incumbent archive from the earlier study. The lead records official CPU and portfolio cards separately.

| Day | Fill rows per export | Units per export, all products | Bytes per export | SHA-256 for each matching export |
|---|---:|---:|---:|---|
| 29 | 9,699 | 38,863 | 271,426 | `19a62125897fa8ca819427125daf15d7917e0a835ad247d2d1c67330bc35f1d1` |
| 36 | 9,785 | 39,697 | 277,049 | `82817222f17191955586b301041cb8f158dc653d9c97068cd1daafe292fb8221` |

These checks use the exchange's bot-only fills and support execution equivalence there. Human competition can create different same-price fills. The lead decides speed selection using the separate CPU and P&L gates. For any new export discrepancy, compare the first differing timestamp, counterparty and product with the independent quote trace using that run's pre-tick positions.

## Reproduce

Use Python 3 with assertions enabled. The code loads the official data model from inside the market archive. Run from the integrated checkout. The archive names match the [private data release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs).

```sh
python3 research/issue-6/review_parity.py data/raw/ascend_algo_round_3_data.zip data/raw/ascend-edge-study-fills.zip
```

The program prints SHA-256 values for the three source files before the results. The frozen speed file hashes to `24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d` and midpoint to `2c2df36af88894a6359210c9d22c7d86a0432485bb555b3a4517919199fefa03`. To cross-check the official archive, use `shasum -a 256` on unmodified fill exports and count their data rows excluding the header.
