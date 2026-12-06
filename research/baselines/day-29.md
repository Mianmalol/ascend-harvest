# Official starter benchmark on data day 29

On December 5, 2026, Codex ran the exchange's unchanged starting template in Marco's official backtester. The exact editor download is [round3_starter.py](round3_starter.py), SHA-256 `ba627d1c06c1173d5b48157770b4ffe7b9ed68143daddef06c7f8beeb809824c`. To reproduce, use this code, select **Data day 29** and choose **Run backtest**. The exchange replays the bots and the selected strategy.

| Measure | Reported result |
|---|---:|
| Official P&L | +66,957.94 |
| Fills | 9,204 |
| Average / maximum CPU per call | 111.2 / 520.9 µs |
| Wall time | 20.3 seconds |
| CARROT family P&L | +23,356.47 |
| POTATO family P&L | +22,203.97 |
| BROCCOLI family P&L | +18,607.15 |
| VEGGIE_BASKET P&L | +2,784.22 |
| Trading cash interest | +6.15 |
| Storage, included in product P&L | −45.76 |

Starting balance was zero. The family totals include spot and the traded futures. This was a historical replay on one exploration day. Execution against competing player strategies, out-of-sample P&L and reproducibility across days remain to be evaluated. [Exchange](https://ascend-exchange.fly.dev/algo)
