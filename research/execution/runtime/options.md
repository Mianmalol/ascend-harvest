# Execution time of options v1

**Options v1 fast sends options v1's exact orders for about a quarter less exchange CPU: 71–75 µs per call against 88–100 µs on the 65-contract days that match Days 37–39, with identical official P&L on all five replayed days.** Marco asked for under 20 µs, because at the same price the exchange queues players by the CPU their `Trader.run` used that tick. That target is out of reach while every contract is quoted: on the exchange's Python 3.11, just reading the best bid, best ask and position of the 65 books takes 18 µs. [Fast trader](../../../strategies/forward-test/harvest_options_v1_fast.py) · [Options v1](../../../strategies/forward-test/harvest_options_v1.py) · [Check script](options_check.py) · [Probes](probes/)

Claude Code (Opus 5.5) measured and wrote this on December 6, 2026. Every number below is an official bot-only backtest unless marked local.

## What the exchange times

| Probe | Exchange CPU per call (day 36) | What it shows |
|---|---:|---|
| Empty trader (`return {}, 0, ""`) | 2.1 µs | Fixed cost of a call |
| Same, returning 130 resting orders it built once | 2.1 µs | Handling returned orders is not timed |
| Read best bid, best ask and position of all 65 books, no orders | 18.4 µs | Floor for any trader that quotes every contract |
| Engine probe | | `order_depths`, `listings` and `position` are new objects every tick; `Order` objects returned earlier are not changed; bids are not stored best-first, so `max()`/`min()` stay |

The exchange runs Python 3.11 (it has `operator.call` but not `itertools.batched`) and allows only a short list of imports (no `sys`, `gc` or `threading`). The site's rule: "algorithms in order of the CPU time their Trader.run used that tick, fastest first."

## Where the time goes

An instrumented copy of the fast trader on day 36 (instrumentation adds about 3 µs): reading the books 18.3 µs, spot crops, basket and near futures (10 contracts) 15.8 µs, far futures (9) 10.6 µs, options (46) 22.3 µs, call overhead 0.8 µs. The same code takes 41–44 µs locally on Python 3.11; the exchange is 1.7 times slower, most likely because the matching engine runs between calls and leaves our data out of the CPU caches. Local timings with cooled caches were noisy and did not settle the ratio.

## What changed

The rules, sizes and rounding are options v1's. The fast version reads all books with chained `map()` calls, keeps the EMAs in a list, takes inventory leans and order sizes from tables filled by options v1's own formulas, and reuses an option's order list when its best bid, best ask and position repeat (about 2 new combinations per tick). It saves `traderData` every 100 ticks instead of every 10. If any book is missing or one-sided, the tick goes through a plain path that follows options v1 line for line. Bid and ask clamps skip `int()` when the cap binds; the comparison uses the same float options v1 rounds, so the result is identical.

## Checks

| Check | Result |
|---|---|
| Local order parity, random inventories often at limits, days 22, 27, 30, 33, 34, 35, 36 (Python 3.11) | 0 mismatches in 70,000 ticks |
| Same with a 2% chance per tick of a dropped book or an empty side, days 27, 33, 36 (Python 3.11 and 3.13) | 0 mismatches in 40,000 ticks |
| Official replays, fast version vs options v1 | Identical P&L on days 23, 31, 34, 35 and 36 (table) |

| Day | Contracts | Options v1 P&L | Fast P&L | Options v1 CPU | Fast CPU |
|---:|---:|---:|---:|---:|---:|
| 23 | 107 | 142,877 | 142,876.75 | 132 µs | 109.2 µs |
| 31 | 107 | 72,726 | 72,725.98 | 180 µs | 122.1 µs |
| 34 | 65 | 130,132 | 130,132.11 | 95 µs | 70.6 µs |
| 35 | 65 | 123,622 | 123,621.69 | 100 µs | 75.4 µs |
| 36 | 65 | 128,643 | 128,643 | 87.5–99 µs | 71.0, 72.4 µs |

Options v1 figures come from [the options study replays](../../hypotheses/derivatives/options-mm/results/replays.csv) and a rerun before submission (87.5 µs). Days 23 and 31 still list the series that expired on day 33, whose one-sided books send many ticks through the plain path. Per-call maxima were 1–4 ms for the fast version.

## Why not 20 µs

Reading 65 books costs 18 µs, and a tick's quoting work in Python 3.11 adds roughly 0.5–1.5 µs per contract even with caching. A 20 µs trader therefore has to quote far fewer contracts or use much simpler rules, and both change P&L. Two alternatives tested here made no difference on the exchange: per-option last-state reuse (71.7 µs) and per-option caches (local only).

A separate study of earlier rounds' counted days found that 54–95% of spot volume traded inside the bots' spread, mostly two or more ticks inside, so on player days other players were usually ahead of a one-tick-inside quote on price rather than on CPU. Price placement may matter more than CPU for queue position.

## Handoff

- **Submitted** at Marco's request on December 6 at 5:04 PM Eastern as the Day 37 entry ([ledger](../../../submissions/README.md)).
- **Author:** Claude Code (Opus 5.5), December 6, 2026. Trader SHA-256 `a9c432165c5334e77630ec798eb4eff3848234d847b650788db65d7dc203c93f`.
- **Data:** official backtests from the signed-in exchange page, one at a time, 20 s apart; local checks on the Round 3 archive.
- **Command:** see the check script's docstring; probes are in [probes/](probes/).
- **Reviewer question:** rerun the fast file on days 22 and 30 (not replayed here). Do P&L and fills match options v1 exactly?
