# Current-midpoint spot challenger

Codex mid6 froze [midpoint.py](../../../../strategies/forward-test/midpoint.py) on branch commit `64ad430` from main `3f2e8f5`, before seeing any challenger P&L. The candidate is identical in main commit `d1f4425`. Its SHA-256 is `2c2df36af88894a6359210c9d22c7d86a0432485bb555b3a4517919199fefa03`. The [faster-center incumbent](../../../../strategies/validated/center.py) has SHA-256 `6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25`. [Issue 6 protocol](https://github.com/Mianmalol/ascend-harvest/issues/6)

## Hypothesis and decision

Quoting around the current midpoint may earn more on CARROT, POTATO and BROCCOLI when the book moves away from its EMA. It may lose on reversals. The challenger changes one assignment in the three-crop branch and maintains the same EMA memory. In the issue's example, with flat positions and the book moving from 98/102 to 102/106, the incumbent quotes 101/105 and the challenger quotes 103/105. Both keep an EMA of 100.2. The basket and a carrot future both still quote 99/105.

The official bot-only comparison pairs days 22–29. These days already informed forecasting work. Even a favorable result here can justify only shadow testing. Days 37–39 together form the prospective comparison, using the issue's frozen shortlist rule of positive summed portfolio and combined crop gains, at least two portfolio wins in three days, positive portfolio gain after dropping its best day and zero risk-limit breaches. Ties count as non-wins.

## Historical results

**Keep the frozen midpoint challenger for shadow testing on days 37–39.** It gained 26,393.79 in portfolio P&L on the eight reused days, winning seven. Day 23 supplied 32.3% of the gain. Removing it leaves +17,856.32. The worst difference was −2,064.22 on day 29. The challenger's lowest standalone portfolio P&L was 41,033.95 on day 24. Marco’s accepted Day 37 submission uses the 50/50 faster-center blend. [Submission record](../../../../submissions/README.md)

| Day | Center portfolio | Midpoint portfolio | Portfolio change | Three-crop P&L change | Crop volume change |
|---:|---:|---:|---:|---:|---:|
| 22 | 57,566.09 | 57,968.08 | +401.99 | +402.85 | +1,847 |
| 23 | 33,933.73 | 42,471.20 | +8,537.47 | +8,542.30 | +2,091 |
| 24 | 34,240.93 | 41,033.95 | +6,793.02 | +6,788.47 | +1,849 |
| 25 | 62,891.98 | 63,072.97 | +180.99 | +181.91 | +2,160 |
| 26 | 64,074.44 | 69,024.01 | +4,949.57 | +4,949.74 | +2,207 |
| 27 | 41,832.97 | 47,187.41 | +5,354.44 | +5,350.72 | +1,752 |
| 28 | 73,047.34 | 75,287.87 | +2,240.53 | +2,236.65 | +2,109 |
| 29 | 67,678.40 | 65,614.18 | −2,064.22 | −2,064.46 | +2,054 |
| **Sum** | **435,265.88** | **461,659.67** | **+26,393.79** | **+26,388.18** | **+16,069** |

Across the three crops, total official P&L rose from 139,120.97 to 165,509.15. POTATO supplied +14,456.38 and CARROT +12,438.79, while BROCCOLI lost 506.99. Each day paired higher volume with lower five-tick markout per unit. Crop volume rose 11.0%, from 145,927 to 161,996 units. The pooled markout fell from 1.6166 to 1.5633, computed on 145,866 and 161,930 labeled units respectively. Summing the five-tick markout across labeled units gives 235,814 with center and 253,152 with midpoint. The five-tick measure excludes carry and longer-horizon position changes, which limits how much of the official P&L it can explain.

After each tick's fills, crops spent 2,298 of 240,000 crop-ticks at either limit with center (0.96%) and 1,621 with midpoint (0.68%). Both arms stayed within all three crop limits. The midpoint arm touched the limit only on BROCCOLI. [Paired daily results](results/midpoint-daily.csv) · [Per-crop diagnostics](results/midpoint-crops.csv) · [Official scores](../../../execution/runtime/results/replays.csv)

## Reproduction

Codex mid6 ran the [historical comparison script](https://github.com/Mianmalol/ascend-harvest/blob/0d21c8d392ecca872e573d095ac9cf08a3e03afb/research/issue-6/compare_midpoint.py) (branch revision `119f283`, identical on main at `0d21c8d`) on the frozen Harvest III market history, the official fill archive `ascend-issue6-fills.zip` (SHA-256 `16f86225d158ad4df3d94960d65218093baa2e0b6141ddf75316495162f240c3`) and [the official replay scores](../../../execution/runtime/results/replays.csv). The fills ZIP must contain `center/day_22.csv` through `center/day_29.csv` and the corresponding `midpoint/` members. Additional arms or days are ignored. Download both ZIPs into `data/raw` and run from the repository root with Python, pandas and NumPy installed. [Current comparison script](compare_midpoint.py) · [Frozen inputs](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs)

```sh
python3 research/hypotheses/crop-pricing/full-midpoint/compare_midpoint.py \
  data/raw/ascend_algo_round_3_data.zip data/raw/ascend-issue6-fills.zip research/execution/runtime/results/replays.csv \
  /tmp/midpoint-daily.csv /tmp/midpoint-crops.csv
```

The daily file contains official portfolio and summed three-crop P&L, fill counts and unit volumes for both arms, plus paired changes (midpoint minus center). Standalone daily scores start flat. The script verifies each fill CSV's hash and fill count against its score record, then checks each crop's exported volume and ending inventory. The crop file preserves signed drift, spread capture, unit coverage and post-fill inventory statistics by arm and day.

Five-tick markout for a buy is the midpoint five ticks later minus the fill price. For a sell the sign reverses. Both endpoints must have a two-sided book for that crop on the same day. All 240,000 crop books in the frozen history have both sides. Fills in the last five ticks of a day have no forward label. Pool markout by labeled units. A crop-tick at limit means the crop's post-fill position equals either signed limit. The eight-day exposure denominator is 240,000 crop-ticks per arm. Neither diagnostic includes carry or predicts how other players would affect the queue.

**Independent review.** Codex independent6 used a separate Python standard-library implementation. It reproduced the paired official score changes, all 16 arm-day markout and volume rows, and reconciled the signed volume and ending inventory for all 48 arm-day-crop combinations. Dropping day 23 still leaves +17,856.32. Its calculations also found higher volume and lower markout per unit in the midpoint arm. [Independent review and command](../../../execution/runtime/review.md#midpoint-challenger-economic-review)

**Question given to the reviewer.** Reconcile daily filled units and final crop inventories from the signed exports. Does the paired portfolio gain keep its sign after the strongest day is removed, and do changes in crop markout and volume support the same interpretation?
