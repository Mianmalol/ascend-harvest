# Where the money goes on player days, and what we are still missing

**Author:** Claude (lead agent for this thread), December 6–7, 2026. **Revision studied:** main at `17b536f`; the live Day 37 entry `strategies/forward-test/harvest_flow_v1.py` (SHA-256 `9b02aa18…8682`) was read and timed, not changed. **Status:** after Marco agreed to the build plan, a new trader, flow v2, was written, scored and reviewed, and at his request submitted as the Day 37 entry on December 6 at 10:16 PM Eastern ([section 9](#9-flow-v2-the-basket-taker-built-and-scored)). Flow v1 itself was never edited.

Marco's question: on the local player-day replays we are barely above water, far from 100,000 a day. What are we missing, which edges have we not found, and how do we cut CPU time by at least half?

## The answer in short

1. **On player days the money goes to whoever crosses the spread, most of all in the basket.** Orders that trade against the bots' own basket quotes earned about **73 thousand a day** after paying the spread (six-day average, marked 200 ticks later; 68 thousand marked at the close). On bot-only days the same kind of order loses 17 thousand a day. [Section 2](#2-where-the-money-went)
2. **We have been on the paying side.** Quotes resting inside the bots' spread, which is what every one of our entries does, lost **34–92 thousand a day** as a group on all six player days. Flow v1 avoids most of that loss; it does not join the winning side. [Section 2](#2-where-the-money-went)
3. **We could not find what tells the takers when to trade from the order book alone.** A forecast built from the basket's premium over its crops, the bots' two quote layers, trend and size imbalance, fitted on bot days, earns about nothing on player days (+0.3 and +2.4 thousand a day). Adding other traders' order flow to the same fit earns **+13.4 and +9.6 thousand a day** on the two player rounds, positive on all six days. So what we can copy today is the takers' direction, one tick late. [Section 3](#3-what-tells-the-takers-when-to-trade)
4. **Joining them late still pays in simulation, at 10–16 thousand a day, not 100.** A rule that holds 30 baskets in the direction of recent one-way trading, taking the bots' quote, earned +16 thousand a day on both rounds, or +14 and +10 thousand if it loses every same-tick race for the bots' quote. Added to flow v1 in place of its basket quoting, that puts us near 15–19 thousand a day in replay terms: about third place on a day like day 21, and a fifth of the leaders' pace. [Section 4](#4-would-the-edge-survive-us-joining)
5. **Nothing verified gets us to 100 thousand a day.** The open question that could change this is whether a player's own taking moves the bots' prices. The trade files cannot separate that from the takers having a signal we lack. Four official backtests on a fixed buying schedule showed that **a backtest cannot answer it either**: there the bots' prices are a fixed recording and our taking changed nothing. Only a live day can show it. [Section 6](#6-the-open-question-do-our-own-orders-move-the-bots-prices)
6. **CPU: half of flow v1's time goes to options and a third to futures.** Priority is decided tick by tick, so the useful target is not the day's average but a few microseconds on the ticks where we race for a bot quote. A two-speed design does that and also halves the average. In what we can measure, speed is worth single-digit thousands a day; it is a tie-break, not the gap. [Section 7](#7-cpu-time)

## Terms

- **Tick:** one step of the exchange's day (10,000 a day). Every algorithm sees the same book and answers once per tick; all orders are cancelled at the end of the tick.
- **Bot quotes:** the exchange's own market makers post two bids and two asks in every product each tick. The **spread** is the gap between their best bid and best ask; the **half-spread** is what one pays to trade at once.
- **Taking:** sending a buy priced at the bots' ask (or a sell at their bid) so it trades immediately. **Making** or **resting:** posting a price inside the spread and waiting for someone to trade against it.
- **Print:** one line of the public trade file. A print **at the bots' quotes** shows somebody took from a bot. A print **inside** the spread shows somebody took from a player's resting quote. The files carry no names.
- **Fair value:** our estimate of the exchange's hidden mark, the mean of the midpoints of the bots' two quote layers. **Marked 200 ticks later** means a trade's profit is measured against fair value 200 ticks after it happened.
- **Basket:** VEGGIE_BASKET, which tracks 2 CARROT + 3 POTATO + 1 BROCCOLI plus a slowly wandering **premium**.
- **Flow score:** flow v1's measure of one-way trading, the recent signed print volume divided by its own typical size (prints are seen one tick after they happen).
- **Bot days** are Round 3 days 22–36 (bots only). **Player days** are Round 1 days 1–3 and Round 2 days 19–21 (the counted days of earlier rounds, with other players' trades).

## 1. How the data was used

Marco's standing rule (December 6): the player days are a test and validation set. Nothing is fitted, tuned or thresholded on them.

**Protocol used here and proposed for everything after it**

| Step | Days | What is allowed |
|---|---|---|
| Fit and choose | bot days 22–29 | coefficients, thresholds, sizes |
| Stability check | bot days 30–36 | read the result, do not re-tune |
| Score | player days 1–3 and 19–21 | run each frozen idea once and log the number whatever it is |
| Clean test | Day 37 onward, live | write the prediction before the run |

Measuring what happened on the player days (who traded, at what prices, who gained) is description, not fitting, and is how sections 2 and 3 were produced. Days 1 and 19 were the two days read print by print.

**How contaminated the existing numbers are**

- **Flow v1's player-day replay (+36.8 thousand over six days, "inside only" fills) is in-sample.** Its quote distances (2.0 for crops, 4.5 for the basket), its one-way-flow guards (0.75 crops, 0.4 basket, 1.0 futures and options), its option size of 10 and the choice of the scaled flow measure were all made with the six player days in view. Only its two forecast coefficients were fitted on bot days 22–29. There is no player day left that flow v1 has not seen, so treat 36.8 thousand as an upper estimate.
- **The simple follower in section 4** was thought of after looking at all six days in aggregate. Its one threshold was picked as the best of five on Round 1, but the table for both rounds was printed together, so Round 2 is not a blind hold-out. Every one of the five thresholds was profitable on both rounds, which limits how much the pick can matter.
- **The fitted forecast in section 3** has no number taken from a player day. The decision to try order flow as an input was informed by them.
- **Prediction recorded before Day 37 runs** (Monday noon Eastern): flow v1 earns between −4 and +12 thousand, centred near +6 thousand, if the live day resembles the six replayed days.

## 2. Where the money went

![Bars for each of the six player days. Takers of the bots' basket quotes gained 14 to 128 thousand a day, takers of the bots' crop quotes gained 8 to 30 thousand on five days and lost 43 thousand on one, and the resting side of prints inside the spread lost 34 to 92 thousand on every day.](../../plots/player-day-winners/who-wins.png)

Every print in the four spot products was classed by where it traded and marked against fair value later. Profit below is the taker's, after the spread paid. [Table](results/money-flow-spot.csv) · [Script](scripts/money_flow.py)

| Who | Lots a day | Spread paid | Profit marked 200 ticks later | Profit marked at the close |
|---|---:|---:|---:|---:|
| Took the bots' **basket** quotes, player days | 8,472 | 49,930 | **+72,641** | **+67,551** |
| Took the bots' basket quotes, bot days 30–36 | 5,362 | 35,909 | −16,658 | −2,664 |
| Took the bots' BROCCOLI quotes, player days | 6,068 | 20,272 | +6,592 | +7,143 |
| Took the bots' CARROT quotes, player days | 8,944 | 20,944 | +1,107 | −9,087 |
| Took the bots' POTATO quotes, player days | 23,824 | 53,231 | +3,439 | +17,682 |
| All four products, bot days 30–36 | 24,900 | 89,900 | −49,800 | −23,300 |

By day, the basket takers gained 14, 77, 57, 47, 128 and 113 thousand (200 ticks later). Marked at the close they gained on five days of six (+7, −35, +99, +86, +134, +116 thousand).

**The resting side loses.** Players whose quotes inside the spread were hit lost 34, 90, 80, 53, 48 and 92 thousand a day, measured 200 ticks after each print. That is the seat flow v1 and all earlier entries occupy.

**Why the basket.** Crossing costs the half-spread and pays the move that follows. The basket's half-spread (6.0) is small next to how far it moves in 50 ticks (20.8): a ratio of 0.29, against 0.46–0.58 for the crops and 0.70–0.95 for options. Buying the same exposure through the crops costs 15.5. [Figure and table](../../plots/player-day-winners/README.md#3-which-product-is-cheapest-to-cross)

**How they take.** On player days a print at the bots' basket quote empties the whole displayed size (about 5.5 baskets) 88–93% of the time, against 42–46% on bot days, and more than the displayed size trades on 7–26% of those ticks. Part of that excess is priced beyond the bots' best price (5–11% of prints); the rest printed at the best price itself (2–13% of lots), so by Round 2 somebody else was also resting at the bots' price. It happens on 308 to 2,042 ticks a day, using 2–12% of all the size the bots displayed. [Table](results/take-size.csv) · [Script](scripts/take_size.py)

**Options (Round 2 only).** On day 19 the takers of players' option quotes gained about 126 thousand (200 ticks later; 107 thousand at the close). On days 20–21 that fell to 11 thousand and 1 thousand, while taking of the bots' option quotes rose from 11 to 40–45 thousand lots a day and gained 20 and 34 thousand at the close. So day 19's option profit came from players' stale option quotes, and most of it was gone a day later. On bot days option takers lose 55–100 thousand a day at the close. [Table](results/money-flow-options.csv)

**What this does not show.** The leaders (Susie and Attis, about 75 thousand a day each over the six counted days) are not named in the files. The takers' pool we can measure is about 84 thousand a day in spot plus the option figures above, so it accounts for much but not all of what the top two earned.

## 3. What tells the takers when to trade

Checked against the basket takers' direction on the two days read print by print:

| Candidate | Evidence | Verdict |
|---|---|---|
| Basket cheap or rich against its crops (premium) | Takers buy when the premium is low: correlation −0.67 (day 1), −0.31 (day 19). On bot days the premium (SD 10–12) does pull the basket back, slope −0.44 to −0.51 over 200 ticks, correlation −0.07. | Real but small: a premium-only taker earns 0–5 thousand a day on bot days and lost on day 19. |
| The bots' two quote layers disagreeing | Takers buy when the inner layer sits below the outer: correlation −0.43, −0.52. | Explains timing within the spread, not the profit. |
| Crops moving first | No lead or lag between basket and crops at any tick offset, bot or player days. | No. |
| Trend (price above its own moving average) | Predicts the next 200 ticks on bot days (correlation +0.15 to +0.20 for the basket) and not on player days (+0.01 to +0.05). | Competed away when players are present. |
| Weather and other observations | Tested earlier in [crop forecasts](../crop-forecasts/spot.md): below threshold. | No. |

**All of them together, fitted on bot days only.** [`book_signal.py`](scripts/book_signal.py) fits the basket's next 200-tick move on days 22–29, picks the taker's threshold there, and scores a 30-basket taker. [Table](results/book-signal.csv)

| Inputs | Days 22–29 (fit) | Days 30–36 (check) | Round 1 | Round 2 |
|---|---:|---:|---:|---:|
| Book only (premium, layers, trend, size imbalance) | +8,433 | +1,342 (2 of 7 days up) | +336 | +2,432 |
| Book plus order flow (basket and crop flow scores) | +9,829 | +5,205 (4 of 7) | **+13,419** (3 of 3) | **+9,634** (3 of 3) |

The book-only forecast's correlation with the next move falls from 0.21 (fit) to 0.11 and 0.04 on the player rounds. With flow it holds at 0.24 and 0.15. **The part that transfers to player days is other traders' flow, not anything in the book.** Either the takers hold a signal that is not in the book, or their own buying is what moves the price ([section 6](#6-the-open-question-do-our-own-orders-move-the-bots-prices)).

## 4. Would the edge survive us joining

![Left: on six player days a simulated follower holding 30 baskets earns 6 to 26 thousand a day, 21 to minus 1 thousand if it loses every race for the bots' quote, against flow v1's replay of minus 4 to plus 12 thousand. Right: on fifteen bot-only days the same rule averages plus 0.6 thousand.](../../plots/player-day-winners/follower-sim.png)

**The simulated follower.** Hold +30 baskets when the basket's flow score is at +2 or more, −30 at −2 or less, by taking the bots' best quote (never more than its displayed size). This is a research simulation against recorded quotes, not a trader. [Table](results/follower-sim.csv) · [Script](scripts/follower_sim.py)

| Variant | Round 1 | Round 2 | Bot days 22–29 | Bot days 30–36 |
|---|---:|---:|---:|---:|
| As described | +16,177 | +16,344 | +3,163 | −2,369 |
| Acting one tick later / three ticks later | +15,388 / +14,096 | +16,310 / +16,018 | | |
| Getting half / a quarter of the bots' size | +15,471 / +10,810 | +13,686 / +7,228 | | |
| Losing every same-tick race to the takers already in the file | +14,023 | +10,110 | | |
| Thresholds 1.0, 1.5, 2.5, 3.0 | +9,798 to +15,446 | +14,542 to +20,396 | | |
| Same rule in CARROT, POTATO, BROCCOLI | −1,936, +11,244, −4,680 | −1,138, −1,836, +1,541 | | |
| Reviewer's placebo: the score with its sign flipped | −47,399 | −61,312 | | |
| Reviewer's placebo: another day's score (30 pairings, none positive) | −21,144 | −18,870 | | |
| Reviewer: acting 5 ticks later / 20 ticks later | +12,545 / +4,052 | +14,161 / −1,302 | | |

The placebo with another day's score shows what a taker pays for trading on noise: about 20 thousand a day of spread on 3,150 lots. Before spread the true score earns +32 and +38 thousand a day against −1.7 and −0.5 for the wrong day's. The edge is gone within about 20 ticks, so a follower has to act within a few ticks of the flow. On Round 1, 22% of the follower's lots fill on a tick where the tape already shows somebody taking the same side; on Round 2, 51%.

For scale, flow v1's whole replay is +6.1 thousand a day, of which its basket quoting is +2.9 thousand. Replacing that leg with the follower adds roughly 9–13 thousand a day.

**Game theory.** Marco's question: if the leaders exploit this heavily, is there a strategy that beats theirs?

- **Who pays.** The bots' quotes, and the players resting inside the spread. Because the bots pay, players are not only taking from each other, so several takers can all profit and no counter-strategy has to exist.
- **Crowding so far.** Taking in the four spot products rose from 8 thousand lots on day 1 to 95 thousand on day 21, and the basket takers' profit rose with it, from 14 to 113 thousand. A fixed pie being shared would have shown the opposite.
- **Trading against them.** Selling to the takers and waiting for the price to return loses on all six days measured 200 ticks later. Held longer, the takers' basket gain is still there on average (60 thousand a day after 1,000 ticks, 68 thousand at the close) and on four of six days; on days 1 and 2 it had faded.
- **How the bots' size is shared.** The bots post fresh size every tick. The exchange's stated tie-break is CPU time used that tick, fastest first. Since a take usually empties the quote, a same-tick race is winner-takes-all; the "losing every race" row prices that at 2–6 thousand a day for the follower. Whether takers at a bot quote are really ordered by CPU has not been tested.
- **What is left:** be earlier (needs their signal), be faster on the same tick, or follow one tick behind.

## 5. Other edges, ranked

Sizes are per day. "Contested" says who else is after the same money.

| Rank | Edge | Why it exists, and who pays | Evidence | Size | Contested |
|---:|---|---|---|---|---|
| 1 | Take the basket in the direction of one-way flow | The bots' basket quotes lag moves that taking announces; the bots and resting players pay | Sections 3–4; fitted on bot days, positive on 6 of 6 player days | +10 to +16 thousand simulated | Yes, by the leaders; winner-takes-all per tick |
| 2 | Do not rest quotes into one-way flow | Resting players lose 34–92 thousand a day | Section 2; flow v1's guards already do part of this | Loss avoided, already mostly banked | No |
| 3 | Pushing prices with our own taking | Only if bots move their prices toward a taker | Untested; [section 6](#6-the-open-question-do-our-own-orders-move-the-bots-prices) | Unknown; the only candidate of the right size | Unknown |
| 4 | Lean option inventory toward the close mark | The mark's volatility sits above the market's when volatility rose over the last 1,000 ticks: correlation 0.57 over 78 series-days, stable in both halves | [`mark-vol-trend.csv`](results/mark-vol-trend.csv) | +3 to +8 thousand before trading costs (estimate) | Probably not |
| 5 | Basket premium tilt | The premium reverts slowly | Section 3 | 0 to +5 thousand on bot days | Leaders already trade it |
| 6 | Expiring future converges to spot | The expiring future is marked at spot | [Futures curve](../derivatives/futures-curve/README.md) | About 1 thousand per crop on its expiry day | Unknown |
| 7 | Trend following in spot | Bot-day prices trend | Section 3 | Zero on player days | Competed away |

Retired by this study: reading the basket from the crops tick by tick (no lead or lag), near futures as a spot predictor, holding options through the day for a volatility drift (the sum of 50 lots times each option's open-to-close change was only 43–60 thousand across all 42 options, below Susie's day-19 gain alone), and the same follower rule in the crops.

## 6. The open question: do our own orders move the bots' prices

The exchange says its bots react to who is trading. If a run of buying makes the bots raise their quotes, a taker's own orders create part of the move it profits from, and the size of the opportunity changes. The trade files cannot settle this: the move after a print is about the same for small and large prints.

**Probe** ([`impact.py`](scripts/probes/impact.py)): stay flat for 1,000 ticks, then swing one product between its long and short limit every 1,000 ticks, taking only the bots' best quote, and record the fair value seen. Four official backtests on day 36, one per spot product, spaced out.

**Readings, written before the run.** (1) The fair value our probe saw against the same ticks in the day's published file. With no impact they are identical. (2) Official P&L against the local replay of the same schedule, which assumes no impact (basket: −6,742). **Expectation:** little or no impact, because per-lot flow strength in the basket was the same on bot and player days. A shift of 3 or more in the basket in the direction of our trades (half its half-spread) would make impact a first-order effect and move rank 3 to the top.

**Result (December 6, 9:45–9:55 PM Eastern): the official backtest replays a fixed recording, so it cannot show impact.** In all four runs every one of the 1,000 fair values the probe recorded, for all four spot products, equals the day's published price file, and the cash paid and received equals the local replay to the unit. [Table](results/impact-probe.csv) · [Local reference](scripts/probes/impact_local.py)

| Product swung | Lots | Cash, official | Cash, local replay | Recorded prices against the file |
|---|---:|---:|---:|---|
| VEGGIE_BASKET | 510 | −202,012 | −202,012 | identical |
| POTATO | 1,700 | −69,475 | −69,475 | identical |
| CARROT | 1,360 | −95,322 | −95,322 | identical |
| BROCCOLI | 680 | −97,024 | −97,024 | identical |

Official P&L differs from the local figure only through the close mark (the hidden mark against our book estimate, 0.1 to 1.8 a lot), storage and interest.

**What this settles.** Bot-only backtests of any taker are exact about fills at the bots' quotes and silent about price impact. The sentence on the site about bots reacting to who trades can only matter on a live day, where the simulation runs fresh with every player in it.

**What it leaves open.** Whether live-day prices respond to taking. Two pieces of indirect evidence point different ways. On bot days the takers of the basket, who are bots trading at random, end the day about level (−2.7 thousand a day at the close on 5,362 lots), which means the price ends up moving by about the spread they paid: the recorded prices already contain a response to taking. And each lot of basket flow is followed by the same size of move on bot and player days ([order-flow study](../order-flow/README.md)). Against that, a single taker's round trip in such a market loses the spread, so impact alone cannot produce the 68 thousand a day the basket takers keep at the close; that needs timing. Day 37's live fills are the first direct look.

## 7. CPU time

![One stacked bar of flow v1's local CPU per call: 16 microseconds for the four spot products, 32 for fifteen futures, 48 for forty-six options.](../../plots/player-day-winners/cpu-by-family.png)

**Where it goes** (flow v1 on day 36, local Python; the exchange measured about 100 µs for the same code). [Table](results/cpu-by-family.csv) · [Script](scripts/cpu_by_family.py)

| Products handled | Local CPU per call | Bot-day replay P&L, day 36 |
|---|---:|---:|
| All 65 | 94.6 µs | 104,908 |
| Without options (19) | 47.0 µs | 65,335 |
| Without futures (50) | 75.1 µs | 60,463 |
| Spot only (4) | 15.5 µs | 20,890 |

Known floors from earlier probes: an empty trader costs 2.1 µs, returning orders is not timed, and reading the best prices of all 65 books costs 18.4 µs. The impact probe, which reads one book and sends one order on most ticks, measured 5.0–5.3 µs on the exchange; that is what a race tick can cost.

**Position limits and remembered orders.** [`limit.py`](scripts/probes/limit.py), one official backtest: if the position plus all buy orders in a product could pass the limit, the exchange rejects every order in that product for the tick, the sells as well ([result](results/limit-probe.txt)). Orders re-sent from memory must therefore be re-sized against the current position, which is a cheap lookup.

**First principles.**

1. Only our own `run` is timed, and priority is decided **per tick**. What matters is our time on the ticks where we compete for something, not the day's average.
2. Returning orders is free. Orders worked out on an earlier tick can be sent again at no cost.
3. The cost is in reading books and computing, and it scales with the number of products touched: about 1.3 µs per derivative per tick.

**Two-speed design (proposal, not built).**

- **Race ticks.** Decide at the end of one tick whether the next is a tick where we take the basket. On such a tick read only the basket's best quote, send the take, re-send every other order from memory. Target: a few microseconds.
- **Ordinary ticks.** Spot is recomputed every tick (15.5 µs). Futures and options are refreshed in rotation and re-sent from memory in between.

| Schedule | Local CPU per call (arithmetic from the table) | Change |
|---|---:|---:|
| Today: everything every tick | 94.6 µs | |
| Spot and futures every tick, options every 4th tick | about 59 µs | −38% |
| Spot every tick, futures every 2nd, options every 4th | about 43 µs | **−54%** |
| Spot every tick, no options | 47.0 µs | −50% |

**What staleness costs.** [`quote-staleness.csv`](results/quote-staleness.csv) (bot days 34–36): the bots' option quotes are unchanged one tick later 67–78% of the time and four ticks later 46–57%; futures and spot quotes change almost every tick (unchanged 9–16%). An order priced one tick inside the bots and re-sent two ticks later would cross the bots' other side, an unintended trade at a bad price, on 0.2–0.5% of ticks in options and 1.4–2.5% in futures; at four ticks, 0.4–1.1% and 4–7%. Summed over 46 options that is hundreds of bad fills a day, so the options schedule needs a cheap guard (re-send only while the crop's spot price has barely moved; this cuts the crossings by up to half in BROCCOLI and little in CARROT and POTATO) and its P&L cost must be measured in official backtests before adoption. Futures should stay close to every tick.

**Does CPU rank matter?** In what we can measure, by single-digit thousands a day. For the follower, winning against losing every race is worth 2 thousand a day on Round 1 and 6 thousand on Round 2. For resting quotes, speed only orders us against players at the same price, and that seat loses money anyway. Halving the average does not by itself win races: a rival running a basket-only taker can answer in under 10 µs. The race-tick path is what would.

**Dropping options** halves CPU at once. On bot day 36 options are about 40 thousand of the replay P&L; on Round 2 player days flow v1's options earned about 4 thousand a day in replay. Which of those the live days resemble is what Day 37's fills will show.

## 8. Recommended build plan

Nothing here is built. Order of work once Marco agrees:

1. ~~Run the impact probe.~~ Done: backtests replay fixed prices, so the follower below is the line to build and price impact stays a live-day question.
2. **Read Day 37's live fills** after Monday noon Eastern, split by whether a bot or a player was on the other side, against the prediction in section 1.
3. **Basket taker in place of flow v1's basket quoting**, frozen from bot-day fits only (the book-plus-flow forecast, or the simple flow-score rule with its threshold chosen on days 22–29), scored once on the six player days through the replay engine with "inside only" fills, then official bot-only backtests. Expected: +9 to +13 thousand a day over flow v1 if the simulation holds.
4. **Two-speed CPU design** with the race-tick path, verified to send identical orders on ordinary ticks, then the rotation schedule with its P&L cost measured.
5. **Small items**, each as a separate frozen test: option close-mark lean, expiry-day futures, basket premium tilt.

A new entry would be submitted only on Marco's request.

## 9. Flow v2: the basket taker, built and scored

Marco chose "probe first, then build" on December 6 at 9:35 PM Eastern. [`harvest_flow_v2.py`](../../../strategies/forward-test/harvest_flow_v2.py) (SHA-256 `e22af188…b1b5`) is flow v1 with one change: the basket is no longer quoted. Instead the trader holds +30 baskets when the basket's flow score is at 1.5 or more and −30 at −1.5 or less, taking the bots' best quote up to its displayed size. Its own fills do not feed the score. On a tick where it takes, it sends only that order, unless the previous such take left the position unchanged. **Submitted as the Day 37 entry on December 6 at 10:16 PM Eastern at Marco's request** ([ledger](../../../submissions/README.md)).

**What was fixed where.** The threshold 1.5 is the best of five on bot days 22–29 in [`follower-sim.csv`](results/follower-sim.csv) (+4,158 a day; 2.0 gave +3,163). No number comes from a player day. The idea of following flow did come from studying them (section 1).

**Player days, local replay, "inside only" fills.** [Table](results/flow-v2-replays.csv)

| Day | 1 | 2 | 3 | 19 | 20 | 21 | Mean |
|---|---:|---:|---:|---:|---:|---:|---:|
| Flow v1 | 8,401 | 11,679 | 3,018 | −3,852 | 11,972 | 5,618 | 6,139 |
| Flow v2 | 2,394 | 20,002 | 18,149 | 10,549 | 19,871 | 37,494 | **18,076** |
| of which basket, v1 | 1,898 | 9,342 | 2,180 | −78 | 5,430 | −1,619 | 2,859 |
| of which basket, v2 | −4,139 | 18,564 | 18,107 | 14,660 | 14,770 | 28,564 | 15,088 |

Flow v2 is positive on all six days and ahead of flow v1 on five. Under the other two fill assumptions the six-day totals are 180,511 against 107,862 and 122,487 against 35,786. The replay gives the taker the bots' whole displayed size; the "losing every race" simulation in section 4 suggests a third to two thirds less on Round 2 if faster takers are always ahead. Our own effect on prices is not modelled.

**Bot days.** Flow v2 earns less when no players are present, because it gives up the basket's quoting income there. All 15 official bot-only backtests (days 22, 29 and 36 before the submission, the other 12 on December 6 from 10:44 PM Eastern, after it):

| Official backtest, day | Flow v1 | Flow v2 | Flow v2 minus flow v1 | Basket leg v1 → v2 | Exchange CPU v1 → v2 |
|---|---:|---:|---:|---:|---:|
| 22 | 93,142 | 91,125 | −2,017 | 7,524 → 11,336 | 145 → 135 µs |
| 23 | 162,221 | 156,615 | −5,606 | 14,906 → 15,567 | 147 → 143 µs |
| 24 | 98,550 | 91,383 | −7,167 | 8,289 → 3,953 | 140 → 136 µs |
| 25 | 108,405 | 88,230 | −20,175 | 13,122 → −5,405 | 145 → 136 µs |
| 26 | 112,242 | 100,492 | −11,750 | 7,314 → −1,963 | 138 → 132 µs |
| 27 | 112,152 | 95,443 | −16,709 | 11,095 → −1,066 | 153 → 138 µs |
| 28 | 119,214 | 102,276 | −16,938 | 9,098 → −3,908 | 159 → 146 µs |
| 29 | 101,942 | 94,339 | −7,603 | 5,922 → 3,138 | 153 → 147 µs |
| 30 | 111,455 | 102,406 | −9,049 | 14,760 → 6,366 | 152 → 142 µs |
| 31 | 81,373 | 63,077 | −18,296 | 14,613 → −1,185 | 150 → 141 µs |
| 32 | 94,732 | 85,558 | −9,175 | 4,909 → −2,433 | 151 → 142 µs |
| 33 | 71,738 | 65,453 | −6,285 | 11,510 → 5,482 | 111 → 100 µs |
| 34 | 95,932 | 75,788 | −20,144 | 10,892 → −8,109 | 100 → 96 µs |
| 35 | 104,651 | 85,299 | −19,351 | 12,038 → −8,261 | 98 → 95 µs |
| 36 | 104,225 | 91,124 | −13,101 | 11,501 → −808 | 101 → 92 µs |
| **All 15** | **1,571,975** | **1,388,610** | **−183,365** | 157,493 → 12,704 | 136 → 128 µs |

No errors and no rejected orders on any day. Flow v2 is behind flow v1 on all 15 days, by 12,224 a day on average. The basket leg accounts for 9,653 of that (847 a day against 10,500) and the other three legs for 2,568, from the ticks on which only the take is sent. [Official](results/flow-v2-official.csv) · [chart with every model](../../plots/order-flow/README.md#5-how-do-flow-v1-and-flow-v2-compare-with-every-earlier-model-day-by-day)

**Correction to the figure given when flow v2 was submitted.** At that point only days 22, 29 and 36 had been run officially (276,588 against 299,309, a gap of 7,574 a day), and the local replay of all 15 bot days gave nearly the same gap (103,716 a day against 111,325, −7,609). The full official set puts the bot-day cost at **12,224 a day**, about 4,600 more. Two reasons: the local replay credits a resting basket quote with less of the bots' taking than the exchange does (flow v1's basket leg is 7,301 a day in the replay and 10,500 officially), so it understated what flow v2 gives up; and the three days run first averaged a smaller gap than the other twelve (13,387). The player-day replay figures above do not change. Whether the same replay bias also affects them cannot be checked, because no official backtest exists for a player day.

**CPU.** On ticks where it takes the basket the trader runs in 4–6 µs locally against 78 µs on other ticks of a 65-product day ([table](results/flow-v2-cpu.csv)); those are 3% of ticks on a bot day and 8% on a player day. Sending only the take on those ticks costs about 300 a day on player days and 2,200 on bot days in replay. The day's average barely moves (92 against 101 µs on day 36). Halving the average still needs one of the options schedules in section 7, each of which gives up bot-day option income; that choice is open.

**Code review (second Claude agent, same model, commit `4cb6508`).** No exception, no limit breach and no wrong order on recorded days or on synthetic edge cases; the score matches the simulation's after the first 2,000 ticks. One finding changed the code: the lone-order path depended on sending a take, not on it filling, so on a day where faster takers always won, the trader would have skipped all its other quotes on thousands of ticks (5,114 on day 21). Since revision `e89d269` a take is sent alone only if the last take sent alone changed the position, and a zero-size order is never sent. The replay on all 21 days and the official day-36 backtest (91,123.81) are identical before and after the fix. Not fixed: on a tick where the take is sent alone, the other products' prints are not counted and their quotes pause for that tick.

**The risk in plain terms.** The taker pays about 6 a lot in spread on 3,300–4,300 lots a day when players are present. If the flow score carries no information on a live day, that is a loss of about 20 thousand (the reviewer's wrong-day placebo). On the six player days it carried enough to earn 15 thousand a day after that cost.

## 10. Switching: quote the basket while flow is quiet, take when it turns one way

Marco asked for this test on December 6 at 11:10 PM Eastern, on the basket first. This part was written before any switching run.

**Why it might work.** A resting basket quote earns the bots' spread when the takers are uninformed (10,500 a day for flow v1 on official bot days) and is run over when flow is one way. A take pays the spread and earns only when flow carries information (847 a day on bot days, 15,088 in the player-day replay). The flow score separates the two states on the fly, so one trader could quote in the first state and take in the second.

**The rule, with no new number.** The score is flow v2's: the slow average of other traders' signed basket prints divided by its own running size. At 1.5 or more the trader takes toward +30, at −1.5 or less toward −30, exactly as flow v2, and rests nothing. Between the two it quotes the basket exactly as flow v1 does (same centre, distance 4.5, size 4, inventory lean, and flow v1's short-term guard). Fills on our resting quotes count as flow, as in flow v1; fills from our own takes do not, as in flow v2. Everything outside the basket is flow v2 unchanged.

**One design choice, two arms.** After a take the trader holds up to 30 baskets. Arm **release** lets the quotes work that position off as soon as the score drops under 1.5. Arm **hold** withholds the quote that would reduce a taken position until the score changes sign, which is closer to flow v2's "keep it until the flow turns". The arm is chosen on bot days 22–29 by total local-replay P&L. Days 30–36 check it. The player days are then scored once for the chosen arm; the other arm's player-day result is reported but cannot change the choice.

**Comparators.** Flow v1 (always quotes) and flow v2 (only takes), same replay harness, same days. On player days the fill assumption to plan on is "inside only".

**What counts as success.** (a) On bot days 30–36 the chosen arm beats flow v2 by at least half of flow v1's lead over flow v2. (b) On the six player days its mean is at least flow v2's and it is positive on five or more. Passing (a) alone makes it a bot-day improvement, not a candidate for the live entry. Then official bot-only backtests of the chosen arm, because the local replay under-credits a resting basket quote (section 9).

**Known weak points before starting.** Bot days reward quoting by construction, so they can choose between the arms but cannot show that switching beats always taking against players. Flow v1's quote distance and guard were chosen with the player days visible. The replay models neither races nor our effect on prices.

**Result: not a candidate.** Both arms, all 21 days, local replay ([table](results/flow-v3-replays.csv); trader [`harvest_flow_v3.py`](../../../strategies/mixed/harvest_flow_v3.py), arm **hold** is the same file with `HOLD = True`). Per day:

| Local replay, per day | Flow v1 (quotes) | Flow v2 (takes) | Switch, hold | Switch, release |
|---|---:|---:|---:|---:|
| Bot days 22–29, total | 120,507 | 113,077 | 114,829 | 114,517 |
| Bot days 22–29, basket leg | 8,414 | 4,051 | 5,604 | 6,144 |
| Bot days 30–36, total | 100,830 | 93,017 | 94,054 | 93,998 |
| Bot days 30–36, basket leg | 6,028 | −649 | 1,174 | 1,568 |
| Player days, "inside only", total | 6,139 | 18,076 | 18,148 | 18,195 |
| Player days, days positive | 5 of 6 | 6 of 6 | 6 of 6 | 6 of 6 |

- **Arm chosen on days 22–29:** hold, by 312 a day, which is within noise.
- **Test (a) fails.** On days 30–36 the chosen arm recovers 1,037 of flow v1's 7,813 lead over flow v2, or 13% (24% on days 22–29). Half was required.
- **Test (b) passes by a hair.** On the player days it makes 18,148 a day against 18,076 for flow v2, by day 3,668; 16,632; 17,945; 11,338; 21,703; 37,606. The 72 a day difference is noise. Under the other two fill assumptions it is 200 to 500 a day behind flow v2.

**Why switching recovers so little.** The guess behind the test was that flow v2 loses on bot days because its quotes are missing. The replay says the loss is the takes themselves. On bot day 25 the release arm got 1,792 lots through its resting quotes and still took 2,352 lots at the bots' quote; the basket leg ended at −1,295. A take costs about 6 a lot, and on a bot day the score it follows carries too little information to earn that back. The same score fires about as often on a bot day as on a player day, because it is scaled by its own running size, so the switch cannot tell the two kinds of day apart. With players present the quotes add almost nothing either: on player day 20 the release arm was at its position limit on 73% of ticks and got 331 lots through quotes against 4,215 taken.

**What this means for the live entry.** Nothing changes. The 12 thousand a day that flow v2 gives up in bot-only backtests is the price of not quoting the basket in an empty room, and a live day is not an empty room. The useful question is a different one: how to tell an informed trade from an uninformed one before following it. The [mechanism study](../mechanism-anomalies/README.md) found that the exchange names the counterparty on every fill, and that a few named bots are the informed ones. No official backtest of the switcher was run, since the local result was decisive and each run loads the exchange.

## Limits

- The files have no names. "Takers" and "leaders" are matched by inference from sizes, days and the leaderboard.
- Fair value is our estimate from the book. Its noise can flatter inside prints, which is why the main claims rest on prints at the bots' quotes.
- Profit marked 200 ticks later double-counts when positions flip quickly; profit marked at the close is noisy because it rides the day's drift. Both are shown.
- The follower simulation ignores our effect on prices and other players' reaction to us, and has no model of the bots' reaction.
- In `book_signal.py` the threshold picked on days 22–29 (12) is the top of its grid, so a higher one might have been chosen.
- `money_flow.py` counts the distance from fair value as a cost even on the 5 basket prints (22 lots) where the bots' quote sat beyond fair value; takers' profit is understated by at most 15 a day.
- CPU was timed on local Python 3.13; ratios carry over, absolute values run about 1.7 times higher on the exchange for the same interpreter version.
- Six player days from two earlier rounds, with different products from Round 3 (no futures in either, no options in Round 1).

## Reproduce and review

Data: bot days from the private release, player days from the exchange's earlier-rounds archive ([how they were fetched](../../execution/player-days/README.md)); set `HARVEST_DATA` to their root. From `research/hypotheses/player-day-winners/scripts/`:

```
python3 money_flow.py          # results/money-flow-spot.csv, money-flow-options.csv
python3 book_signal.py         # results/book-signal.csv
python3 follower_sim.py        # results/follower-sim.csv
python3 structure.py           # results/basket-premium.csv, spread-to-move.csv, trend-signal.csv
python3 mark_vol_trend.py DIR  # results/mark-vol-trend.csv (DIR = Round 3 raw folder)
python3 staleness.py           # results/quote-staleness.csv
python3 cpu_by_family.py       # results/cpu-by-family.csv
python3 figures.py             # research/plots/player-day-winners/*.png
python3 ../../order-flow/scripts/run_replays.py OUT.csv flow_v2=../../../../strategies/forward-test/harvest_flow_v2.py   # results/flow-v2-replays.csv
```

**Review (second Claude agent, December 6, commit `38dc2e5`; a second agent of the same model, not another model).**

- *Independent calculation* from the raw files of the basket takers' lots, spread paid and profit on the six player days: lots and spread match exactly; profit matches within 15 a day (0.03%), the cause being the `money_flow.py` convention listed under Limits.
- *Independent calculation* of the share of takes that empty the displayed size: 87.8–93.2% on player days, 42.0–45.5% on days 34–36. The reviewer found the sentence about the bots' second price imprecise; it is corrected in section 2 and now has a script.
- *Look-ahead audit and rerun of the same code:* the flow score at tick *t* uses prints from ticks before *t* only (rebuilt tick by tick, equal to 9e-16); fills use tick-*t* quotes and sizes; the fit and the threshold in `book_signal.py` use days 22–29 only; both result files reproduce byte for byte.
- *Placebos:* in the section 4 table.
- **Reviewer's proposed test:** run `follower_sim.py` frozen at `38dc2e5` (score 2.0, losing every race) once on Day 37's public files. The claim fails if its P&L is zero or less.

The one-tick delay before a print becomes visible is the replay engine's convention; the files cannot confirm it.
