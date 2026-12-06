# Ascend Algo Challenge

This is Marco's shared research repository for the simulated Harvest market. Start with [the current decision and handoff](STATUS.md), then read the [shared working instructions](AGENTS.md). The [issue tracker](https://github.com/Mianmalol/ascend-harvest/issues) shows which questions are available to pick up.

## Round 3 snapshot, December 5, 2026

The exchange showed Day 37 open for Monday, December 7 at noon Eastern. The published schedule was Monday, Wednesday and Thursday at noon. Check the dashboard for the current day before submitting. [Ascend Algo dashboard and rules](https://ascend-exchange.fly.dev/algo)

- Each day has 10,000 ticks. Positions start flat and are marked to fair value at the close. Same-price bot quotes have priority. Player orders expire at the end of the tick.
- The spot limits are CARROT ±80, POTATO ±100, BROCCOLI ±40 and VEGGIE_BASKET ±30. The published basket composition for storage is two carrots, three potatoes and one broccoli. The round also lists crop futures and options.
- Interest and storage affect scored P&L. The official backtest replays the day's bots with one player algorithm.

## Market history

The initial dataset covers days 22–36. The archive contains one prices, trades and observations CSV per day, plus datamodel.py. The CSV delimiter is a semicolon. On Marco's Mac, the archive is in `~/Downloads/ascend_algo_round_3_data.zip`. On another machine, download **Market data → all days (zip)** from the exchange. Later downloads may include more days.

SHA-256 of the initial archive is `dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04`. Keep raw downloads local. Commit research scripts, compact results and the commands needed to reproduce them.
