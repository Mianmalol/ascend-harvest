# Ascend Algo Challenge

Marco’s optimized faster-center trader is the accepted Day 37 entry. The simulation is scheduled for Monday, December 7, 2026 at noon Eastern. [Current decision](STATUS.md) · [Exchange receipt and frozen source](submissions/README.md)

| Where to start | What you can find |
|---|---|
| [Strategies by outcome](strategies/README.md) | Runnable traders, the benchmark each faced, their results and the next forward test |
| [Research by question](research/README.md) | Hypotheses, protocols, measured results and execution diagnostics |
| [Plot gallery](research/plots/README.md) | Browse crop returns, spot and futures prices, option premiums and weather events. Each figure explains the expectation, the observation and the next test. |
| [Working instructions](AGENTS.md) · [Open issues](https://github.com/Mianmalol/ascend-harvest/issues) | Where to put new work and how Codex and Claude coordinate reviews |

## What Marco is trying to do

Ascend runs submitted Python traders against bots and other players. The leaderboard ranks cumulative simulated profit and loss. Marco wants a reproducible choice for Day 37 while studying for a midterm, and enough context here for a fresh Claude Code or Codex session to work independently. His original invitation described Round 1, Harvest, with 14 pre-round days and a SUNLIGHT_INDEX product. The authenticated dashboard on December 5 showed **Round 3, Harvest III**. Use the Round 3 rules and archive below for this decision.

Marco's exchange login name is **Marco**. Use the [exchange dashboard](https://ascend-exchange.fly.dev/algo) to check the current round, run an official backtest or confirm the submission state. His private GitHub repository is `Mianmalol/ascend-harvest`. The exchange password is stored as the GitHub Actions repository secret `ASCEND_EXCHANGE_PASSWORD`. GitHub exposes its value only to workflows that explicitly reference it. Local agents can use the exchange's signed-in browser session. The private data release and research files are sufficient for offline analysis. Live submission is a separate action that Marco authorizes.

## Round 3 snapshot, December 5, 2026

The exchange showed Day 37 open for Monday, December 7 at noon Eastern. The published schedule was Monday, Wednesday and Thursday at noon. Check the dashboard for the current day before submitting. [Ascend Algo dashboard and rules](https://ascend-exchange.fly.dev/algo)

- Each day has 10,000 ticks. Positions start flat and are marked to fair value at the close. Same-price bot quotes have priority. Player orders expire at the end of the tick.
- The spot limits are CARROT ±80, POTATO ±100, BROCCOLI ±40 and VEGGIE_BASKET ±30. The published basket composition for storage is two carrots, three potatoes and one broccoli. The round also lists crop futures and options.
- Interest and storage affect scored P&L. The official backtest replays the day's bots with one player algorithm.

### Implementing a trader

`Trader.run(state)` returns `(orders_by_product, conversions, traderData)`. The sample uses zero conversions and a JSON string to carry memory to the next tick. The runtime limit is 400 ms per call and the memory string limit is 50,000 characters. Positive order quantities buy and negative quantities sell. If possible fills would breach a product's limit, the engine rejects all of that product's orders for the tick. CPU time breaks same-price ties among players after the bots. The latest live submission at the cutoff continues on subsequent scheduled days until replaced.

Weather and pest alerts appear in `state.observations.plainValueObservations`. Futures and options also expose market-maker open interest under `oi_<SYMBOL>` with a two-tick lag. Only the trader's own fills identify counterparties. Futures have individual limits of ±30 for CARROT, ±40 for POTATO and ±15 for BROCCOLI. Each option symbol has a ±50 limit. Contracts settle in cash. Spot crops and the basket incur storage on long inventory; spot, basket and option trading cash earns or pays interest. The basket's published storage composition does not establish a conversion trade.

The starter quotes spot and futures around a smoothed midpoint, shifts quotes with inventory and skips options. The submitted version moves the three crop spot quotes more quickly when the book changes. Its walkthrough gives the pricing formula, order sizes and a worked CARROT example. [Starter source](strategies/baseline/round3_starter.py) · [Submitted strategy walkthrough](research/execution/runtime/README.md)

## Market history

The initial dataset covers days 22–36. The archive contains one prices, trades and observations CSV per day, plus datamodel.py. The CSV delimiter is a semicolon. On Marco's Mac, the archive is in `~/Downloads/ascend_algo_round_3_data.zip`. The [private Day 37 data release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs) contains that exact archive, eight initial validation fill exports, and the 21 primary plus four attribution runs for the edge study, organized by strategy and day. With repository access, download the assets from any machine using the command below.

```sh
gh release download harvest-iii-day37-inputs --repo Mianmalol/ascend-harvest --dir data/raw
```

Issue 5 added 28 official basket comparisons and four repeat runs. The release asset `ascend-basket-flow-fills.zip` contains all 32 full fill exports. The study records Claude's review, the forecast and accounting checks, and the Day 37 decision. [Basket flow research and reproduction commands](research/hypotheses/basket-flow/README.md)

Issue 6 verified the order-equivalent faster implementation on official days 29 and 36, and measured the full-midpoint challenger on days 22–29. The release asset `ascend-issue6-fills.zip` contains the 19 complete fill exports. [Monday trader, research results and step-by-step strategy](research/execution/runtime/README.md)

For newly released days, use **Market data → all days (zip)** on the exchange. Later downloads may include more days.

SHA-256 of the initial archive is `dbacf4b5c8d9ed980f30dacd706b81cb3aeb60d2dbecd79fdfca7bbe74837e04`. Store frozen input files as private release assets. Commit research scripts, compact results and the commands needed to reproduce them.
