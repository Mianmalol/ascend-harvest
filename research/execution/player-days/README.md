# How do hybrid v2 and options v1 fare on days with other players?

**In a local replay of the six earlier-round days on which real players traded, both traders lost money under every fill assumption tried, while the same replay gives them steady profits on Round 3's bot-only days.** Hybrid v2 lost 64,902 to 126,795 over the six days. Options v1 lost more under every assumption: 113,802 to 216,708. The live Day 37 entry, options v1 fast, sends the same orders and gave identical replay P&L on the three days checked. On bot-only days 22–36 the same replay gives hybrid v2 +58,491 a day and options v1 +121,675 a day. The cause is visible in the recorded trades. On player days other players quote inside the bots' spread, most of them closer to the middle than we do. The orders that still reach our price are followed by prices moving against us. This is a replay with known limits, not an exchange result. The live Day 37 result will be the first direct test. [Figure](../../plots/player-days/README.md) · [Replay results](results/replays-player-days.csv) · [Recorded-trade statistics](results/tape-player-days.csv)

![Left: daily replay P&L of hybrid v2 and options v1, positive on all 15 bot-only days and mostly negative on the six player days. Right: on bot-only days 92% of spot volume trades at the bots' best price; on player days 43–89% trades inside the spread, 24–51% two or more ticks inside.](../../plots/player-days/stress-test.png)

## Terms

- **Player day.** One of the counted days of an earlier round on which everyone's submitted algorithm traded against the bots and each other: Round 1 days 1–3 and Round 2 days 19–21. The exchange publishes their prices, trades and observations without trader names. **Bot-only day.** A data day such as Round 3 days 22–36, where only bots trade. The exchange's official backtest replays these.
- **Touch.** The best bid and best ask of the bots' recorded book. **Inside.** Strictly between them. Hybrid v2 and options v1 quote at most one tick inside the touch.
- **Print.** One recorded trade. **Taker.** The side that crossed the spread to trade.
- **Edge.** On one of our fills, the distance from the fill price to the midpoint at that tick, signed so that buying below or selling above the mid is positive. **Markout at k ticks.** The same quantity measured against the midpoint k ticks later. It shows what the fill was worth after the price moved. Positive values earn money, and a fill that is picked off has positive edge but a negative markout.

## Setup

- **Traders.** `strategies/forward-test/harvest_hybrid_v2.py` (SHA-256 `87d1671c…`) and `strategies/forward-test/harvest_options_v1.py` (SHA-256 `faf91189…`) at main `5fb8567`, unchanged.
- **Days.** Player days: Round 1 days 1–3 (CARROT, POTATO, BROCCOLI, VEGGIE_BASKET and SUNLIGHT_INDEX, no derivatives) and Round 2 days 19–21 (the four Round 3 spot products plus 42 options, seven strikes per crop expiring after day 33, no futures). Comparator: the same traders in the same replay on Round 3 bot-only days 22–36, which earlier research had already used.
- **Data.** The exchange's "all earlier days (zip)" archive, `ascend_algo_earlier_rounds.zip`, SHA-256 `ed88d2cb68a84cbe53a4ef696c39b7e08fc4834441fb0cbfde131d8a0bee2bdf`, downloaded December 6, 2026. It is in the project's shared files and on Marco's Mac. It still needs uploading to the private release, because this session's proxy refuses binary uploads. Round 3 inputs come from the release archive `ascend_algo_round_3_data.zip`.
- **Live entry.** `harvest_options_v1_fast.py` (SHA-256 `a9c43216…`, submitted 5:04 PM December 6) replaced options v1 while this study ran. Its replay P&L equalled options v1's on Round 2 days 19 and 21 (all prints, ties to us) and Round 1 day 3 (inside only), and it raises the same `KeyError` on Round 1.
- **Round 1 needs one change.** Both traders look up every non-derivative symbol in `SPOT_LIMITS`. On Round 1 the unknown `SUNLIGHT_INDEX` raises `KeyError` on every tick, so as written they trade nothing all day. The replay hides that symbol from the traders' listings. A new spot product on a live day would stop either trader the same way.

## The replay and how far to trust it

`replay.py` is not the exchange engine. Each tick it hands the trader the recorded book and fills the trader's orders like this:

1. Orders that cross the recorded book fill against its visible levels. Neither trader sends any.
2. Resting quotes fill against that tick's recorded prints, read as incoming orders. A print at or above the best ask is a taker buy, one at or below the best bid is a taker sell, and a print inside the spread is a buy above the mid or a sell below it. Our ask fills from taker buys printed at prices at or above it, up to each print's quantity, and bids fill symmetrically.
3. Nothing reacts to us: the book, the other prints and the closing prices are the recorded ones. Positions are marked at the last recorded midpoint. Interest and storage are left out.

On a bot-only day the recorded prints are bot takers that would have traded with a better quote. On day 29 speed.py's official fill at tick 100 (sold 3 at 830) matches a recorded taker buy of 3 at the bots' 831 on the same tick. **Calibration on Round 3 bot-only days 22–36** ([per day](results/calibration-r3.csv)):

| Trader | Official backtests | This replay | Day-by-day correlation |
|---|---:|---:|---:|
| Hybrid v2 | 940,588 | 877,368 | 0.91 |
| Options v1 | 1,815,912 | 1,825,121 | 0.98 |

The replay finds 10–20% less spot volume than the official run, because some bots (B07 most often on day 29) buy or sell only at prices better than the bots' quotes and never appear in the record. It finds slightly more futures and option P&L, partly because it marks at the mid instead of the exchange's fair value.

**On player days the replay cannot know who would have filled us.** The exchange first matches each player's orders against the bots' quotes, then crosses player against player in a batch auction, and only then lets taker bots hit what is left. A print at the touch can therefore be a taker bot, which would have traded with our better quote first, or another player trading with the bots, which would never reach us. A print at exactly our price can go to us or to a faster player. Four assumptions bracket this:

| Assumption | Which recorded prints can fill us |
|---|---|
| All prints, ties to us | Every print at or past our price; we win every tie at our own price (fastest player). |
| All prints, ties to others | Only prints strictly worse for the taker than our price; we lose every tie. |
| Half, ties to others | As the line above, but only half of each print's quantity. |
| Inside only, ties to us | Prints at or past the touch are treated as players trading with the bots and cannot fill us. Only trades inside the spread at our price can. |

None of these models the bots reacting to us, other players changing their behaviour because we are there, or the inventory those players would no longer hold.

## Results

**Day P&L in the replay** (options v1 lost on all six player days under every assumption; hybrid v2 had at most one small positive day per assumption):

| Trader | Assumption | R1 d1 | R1 d2 | R1 d3 | R2 d19 | R2 d20 | R2 d21 | Six days |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Hybrid v2 | All prints, ties to us | −1,287 | −38,483 | −43,524 | −34,020 | +3,545 | −13,025 | **−126,795** |
| Hybrid v2 | All prints, ties to others | −3,191 | −21,601 | −43,655 | −37,532 | −3,425 | −15,552 | **−124,956** |
| Hybrid v2 | Half, ties to others | +1,004 | −9,759 | −35,719 | −29,457 | −15,980 | −20,455 | **−110,365** |
| Hybrid v2 | Inside only, ties to us | +5,102 | −14,448 | −26,971 | −11,039 | −7,078 | −10,467 | **−64,902** |
| Options v1 | All prints, ties to us | −6,644 | −48,592 | −50,153 | −44,437 | −8,336 | −47,600 | **−205,762** |
| Options v1 | All prints, ties to others | −6,005 | −31,145 | −47,228 | −52,116 | −17,080 | −63,134 | **−216,708** |
| Options v1 | Half, ties to others | −1,572 | −13,648 | −35,844 | −38,494 | −37,636 | −54,790 | **−181,986** |
| Options v1 | Inside only, ties to us | −2,422 | −33,835 | −29,722 | −15,104 | −16,184 | −16,536 | **−113,802** |

On bot-only days 22–36 the same replay gives hybrid v2 between +30,576 and +75,171 every day and options v1 between +57,732 and +148,477. Options v1 did worse than hybrid v2 on all six player days under all four assumptions, by 48,900 to 91,753 in total. Its triple quote sizes carry three times the inventory into moves, and its option quotes lost on Round 2 under all four assumptions (865 to 68,188).

**Where the losses come from** (six-day sums; options exist only on Round 2):

| Trader | Assumption | Spot crops | Basket | Options |
|---|---|---:|---:|---:|
| Hybrid v2 | All prints, ties to us | −28,680 | −98,116 | – |
| Hybrid v2 | Inside only, ties to us | −46,760 | −18,142 | – |
| Options v1 | All prints, ties to us | −31,281 | −112,908 | −61,573 |
| Options v1 | Inside only, ties to us | −67,044 | −45,892 | −865 |

**Our fills catch the spread but lose it within 50 ticks** ([per day](results/fill-markouts.csv)). Per unit, volume-weighted, hybrid v2:

| Fills | CARROT edge → 50-tick markout | POTATO | BROCCOLI | Basket |
|---|---|---|---|---|
| Bot-only days 22–36 | 1.87 → **+1.45** | 1.44 → +0.96 | 2.28 → +1.47 | 5.09 → **+3.22** |
| Player days, all prints, ties to us | 1.68 → **+0.09** | 1.40 → +0.40 | 2.11 → −0.13 | 4.92 → **−4.01** |
| Player days, inside only, ties to us | 1.46 → −0.11 | 1.02 → +0.13 | 1.89 → −0.20 | 4.65 → −2.72 |

Options v1's option fills on Round 2 went from an edge of 1.3–2.2 to a 50-tick markout of −0.8 to +0.2, against 2.30 → 2.28 on bot-only days. The losses accumulate steadily through the day rather than in one jump (Round 1 day 3: −2.5k after 1,000 ticks, −20k after 4,000, −43.5k at the close). The basket's price moves by hundreds over a day as on bot-only days, and the basket position of ±30 sits on the wrong side of those moves.

## What the players did

From the recorded trades alone ([player days](results/tape-player-days.csv), [bot-only days](results/tape-bot-days-r3.csv), produced by `analyze_tape.py`):

- **Volume.** Spot and basket volume was 77k–182k a day against 24k–26k on every bot-only day. Option volume on Round 2 was 143k–181k a day against about 27k on Round 3's bot-only days.
- **Where it traded.** On bot-only days no spot trade prints inside the spread. On player days 43–89% of spot and basket volume did, and 24–51% printed two or more ticks inside, where it was ahead of our one-tick-inside quotes. Only 18–38% printed exactly one tick inside, where we would have to compete on speed. Options looked the same: 72–94% inside, 25–61% two or more ticks inside. The most common inside print was 5 lots on CARROT (2,005 of 4,604 inside prints on Round 2 day 21), which suggests a widely used quote size.
- **How fast prices moved.** Unchanged. Spreads (CARROT 5.5, basket 12.0), the average absolute midpoint move over 1, 10 and 100 ticks, and short-horizon mean reversion matched the bot-only days within about 15%. The basket's gap to two carrots, three potatoes and a broccoli closed at a similar rate.
- **Who traded at the bots' prices.** On bot-only days these prints are 1–6 lot bot takers whose trades the price then moves away from (50-tick markout −2.2 CARROT, −3.9 basket per unit for the taker). On player days the same prints were larger (CARROT mean 9.2 lots against 5.0 on Round 2 day 21) and the price followed them: 50-tick taker markout −1.6 to +2.5 for crops, around zero on average, and +2.2 to +7.1 for the basket. Those are mostly players, informed or moving the bots' prices, trading with the bots.
- **How informed the incoming orders were overall.** Taker markout at 50 ticks averaged −1.6 to −2.5 per unit for crops and −4.6 for the basket on bot-only days (the maker keeps most of the spread). On player days it was −0.5 to +1.2 for crops and +0.8 to +4.7 for the basket (the maker keeps nothing, or loses).

## What this implies for live days

- The bot-only backtest P&L of both traders (941k and 1.82M over 15 days) is not a forecast of live P&L. Their edge is a quote one tick inside the bots that collects uninformed bot flow. On the earlier player days the faster or tighter players took most of that flow, and what remained moved against us.
- More size is worse in that environment. Options v1's triple quotes and option quotes add profit on bot-only days and add losses in every player-day assumption here.
- The basket is the most exposed product. Its quotes center on a 20-tick average without the midpoint blend the crops use, and the flow that hits it on player days is the most informed.
- Being fast matters only at our exact price, and 24–51% of the volume printed ahead of that price on these days.

## Limitations

- These are Round 1 and Round 2 days, with different products, bots and players than Round 3. Players may have changed their code since. Round 3 has futures, which these days lack.
- The replay cannot model the exchange's matching order, bots reacting to our trades, or other players' fills and inventory changing because we took some of their flow. The four assumptions bracket fill quantity and queue position, not those reactions.
- Marks use the closing midpoint. The exchange marks at a hidden fair value, and option marks carry 10–30 per lot of noise (see the [options study](../../hypotheses/derivatives/options-mm/README.md)). Interest and storage are omitted.
- Six days, all already published, and the traders were not tuned on them. No variant was tested here.

**Later change (December 6, order-flow study).** `replay.py` gained `--hide-own`: the quantity that filled us is removed from the next tick's `market_trades`, as on the exchange, where our own fills appear only under `own_trades`. It is off by default, so the tables above are unchanged. Traders that read the trade tape, such as flow v1, are replayed with it on. [Order-flow study](../../hypotheses/order-flow/README.md)

## Reproduce

Python 3 with no extra packages (the figure needs matplotlib and pandas). Unzip `ascend_algo_earlier_rounds.zip` into `data/raw/earlier` and the Round 3 archive into `data/raw/round_3`; the Round 3 `datamodel.py` serves both.

```sh
cd research/execution/player-days
E=../../../data/raw/earlier; R=../../../data/raw/round_3; S=../../../strategies/forward-test
SC="--scenario all_ties_us:us:1.0 --scenario all_ties_others:others:1.0 --scenario half_ties_others:others:0.5 --scenario inside_ties_us:us:1.0:notouch"
python3 run_days.py /tmp/pd_r1.csv --data $E/round_1 --datamodel $R --round 1 --days 1,2,3 --exclude SUNLIGHT_INDEX \
    --trader hybrid_v2=$S/harvest_hybrid_v2.py --trader options_v1=$S/harvest_options_v1.py $SC --fills-dir /tmp/fills_pd
python3 run_days.py /tmp/pd_r2.csv --data $E/round_2 --datamodel $R --round 2 --days 19,20,21 \
    --trader hybrid_v2=$S/harvest_hybrid_v2.py --trader options_v1=$S/harvest_options_v1.py $SC --fills-dir /tmp/fills_pd
python3 run_days.py /tmp/r3.csv --data $R --datamodel $R --round 3 --days 22,23,24,25,26,27,28,29,30,31,32,33,34,35,36 \
    --trader hybrid_v2=$S/harvest_hybrid_v2.py --trader options_v1=$S/harvest_options_v1.py --fills-dir /tmp/fills_r3
python3 analyze_tape.py /tmp/tape-player-days.csv $E/round_1/prices_round_1_day_1.csv $E/round_1/trades_round_1_day_1.csv ...
python3 fill_markouts.py /tmp/fill-markouts.csv PRICES.csv /tmp/fills_pd/hybrid_v2_all_ties_us_r1_d1.csv hybrid_v2:all_ties_us ...
cd ../../.. && python3 research/plots/player-days/plot_stress.py research/execution/player-days/results /tmp/stress-test.png
```

`results/replays-player-days.csv` is the concatenation of the two player-day runs. One day of options v1 takes about 15 seconds on Round 3 and 5 seconds on Round 2.

## Handoff

Author: Claude (project thread "Stress test strategies on real player days"), December 6, 2026. Tested revision: main `5fb8567` traders, replay code in this folder. No exchange backtest or submission was run for this study. Review status: not yet reviewed. This is one implementation run once, with no independent recalculation.

**Question for the reviewer.** Does the "inside only, ties to us" assumption still overstate how much informed flow reaches us? A test that could tell: on the live Day 37 fills of the submitted trader, compare the 50-tick markout of fills whose counterparty is a player with those whose counterparty is a bot, and compare the fill volume per day with this replay's range.
