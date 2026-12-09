# Fair value from first principles, and a compact way to trade it

**Status: research, and since the evening of December 7 a built and tested trader ([section 18](#18-the-build-harvest_listen_v1py)), submitted as the Day 38 entry at 8:12 PM Eastern at Marco's request.** It replaced flow v5. A jump rule for BROCCOLI added later that evening passed its test on bot days ([section 20](#20-a-jump-rule-for-b33-the-test-written-before-the-rule-exists)), and at Marco's request listen v1 with that rule replaced listen v1 as the Day 38 entry at 10:59 PM Eastern. **Day 39 ran on December 9 with the same file: +17,026, fifth of eight ([section 29](#29-day-39-the-second-live-day-of-listen-v1-with-the-jump-rule-17026-fifth-of-eight)).** **Day 38 ran on December 8: +45,324, fifth of eight entrants ([section 21](#21-day-38-the-first-live-day-of-listen-v1-with-the-jump-rule-45324-fifth-of-eight)).** An exit study Marco asked for after that day found no exit that beats holding until the signal turns on bot days, and on Day 38's replay the best one adds about 7 thousand; none passed its test ([section 22](#22-exits-how-long-to-hold-after-a-signal-the-test-written-before-any-variant-is-run)). Written by Claude (Fable 5.2) on December 7, 2026, at Marco's request to stop adding layers, work out what fair value really is in this market, and design a simple strategy from what the research folder already knows. [Figures](../../plots/fair-value/README.md)

**In one paragraph.** The price the exchange pays us at is, to within a couple of points, the bots' own midpoint, so a cleverer estimate of fair value *now* is worth almost nothing. The money is in where the midpoint will be a few hundred ticks *later*. No price, weather or order-book series we tested forecasts that. The exchange gives it away another way: five named bots trade on the price a fixed number of ticks ahead (20, 50, 100, 200 and about 1,000), every fill we receive names the bot, and one such fill predicts the whole crop (spot, all five futures and the basket). A rule fixed before it was run, "go to the limit across the crop in the direction B45 and B47 last traded, by taking the bots' quotes", made **+81.8 thousand a day on days 22–29 and +61.2 thousand on days 30–36 on paper, positive on 15 of 15 days**, and loses 117–134 thousand a day when its direction is flipped. On Day 37, with the 41 such fills we really heard, the same rule made +12.3 thousand on paper. The proposal is a trader of about 100 lines that listens with one-lot quotes and follows, with no option quotes and no resting size. It was built that evening as `harvest_listen_v1.py` (259 lines of code): 88 thousand a day in official backtests of days 30–36 and 106 thousand on days 22–29, about 96% of flow v5's bot-day profit with no options and a third of the CPU, and about +6 thousand in a local replay of Day 37. It has not run live.

Terms: a *tick* is one exchange step (10,000 a day). A *fill* is one trade of ours. A *taker* trades against a quote that is already resting; a *maker* is the one resting. *Spread* is the gap between the best buy and sell quotes, and crossing it is the cost of taking. A *close mark* is the hidden price the exchange values our end-of-day position at. *Far futures* are a crop's futures with seven or more days to expiry.

## 1. What was asked, and what was written down before measuring

Three questions, in this order: what does the exchange itself treat as each product's value; how can a trader observe it, and where does our estimate fall short; and what is the simplest strategy that follows from the answers.

Bot-only days 22–36 were used to look. The names and look-ahead lengths in section 3 were read from all 15 of those days and are the same in both halves (days 22–29 and 30–36), which is the only out-of-sample check available for them. The follow rule in section 5 was written before its first run and nothing in it was tuned afterwards; its variants are reported as sensitivity, not as choices. Days with real players (1–3, 19–21 and Day 37) were used as tests only.

## 2. Fair value now: the bots' midpoint is already it

| Product | What the exchange marks it to | How far the bots' midpoint is from that | Evidence |
|---|---|---|---|
| CARROT, POTATO, BROCCOLI (spot) | The crop's own closing level. The future that expires today settles there. | **0.7** (standard deviation), 1.8 at most, 15 expiring contracts | `results/fair-now.csv`, `spot_settle` |
| Basket | 2 CARROT + 3 POTATO + 1 BROCCOLI plus a slow premium of 0 to 35 that carries over the night | Nothing to add: the gap to the components was tested and [retired](../basket-relative-value/README.md) | [Basket gap](../basket-relative-value/README.md) |
| Far futures | One hidden level per crop and day, shared by every far contract | **27** shared by the crop's far contracts (the mark is 8 below the midpoint on average), plus **7** per contract | `results/fair-now.csv`; [futures curve](../derivatives/futures-curve/README.md) |
| Near futures | Between spot and the far level | Not separately marked in our data | [Futures curve](../derivatives/futures-curve/README.md) |
| Options | Black-76 on the options' own forward with a hidden volatility | Forward within 2; volatility 4.5–14 points off, no lasting bias | [Options study](../derivatives/options-mm/README.md) |

Two consequences. First, for spot and the basket there is nothing to estimate: the midpoint is the mark, and every "better centre" we built (averages, two-level midpoints, flow shifts) was arguing over one or two points while the price moves hundreds in a day. Second, the one large gap, 27 points on far futures at the close, is not predicted by anything we have: not the day's move, weather, makers' inventory (`oi_` columns), the ratio between CARROT and POTATO far levels (it moves by 9 basis points, standard deviation), or the net direction of B47's trading that day (correlation +0.26 on 45 crop-days). It disappears overnight, since the next open equals the mark.

Across products there is one common driver. CARROT's and POTATO's far levels move together (correlation 0.997 over 100 ticks), CARROT spot follows that driver and POTATO spot follows CARROT with a delay: CARROT's last 100–200 ticks correlate **+0.13 to +0.18** with POTATO's next 100–200 on both halves of the bot days and on both earlier player rounds, but only +0.02 on Day 37 (`results/lead-lag.csv`). It is too small to pay the spread by itself and it did not show on the one live day, so it is recorded and not used.

## 3. Fair value ahead: five bots trade on the future price

![After-trade price paths of five bots on days 22-29 and 30-36. Each rises steadily and then goes flat: B29 at 20 ticks, B04 at 50, B16 at 100, B45 at 200; B47 in futures keeps rising past 1,000. A big taker, B07, stays at zero.](../../plots/fair-value/look-ahead.png)

Every fill names the bot on the other side ([how this was found](../mechanism-anomalies/README.md)). Taking all fills a quoting trader received in saved official backtests, the price after each bot's trade was followed tick by tick, in the bot's direction, starting from the midpoint at the fill.

| Bot | Trades | Price moves its way until | Move by then, days 22–29 / 30–36 | Days positive |
|---|---|---|---|---|
| B29 | crops | 20 ticks | +1.9 / +1.7 | 15 of 15 |
| B04 | crops | 50 ticks | +2.3 / +2.2 | 15 of 15 |
| B16 | crops | 100 ticks | +3.3 / +3.8 | 15 of 15 |
| B45 | crops | 200 ticks | +6.1 / +6.2 | 15 of 15 |
| B45 | basket | 200 ticks | +33.0 / +27.5 | 15 of 15 |
| B47 | futures | no sharp stop: still rising at 1,000, flat somewhere between 1,000 and 3,000 | +12.5 / +10.6 at 1,000; +14.8 / +13.9 at 2,000; +18.9 / +11.8 at 3,000 | 15 of 15 at 1,000; 14 of 15 at 2,000 |
| B07, B13, B21, B38 (85% of spot lots) | crops | never | −0.1 to +0.2 at 200 ticks | 6–11 of 15 |
| B66, B67 (bulk of futures lots) | futures | never | −0.2 to 0.0 at 200 ticks | 3–8 of 15 |

For the four spot bots the path is a straight rise that stops at a fixed tick, the same in both halves. That is what a bot that is shown the price a fixed number of ticks ahead and trades towards it would leave behind; a bot reacting to something public would leave a curve that fades. B47's path has no such corner, so its look-ahead is only known to be long (1,000 ticks or more) and the 1,000-tick half-life used below is a judgement, not a measurement. The paths are noisy one fill at a time (B45's crop fills end ahead of their own fill price 64% of the time), so the information is in the count of fills, not in any single one. Two more roles: B71 only ever sells futures and the price drifts up after it (a hedger, −17.6 after 4,000 ticks), and B33 trades only at BROCCOLI jump ticks, too fast to follow. Full roster: `results/roster.csv`; paths: `results/horizons.csv`.

**These bots cannot be picked out of the public tape.** The tape is anonymous, and print size does not separate them: prints of every size from 1 to 12 lots lead the price by the same 0.7–1.8 in crops after 200 ticks and by −0.1 to +0.7 in futures (`results/tape-size.csv`). The names on our own fills are the only channel, so to hear a bot it has to trade with us.

## 4. One fill speaks for the whole crop

| A fill by | says this about, after | same crop, spot | same crop, near futures | same crop, far futures | basket |
|---|---|---|---|---|---|
| B45 in a crop | 200 ticks | +6.2 | +4.4 | +4.1 | +15.2 |
| B16 in a crop | 100 ticks | +3.6 | +2.5 | +2.1 | +8.1 |
| B47 in a future | 1,000 ticks | +3.6 | +8.9 | +11.1 | +14.9 |

Days 22–36; by block and by crop in `results/reach.csv`. A B47 fill in a CARROT future is worth +16.1 on CARROT's far futures after 1,000 ticks, in BROCCOLI +10.2, in POTATO +7.5. A B45 fill in POTATO says little about POTATO futures (+1.3), which fits section 2: POTATO spot is the one series that does not follow the common driver.

This is what the earlier work missed. [Flow v4 and flow v5](../mechanism-anomalies/README.md) used the names to lean 30 baskets. The same fill is information about the crop's whole capacity at once: 40 to 100 lots of spot, 75 to 200 lots across its five futures, and the basket.

## 5. A fixed rule that follows them: 61–82 thousand a day on paper

![Left: paper profit per bot-only day by leg, positive on all 15 days, from 9 to 239 thousand. Right: mean profit falls from 82 and 61 thousand a day when every fill is heard to 35 and 18 thousand when one in five is heard.](../../plots/fair-value/follow.png)

**Rule v0**, written before the first run (the full text is the docstring of `scripts/follow.py`). *Ears*: the fills a quoting trader really received in one saved official backtest of that day. *Scores*: for each crop, add +1 when B45 buys that crop's spot from us and −1 when it sells, and let the sum fade with a half-life of 200 ticks; do the same for B47 in the crop's futures with a half-life of 1,000 ticks. The half-lives are the two bots' own look-ahead lengths. The basket score is B45's basket fills plus half the three crop scores. *Position*: when a score is beyond ±0.5, hold the full limit that way; in between, keep what we have. The spot score steers the crop's spot, the futures score every future of the crop except the one expiring today, the basket score the basket. *Orders*: take the bots' best quote, up to the size shown, starting the tick after the fill. Futures left at the close are valued at the exchange's own close marks.

| Variant | Days 22–29, per day | Days 30–36, per day | Days positive |
|---|---|---|---|
| **Rule v0** | **+81,843** | **+61,231** | **15 of 15** |
| of which futures / crops / basket | 46,844 / 14,908 / 20,092 | 36,231 / 12,409 / 12,590 | |
| Direction flipped | −133,815 | −117,312 | 0 of 15 |
| Placebo names (B07, B13 in spot; B66, B67 in futures; 6,944 fills a day against 220, so not matched in count) | −119,480 | −91,141 | 2 of 15 |
| 3 ticks late | +81,495 | +60,602 | 15 of 15 |
| 10 ticks late | +79,514 | +59,435 | 15 of 15 |
| 50 ticks late | +65,710 | +50,959 | 15 of 15 |
| Half-lives halved / doubled | +80,674 / +66,769 | +69,498 / +55,520 | 14 of 15 each |
| Threshold 1.0 | +67,588 | +49,550 | 14 of 15 |
| Flat when quiet, not hold | +63,285 | +40,794 | 12 of 15 |
| B16 added to the spot names | +84,383 | +69,892 | 15 of 15 |
| Hear 1 fill in 2 / 4 / 5 / 10 | +58,280 / +39,133 / +34,826 / +24,708 | +37,233 / +21,561 / +18,165 / +12,384 | 13–14 of 15 |

The rule trades about 8,900 lots a day and pays about 27 thousand a day in spread, against about 99 thousand a day earned by its positions before that cost. It is not a speed trade: acting 10 ticks late costs 3%, because the information lasts 200 to 1,000 ticks. The day-to-day spread is wide: the median day is +65 thousand, the worst +9 thousand and the best +239 thousand (day 23, a trending day when the futures leg held one direction). Per day: `results/follow-per-day.csv`; variants: `results/follow-controls.csv`.

**What this is and is not.** It is an offline estimate on recorded prices, which is also what the official backtest replays (prices there do not react to us). The ears are real official-backtest fills. It is not an official backtest: fills are assumed at the bots' displayed size, and the ears came from a trader that quoted five to thirty lots, not one. The names and the two half-lives were read from the same 15 days, and B45 and B47 also rank top on days 22–29 alone, so the days 30–36 figure, 61 thousand, is the cleaner one. The mean leans on two trending days: days 23 and 33 are 38% of the 15-day total, and without each block's best day the rule makes 59 and 42 thousand a day. The futures leg is 58% of the total. "Written before the first run" describes this session's order of work; the rule and its results arrive in one commit, and an [earlier basket-only rule](../mechanism-anomalies/README.md) on the same names had already been run on these days, so the claim cannot be checked from the history.

**Second-agent review (same model, separate agent, on commit 32f4096).** The reviewer wrote its own implementation from the rule's text and the raw files and matched all 15 daily totals and lot counts to rounding, found no look-ahead (a fill stamped at tick *t* has a matching public print at *t* in 96.6% of cases, and the rule first acts at *t*+1), and added four controls that all lose about the spread: other days' ears on this day's prices −23 and −32 thousand a day, fill times shifted by 1,000–9,000 ticks −33 and −31, sides shuffled −20 and −26, and placebo names thinned to the informed bots' fill counts −22 and −20. With conservative fills (what the tape left of the displayed size that tick, and never more than half of it) the rule makes 80 and 60 thousand a day, 15 of 15. Valued at closing mids instead of close marks it makes 77 and 61 thousand. Its cautions are folded into this note; the two that remain open are that none of the saved exports contains a real order that crossed to the bots' quote, and that B47's fills are the same in every saved run, so the futures leg rests on one style of quoting. Table: `results/review.csv`; scripts: `scripts/review/`.

## 6. Day 37, the live day, as a test

Nothing was fitted here (`scripts/day37.py`, `results/day37-follow.csv`, `results/day37-counterparties.csv`).

- **Same rule, our real fills as ears: +12,252 on paper** (futures +13,801, basket +7,737, crops −9,286); flipped −28,813; 10 ticks late +12,940. Flow v5's quotes heard B45 27 times and B47 14 times, against about 220 a day in the bot-day runs, because other players' quotes sat between ours and the bots'. The bot-day estimate thinned to one fill in five gives +18 to +35 thousand, so the live figure is in line with hearing less, not with the bots having stopped knowing.
- **The bots still led.** B45's 27 fills: +9.6 after 100 ticks, +18.1 after 200. B16, B04 and B29 together (54 fills): +11.3 after 100 (standard error 3.0). B47's 14 fills show nothing before 2,000 ticks (+6.4), too few to read. With so few ears the result is fragile: adding B16 to the spot names turns the day's paper total to −3,987.
- **Players carry information too, and they buy dips.** Thomas's 121 fills against us were followed by +8.5 after 100 ticks and +17.1 after 500; Susie's 162 option fills by +14.4 on the crop's far futures after 500; Attis's 257 fills by +5.0 after 100. Each of them traded after the price had moved 2 to 8 points against them over the previous 100–200 ticks, which the bots do not do (their fills are not preceded by a dip on bot days or on Day 37). So the players' timing is not explained by following these bots, and the cause the [mechanism note](../mechanism-anomalies/README.md#14-does-following-the-takers-work-on-day-37-and-does-it-carry-to-futures) left open stays open. A scorecard that learns from every named counterparty would pick the players up without needing the cause. Their fills with us are also part of bursts across the crop: in the tick Thomas traded with us, 32 more lots were taken the same way in that crop's spot and futures, and 8–17 a tick over the next three (`results/day37-taking-after.csv`).

## 7. Where the money is made and lost

| Source | Bot-only days | Days with players | Evidence |
|---|---|---|---|
| Resting quotes with size, hit by the big takers that know nothing | The whole of our backtest profit: 90–120 thousand a day | Gone. 60–90% of spot volume prints inside the bots' spread at other players' quotes; our share of crop volume was 2–6% on Day 37 | [Order flow](../order-flow/README.md), [player days](../../execution/player-days/README.md) |
| Resting quotes with size, hit by those who know | A cost hidden inside the profit: 2–6 a lot in crops, 30 in the basket, 12 in futures | The main loss. Day 37: −21.6 thousand in option quotes to one player | Section 3; [Day 37](../mechanism-anomalies/README.md#7-day-37-the-first-live-day-11232-lost-in-the-options) |
| Taking the bots' quotes with no information | Loses the spread at every horizon | Loses | [CARROT imbalance](../carrot-imbalance/README.md), [dip rule](../mechanism-anomalies/README.md#13-a-dip-rule-with-its-trigger-from-bot-days) |
| Taking the bots' quotes in the direction the informed just traded | +61–82 thousand a day on paper (section 5) | +12 thousand on paper with the few fills heard on Day 37; orders that took the bots' quotes, in bursts across a whole crop, made about +355 thousand after spread (marked 500 ticks later) | Sections 5–6; [takers](../mechanism-anomalies/README.md#12-where-day-37s-money-was-made-taking-the-bots-quotes-after-a-dip) |
| Following other players' one-way basket taking | About nothing | +16 to +24 thousand a day on paper; +8.7 thousand live | [Player-day winners](../player-day-winners/README.md) |

Read as one argument: the price now is public and already fair, so quoting around a better estimate of it only earns while nobody competes. Profit that survives players comes from the price *later*, and the only two readings of that we have found are who is trading (named bots built to know, and players who show they know) and which way players are taking. Both are heard, not computed. The risk sits in the other direction: any resting size is an offer to exactly those counterparties.

## 8. Proposed design: listen and follow (not built)

**Built later the same day: see [section 18](#18-the-build-harvest_listen_v1py).** This section is the proposal as first written.

About 100 lines, no pricing model, no option code.

1. **Ears.** One lot on each side of every crop, the basket and each future, at the tightest price that is still inside the bots' quotes. One lot cannot lose more than one lot's move, so the ears are a cost of information, not a source of income. On Day 37 trades inside the bots' spread happened mostly 0.75–1.25 from the bots' midpoint in the crops (15% within 0.25), 0.25–2.25 in futures and 2–6 in the basket (`results/day37-inside-prints.csv`), so ears further out than that hear little.
2. **Scorecard.** For every counterparty name, bot or player, keep a running average of where the price went after they traded with us, measured at the horizon in section 3. Start from the bot-day values (B45 and B16 in spot, B47 in futures positive, B71 negative, everyone else zero) and update during the day, so a name that stops leading loses its weight and a player who keeps leading gains one. This is the "keep tracking who is informed, no fixed list" requirement. *Updated by sections 11 and 12: the reliable bots are a fixed list carried from day to day, three players are seeded per product family, and only new players are scored from zero.*
3. **Follow.** Rule v0 with the scorecard's weights in place of the fixed names: per crop, a fast score for spot and basket and a slow one for futures; beyond the threshold hold the limit across the crop by taking the bots' best quote; otherwise hold.
4. **Nothing else.** No option quotes (Day 37's loss), no resting size, no fair-value model. The trader reads 19 order books instead of 65, so its CPU time should be a fraction of flow v5's.

It gives up the 90–110 thousand a day that resting quotes earn in bot-only backtests, so **its official backtest number will be lower than flow v5's**. That number is not the game: the same entry made −11 thousand on the one live day.

## 9. Test rule for the build, written before any trader exists

If Marco asks for the build, the trader is tested as follows and the outcome is recorded here whichever way it falls.

- **T1, official backtests, bot-only days 30–36:** mean at least **40,000 a day** (two thirds of the paper figure) and positive on at least **6 of 7** days. Days 22–29 are reported beside it.
- **T2, hearing:** the one-lot ears receive at least **150 fills a day** from B45 and B47 together on days 30–36 (the paper estimate's ears received about 220).
- **T3, control:** the same trader with its direction flipped loses on each of days 31, 33 and 36.
- **T4, CPU:** mean exchange time per call at most **30 µs**.
- **T5, scorecard, reported only:** what the trader earns when every name starts at zero.
- **Forward check on Day 38**, whatever entry is live: rule v0 unchanged on that day's own named fills is positive and its flipped copy negative.

Failing T1 or T3 means it is not a candidate. Passing says it works against bots; whether it is submitted is Marco's decision, and the live question in section 10 is not answered by any backtest.

## 10. Limits and what is not known

- **Hearing on a live day** is the main unknown. Profit falls roughly in proportion to the share of informed fills we hear, and that share depends on other players' quotes and on who is faster at an equal price. It cannot be backtested.
- **Whether others follow the same bots is not visible.** After B45 or B47 traded with us on Day 37, other traders' taking in that crop shows no pattern (41 events, `results/day37-taking-after.csv`). The rule does not need to be first (section 5), but each bot quote can only be taken once per tick.
- **Whether prices react to our own taking on a live day** is open; the official backtest replays fixed prices. The [registered Day 38 test](../mechanism-anomalies/README.md#14-does-following-the-takers-work-on-day-37-and-does-it-carry-to-futures) addresses it.
- **Close-mark noise.** Holding 75–200 far futures a crop into the close adds a random ±27 a lot. On one day (day 22) the marks added 21 thousand over closing mids; over 15 days it nets to +4 and 0 thousand a day by block.
- **One live day.** Section 6 is 41 fills.
- **Why the players' dips recover** is not explained here.

## 11. Is the B29 and B45 lead reliable, and can a trader find the informed names during the day?

Asked by Marco on December 7 after reading the proposal. **This section's tests and pass marks were committed before either script was run.** What had already been seen: the pooled paths of section 3 (so the expectations for B29 and B45 are informed, not blind) and Day 37's B45 fills as a group. Not yet seen: per-day error bars, the shuffled-name null, B29 on Day 37, and anything from the scorecard.

**11a. Reliability (`scripts/reliability.py`).** Fills of B45 and B29, in crops and in the basket, pooled over the saved official runs of days 22–36. Move = (mid after *h* ticks − mid at the fill) × the bot's side, at the bot's own stopping tick (B45 200, B29 20) and also at 100 ticks for both.

- Per day: fills, mean, 95% interval, share of fills that end the bot's way.
- By block (22–29, 30–36): mean with a standard error that treats each day as one observation, since fills inside a day are not independent.
- Null: within each day and product, shuffle the bot names among all named fills 2,000 times and take the same mean for the fills that land on the name. This asks whether any taker that hits our quote would look the same.
- Stability: by crop, by third of the day, and by which saved run the fill came from (different quoting styles).
- Day 37, test only: the same means for the fills we received live, and their difference from the fills of the big takers on that day.

Called **reliable** if, for that bot and product family: the day-level *t* is at least 3 in each block separately, at least 13 of 15 days are positive, the real mean is above every shuffled mean, and no crop or third of the day has the opposite sign. Called **usable by taking** only if the mean at the stopping tick also exceeds the half-spread of the product. Day 37 is reported beside it and cannot make a bot reliable by itself.

**11b. A live scorecard (`scripts/scorecard.py`).** Score v0, fixed here:

- For each fill from name *N* in product *P* at tick *t*, with side *s* (+1 if *N* bought): wait *h* ticks, *h* = 100 for a crop or the basket and 500 for a future (one horizon per product family, nothing specific to a bot). Then *x* = *s* × (mid(*t*+*h*) − mid(*t*)) ÷ half the bots' spread at *t*. So *x* is how many half-spreads the price moved *N*'s way; above 1 would pay for crossing.
- Per name and family keep the count, Σ*x* and Σ*x*². The score is *z* = Σ*x* ÷ √Σ*x*².
- **Cold start:** every name starts empty. A name becomes *informed* when it has at least 10 scored fills and *z* ≥ 3, and is dropped again if *z* falls below 2.
- **With priors:** a name starts with 30 pseudo-fills at its mean and variance from the other 14 bot days. Same thresholds.

Evaluation, days 22–36, ears = the single saved run per day that `follow.py` uses (what one trader would really hear):

- E1, detection from a cold start: on how many days each of B45, B16, B04, B29 (spot family) and B47 (futures) is flagged by ticks 2,500, 5,000 and 10,000.
- E2, false alarms from a cold start: name-days on which any other name is ever flagged.
- E3, with priors: share of the day the five stay flagged, and false alarms.
- E4, value: rule v0 with "the names flagged at that moment" in place of fixed names, for both starts, against rule v0's 81,843 and 61,231.
- E5, Day 37, test only, with our real fills: which names are flagged and when, for both starts. Players' option fills are scored on the crop's far futures at 500 ticks, with buying a call or selling a put counted as buying.

Expectations written now: a cold start will be slow. B45 is right about two times in three, so it should need something like 50–100 fills, most of a day; B47 will not be found within a day. False alarms on fewer than 5% of name-days. With priors, E4 within 10% of rule v0. On Day 37 Thomas should be flagged from a cold start (121 fills).

**Pass mark for "it can be done on the fly without knowing anything beforehand":** B45 flagged by tick 5,000 on at least 12 of 15 days, and false alarms on at most 5% of the other name-days. If that fails, the conclusion is that the scorecard needs the bot-day priors and the live part can only adjust them.

### 11a result: both leads are real on bot days; B45's is tradeable, B29's mostly is not

![Per-day mean move with 95% intervals for B45 and B29, in crops and in the basket, on days 22-36, with Day 37's live fills beside them. Every bot-only day is above zero; B45 is above the half-spread, B29 in crops is below it.](../../plots/fair-value/reliability.png)

| Bot and product, at its stopping tick | Mean move its way | Right / fills | Days positive | Day-level *t*, days 22–29 / 30–36 | Shuffled names: mean, highest of 2,000 | Half-spread | By the rule above |
|---|---|---|---|---|---|---|---|
| B45 in crops, 200 ticks | **+6.16** | 71% of 2,009 | 15 of 15 | 18.0 / 17.0 | 0.61, 1.47 | 2.76 | reliable, usable by taking |
| B45 in the basket, 200 ticks | **+30.6** | 72% of 262 | 15 of 15 | 6.4 / 4.6 | 3.2, 12.0 | 6.04 | reliable, usable by taking |
| B29 in crops, 20 ticks | **+1.83** | 68% of 2,126 | 15 of 15 | 17.9 / 18.2 | 0.29, 0.56 | 2.71 | reliable, **not** usable by taking |
| B29 in the basket, 20 ticks | **+7.83** | 72% of 265 | 15 of 15 | 9.2 / 7.1 | 1.1, 4.0 | 6.05 | reliable, barely above the half-spread |

No split has the opposite sign: by crop B45 is +5.7 to +6.8 and B29 +1.6 to +2.1; by third of the day +5.8 to +6.4 and +1.7 to +2.0; by saved run (different quoting styles) +5.7 to +9.0 and +1.6 to +3.4 (`results/reliability-stability.csv`). So neither is noise on bot days. B29's lead is short and small: in the crops it is two thirds of the half-spread, so following it by taking loses; it is useful at most as a 20-tick confirmation in the basket. One fill says little (B45's per-fill spread is 10.4 around a mean of 6.2): it takes about 26 of B45's crop fills, or 42 of B29's, before the mean is three standard errors from zero.

**Day 37, test only** (`results/reliability-day37.csv`):

| Live fills | Fills | Mean, 95% interval | Minus the big takers that day | *t* of the difference |
|---|---|---|---|---|
| B45 in crops, 200 ticks | 12 | +2.9 (−1.8 to +7.6) | +3.4 | 1.3 |
| B45 in the basket, 200 ticks | 14 | +31.1 (+6.1 to +56.1) | +23.2 | 1.8 |
| B29 in crops, 20 ticks | 6 | +2.2 (+0.1 to +4.2) | +2.6 | 2.4 |
| B29 in the basket, 20 ticks | 7 | +17.4 (+2.8 to +32.0) | +15.9 | 2.1 |

All four point the right way and beat the big takers on the same day, and none is clear by itself with 6 to 14 fills. Added as if independent they are about 3.8 standard errors, but they share one day, so this is encouraging and not proof.

### 11b result: starting from nothing misses its pass mark; a score carried across days works

| Start | B45 flagged by tick 2,500 / 5,000 / end (days of 15) | B16 | B04 | B29 | B47 | Other names ever flagged | Rule v0 following whoever is flagged, per day (22–29 / 30–36) |
|---|---|---|---|---|---|---|---|
| Cold start (score v0) | 5 / **11** / 14 | 7 / 13 / 15 | 2 / 11 / 14 | 0 / 1 / 4 | 1 / 1 / 6 | **12 of 177 name-days (6.8%)**: B07 2, B21 3, B66 3, B71 1, B73 3 | +3,754 / +20,528, 10 of 15 days positive |
| With priors (30 pseudo-fills) | 10 / 14 / 15 | 13 / 15 / 15 | 5 / 12 / 14 | 0 / 1 / 7 | 1 / 3 / 9 | 9 of 177 (5.1%) | +22,354 / +15,297, 12 of 15 |
| Fixed names, for reference (rule v0) | | | | | | | +81,843 / +61,231, 15 of 15 |

**The pass mark is missed on both counts** (B45 by tick 5,000 on 11 days where 12 were required; false alarms 6.8% where 5% was the limit), so finding the informed names from nothing each day is not good enough. The reason is the amount of evidence in one day. After a full day the score averages 4.2 for B45, 5.2 for B16 and only 2.5 for B47 and for B29, against a line of 3. My expectation that 30 pseudo-fills of prior would bring the value within 10% of rule v0 was wrong: that weight leaves every name just under the line at the open, so it behaves almost like a cold start, and the big takers' thousands of fills cross the line by chance now and then and flood the tally. Tables: `results/scorecard-summary.csv`, `scorecard-detection.csv`, `scorecard-value-by-day.csv`.

**Score v1, written after seeing that result, so a proposal and not a test.** Two changes: the prior counts at its real weight (a name's fills on the other bot days, capped at 300, which is about two days of B45), and a name is followed only while its mean lead is also at least one half-spread, the level at which crossing pays. On days 22–36 with the other 14 days as the prior: B45, B16 and B47 are trusted from the first tick on 15 of 15 days and stay trusted all day; B04 for 68% of the day; B29 never (its lead at 100 ticks is 0.72 half-spreads); the big takers never. Other names are flagged on 5 of 177 name-days, four of them B76, a small bot that only buys and whose 15-day mean is 0.97 half-spreads, so borderline and not clearly false. Following whoever is flagged makes **+60,209 and +59,622 a day, positive on 15 of 15** (`results/scorecard-priors.csv` has each name's 15-day score: B16 20.1, B45 16.1, B04 14.7, B47 10.2, B29 9.9, the big takers 0–3).

**Day 37, test only** (`results/scorecard-day37.csv`). From a cold start the scorecard flags Susie through her option trades at tick 3,511 (153 fills, score 5.6, mean lead 4.3 half-spreads on the crop's futures), Thomas in spot at tick 5,408 (62 fills, 3.4), and Susie and Attis in spot only late (ticks 8,021 and 9,495). It flags no bot from a cold start: B45 has 27 fills and a score of 1.9. No big taker is flagged. Under v1 the known bots stay trusted all day and the same three players are added at the same ticks. One caution: Day 37's fills include basket trades where we were the taker, which is why the basket's market maker scores −9.6; a trader should score only the fills on its own resting quotes.

**What this means for the design in section 8.**

1. Who is informed has to be remembered from day to day. Within a day the scorecard can add a strongly informed newcomer by about the middle of the day and can drop a name that turns, but it cannot rebuild the list.
2. In practice the remembered scores are a small table in the trader file, refreshed from our own named fills after each run. That means a new file each day, and so a submission each day, which is Marco's request each time.
3. A name is followed only if its lead exceeds one half-spread. That keeps B45, B16 and B47, and leaves B29 out.
4. Only fills on our own resting quotes are scored.

## 12. Marco's direction: a fixed list for the bots, three seeded players, scoring for new ones

Marco, December 7 about 5:40 PM ET, after section 11: the bots behave the same from day to day, so keep the reliable ones as a fixed list; use the from-zero scoring for real players; seed Susie, Thomas and Attis as known and let the scoring find new ones; and say exactly what we trade when an informed name moves.

**What we trade on a signal.** The same direction, not the same order. When a trusted name buys one lot from one of our one-lot quotes, +1 is added to a tally for that crop, and the tally fades with time. While the tally is beyond the threshold we buy at the bots' best offer, tick after tick, up to the size shown, until we hold the position limit, in more than the product they traded: a B45 fill in CARROT moves us in CARROT spot and in the basket, and a B47 fill in one CARROT future moves us in every CARROT future. Their order was one lot at our price; ours is the limit at the bots' price. We never copy their price or size, and we do not track their midpoint: the only input is which side of our quote they took. We reverse when the tally turns the other way.

**The seeds are chosen on the one live day.** Susie, Thomas and Attis are named because of what they did on Day 37, so everything below is in-sample for the choice of names and cannot confirm it. This is the one place where a live day picks something, at Marco's request. Day 38 is the first test of these names, and a seeded name stays under the same scoring as a new one, so it is dropped by the same rule if it stops leading.

**12a. Did their trades with us lead the price?** (`scripts/players37.py`, `results/players37-paths.csv`.) Move = (mid after *h* ticks − mid at the fill) × the player's side, on the product traded; option trades are measured on the crop's far futures, with buying a call or selling a put counted as buying. The *t* values treat fills as independent, which they are not (fills come in bursts), so they overstate.

| Player, what they traded with us | Fills (lots) | Fall into the trade, last 100 ticks | After 100 ticks | *t* | After 200 | After 500 | *t* | After 1,000 | After 2,000 |
|---|---|---|---|---|---|---|---|---|---|
| Susie, crops | 90 (909) | 2.6 | +1.3 | 2.0 | +0.7 | +1.8 | 0.9 | −4.2 | −6.8 |
| Susie, basket | 57 (73) | 11.4 | **+14.8** | 4.8 | +1.3 | −12.3 | −1.0 | −4.6 | −28.6 |
| Susie, options (move of the crop's far futures) | 162 (1,565) | 4.2 | **+6.1** | 7.4 | +6.7 | **+14.4** | 6.0 | +12.8 | +10.5 |
| Thomas, basket | 61 (61) | 5.6 | **+10.8** | 3.7 | +14.0 | +20.4 | 1.7 | +10.1 | +14.0 |
| Thomas, futures | 57 (340) | 2.3 | +6.3 | 2.9 | +6.7 | +12.8 | 2.5 | −0.5 | −24.6 |
| Attis, crops | 60 (530) | 1.9 | +0.1 | 0.2 | +0.8 | +1.8 | 0.9 | +0.3 | +0.1 |
| Attis, basket | 80 (80) | 6.9 | **+14.5** | 4.6 | +7.0 | +4.0 | 0.4 | −2.2 | −0.9 |
| Attis, futures | 117 (1,195) | −0.4 | +1.1 | 1.2 | +3.2 | +2.6 | 1.5 | +1.5 | +0.7 |
| Frank, crops (not chosen; for comparison) | 43 (215) | 6.3 | −0.5 | −0.4 | −0.2 | −3.3 | −1.4 | +1.7 | +1.3 |

So **Attis led, but only through his basket trades and only for about 100 ticks**: +14.5 against a basket half-spread of about 6, gone by 500 ticks. His 60 crop trades and 117 futures trades with us show nothing. Susie's basket trades look the same and then reverse. All three players' basket trades come after a fall and catch the bounce, the V shape already described in the [taker study](../mechanism-anomalies/README.md); this is a different thing from the bots, whose fills are not preceded by a fall and whose lead keeps building to their stopping tick. The one player signal with a long reach is **Susie's option trades**: the crop's far futures are 14 higher after 500 ticks and still 10 higher after 2,000.

**12b. Rule v0, unchanged, with their fills as the ears** (`results/players37-follow.csv`; paper, closing mids, Day 37). A player's crop and basket fills feed the fast tally (half-life 200), futures and option fills the slow one (1,000).

| Whose fills are followed | As written | Direction flipped | Flat when quiet | 10 ticks late |
|---|---|---|---|---|
| Susie | −15,027 | −25,912 | +3,941 | −17,429 |
| Thomas | −16,982 | +4,293 | +380 | −18,091 |
| Attis | −23,816 | −27,816 | −20,326 | −25,503 |
| Frank (not chosen; for comparison) | +6,812 | −25,273 | −28,178 | +8,794 |
| Susie, Thomas and Attis | −2,609 | −85,263 | +362 | −5,152 |
| B45 and B47 (section 6) | +12,252 | −28,813 | +523 | +12,940 |
| B45, B47 and the three players | +16,793 | −98,573 | +16,920 | +13,315 |

Following any one of the three with the bots' rule **loses**. Together they net to about zero, and adding them to the bots adds 4.5 thousand. The direction is not wrong (flipped, the three together lose 85 thousand); the hold is. The rule keeps a position for hundreds of ticks after a signal whose value is gone in 100, pays the spread on 6 to 8 thousand lots for Susie and for Attis (1.6 thousand for Thomas), and sits through the reversal. The one leg that pays is the futures leg driven by Susie's option trades (+22.0 thousand as written, −30.1 flipped, +22.2 ten ticks late). The size of the noise in this table is shown by Frank, whose trades show no lead in 12a and who still scores +6.8 thousand as written: on one day, a single name's figure of ±10–25 thousand means little.

**12c. The seed table, by the same rule as the bots** (`results/players37-seeds.csv`). Score v1 of section 11b at the end of Day 37 (at least 10 scored fills, score at least 3, mean lead at least one half-spread), with one change: crops and the basket are scored separately, because 12a shows they differ.

| Name and family | Scored fills | Mean lead, half-spreads | Score | Seeded |
|---|---|---|---|---|
| Susie, options | 153 | 4.26 | 5.58 | yes |
| Susie, basket | 57 | 2.62 | 4.27 | yes |
| Attis, basket | 79 | 2.58 | 4.00 | yes |
| Thomas, basket | 60 | 1.86 | 3.29 | yes |
| Thomas, futures | 43 | 4.56 | 2.25 | no (score under 3) |
| Susie, crops | 82 | 0.56 | 1.75 | no |
| Attis, futures | 110 | 1.39 | 1.31 | no |
| Attis, crops | 60 | 0.00 | 0.00 | no |

No other name passes on Day 37. So all three of Marco's names qualify, each through the basket, and Susie also through options.

One practical point: Susie's option trades were heard on Day 37 only because flow v5 quoted ten lots on every option, which is also where it lost 21.6 thousand. The design in section 8 has no option quotes and would not hear them. One-lot option quotes would have: her 162 fills were spread over 29 contracts, and one lot each would have cost about 1.0 thousand marked 500 ticks later (2.6 thousand at the close), while the option-taking bot B61 paid 0.7 to 2.9 thousand on the same one-lot basis (`results/players37-option-ears.csv`). The price is reading all 65 order books again, and it assumes she would still take a one-lot quote.

**12d. Rule v0p for seeded and newly found players, stated before it is run.** Written after seeing 12a to 12c, so it is a proposal shaped by Day 37 and its Day 37 figure is a description, not a test.

- Only the name-families that pass 12c are followed: a player's basket fills move the basket only, and Susie's option fills move every future of that crop.
- A player's tally fades with a half-life equal to the horizon the family is scored at in section 11b: **100 ticks** for the basket and crops, **500** for futures and options. The bots keep 200 and 1,000.
- The players' tally is added to the bots' tally for the same product. While the sum is beyond the threshold it sets the side. When it fades, the position goes back to whatever rule v0 holds for the bots alone (flat if the bots have said nothing). So a player moves us only for as long as their own lead has been shown to last.
- Controls: the players' direction flipped with the bots unchanged; 10 ticks late; players only; one family at a time.

Expectation: the basket part adds between 0 and 10 thousand, because a lead of 2 to 2.6 half-spreads barely pays for crossing the spread in and out; the option part adds about 20 thousand, as the flat-when-quiet column of 12b already suggests. **The test is Day 38**, with the seed table frozen as above and nothing else changed: v0p on that day's own named fills must beat the bots-only rule v0 and its players-flipped copy must do worse than bots-only. If our entry on Day 38 does not quote options, the option family cannot be tested that day and stays unconfirmed.

### 12d result: on Day 37 the players add 33 thousand on paper, nearly all of it from Susie's option trades

Run after the commit that states the rule (`python3 scripts/players37.py short`, `results/players37-short.csv`). Paper, closing mids, Day 37, our real fills.

| Run | Total | Crops | Futures | Basket | Lots traded |
|---|---|---|---|---|---|
| Bots only (rule v0; reproduces section 6) | +12,252 | −9,286 | +13,801 | +7,737 | 2,765 |
| Bots and the four seeded player families | **+45,423** | −9,286 | +39,460 | +15,249 | 8,967 |
| Same, players' direction flipped | −59,079 | −9,286 | −20,707 | −29,086 | 8,281 |
| Same, 10 ticks late | +34,733 | −8,705 | +35,589 | +7,849 | 8,967 |
| Seeded player families only | +41,041 | 0 | +26,370 | +14,671 | 6,627 |
| Seeded player families only, flipped | −94,497 | 0 | −56,184 | −38,313 | 6,643 |
| Bots and only Susie's options | +37,911 | −9,286 | +39,460 | +7,737 | 7,115 |
| Bots and only Thomas's basket | +16,051 | −9,286 | +13,801 | +11,536 | 4,205 |
| Bots and only Susie's basket | +9,589 | −9,286 | +13,801 | +5,074 | 3,841 |
| Bots and only Attis's basket | +3,864 | −9,286 | +13,801 | −651 | 4,549 |

- **The option family carries it.** Susie's option trades add 25.7 thousand through the futures, close to the expectation of about 20. It survives a 10-tick delay and loses when flipped.
- **The basket family is small and mixed**, as expected: +7.5 thousand with all three players together, but one at a time it is +3.8 thousand (Thomas), −2.7 (Susie) and **−8.4 (Attis)**. Attis's basket trades do lead for 100 ticks (12a), yet following them alone loses, because a lead of about 2.5 half-spreads is nearly all spent on crossing the spread in and out, and his signals often arrive while we are already positioned by another name. Ten ticks late the basket gain is nearly gone: +7.8 thousand against +6.9 for the bots alone ten ticks late, so the players add 0.9.
- **This is the favourable case by construction.** The four families were picked because they led on this day at these horizons, and the rule then follows them on the same day at the same horizons. The 33 thousand is an upper bound on one day, not an estimate. Day 38, with the table frozen, is the test stated above.

**What this changes in the design of section 8.**

1. **Bots: a fixed list carried in the file.** B45 and B16 in crops and the basket, B47 in futures, each with its own measured look-ahead (section 3). B29 stays out (lead under the half-spread, section 11). The list is refreshed between days from the saved runs, not relearned inside a day. The in-day score can still switch a listed bot off if it turns (score under 2), which costs nothing when the bot behaves.
2. **Players: seeded per name and product family, and followed for a shorter time than the bots.** Seeds from Day 37: Susie (options, basket), Thomas (basket), Attis (basket). A player's basket trade moves us in the basket for about 100 ticks and then lets go; Susie's option trades move us in that crop's futures for about 500.
3. **New players: from zero, same rule.** At least 10 scored fills on our resting quotes, score at least 3, mean lead at least one half-spread; dropped under 2 or under half a half-spread. On Day 37 this rule, from nothing, would have found Susie's options by tick 3,511.
4. **Open choice: one-lot option quotes as ears.** They are the only way to hear the one player signal that paid. On Day 37 they would have cost about 1 to 2.6 thousand against Susie and earned about as much from B61, and they bring back the reading of 65 order books.
5. **A seeded name can be used against us.** A player who works out that we follow one-lot trades can trade one lot to move us. The exposure per false signal is the basket limit for 100 ticks, about two half-spreads on 30 lots, and the in-day score drops a name whose trades stop leading; it is a cost to watch on Day 38, not a reason to leave the names out.

## 13. Marco's weighted confidence: weights per name, agreement, and scaling in

Marco, December 7 about 5:47 PM ET: the confidence that a crop is moving should be a weighted sum of how much each trusted name is committed, by volume and direction, with B45 weighted most and other trusted names less, and when they agree we commit everything.

Rule v0 is this with one voice per product family, weight 1, and "everything" at the first half-fill's worth of tally. What can be tested on bot days is whether more voices, weights, agreement and scaling in do better. Players are absent on those days, so the other trusted voices are the other look-ahead bots. **Variants and pass rule are fixed here before the run** (`scripts/weights.py`; its engine was checked to reproduce rule v0 on days 22, 29 and 33, and nothing else was run). Already seen from section 5's controls: a threshold of 1.0 makes less (67.6 and 49.6 thousand a day), adding B16 at B45's half-life makes slightly more (84.4 and 69.9), going flat when quiet makes less (63.3 and 40.8).

One fact shapes all of it: **with one-lot quotes we see one lot per fill**. A name's "volume" to us is how often it hits our quotes. (The saved runs behind these days quoted more than one lot, and B45's fills in them average 6.7 lots; the rule counts fills, not lots. The reviewer checked that fill size adds nothing visible: the 200-tick move is +5.9 and +5.8 after 5-lot fills and +6.2 and +6.0 after 9- and 10-lot fills.)

Every variant keeps rule v0's orders (one tick after the fill, the bots' best quote up to the size shown), its futures leg (B47, half-life 1,000) unless stated, and its marks.

| | Variant | What changes |
|---|---|---|
| R0 | Rule v0 | reference |
| W1 | Four spot voices, weighted | B45, B16, B04, B29, each fading at its own stopping tick (200, 100, 50, 20), weighted by its mean lead on days 22–29 relative to B45 (1, 0.54, 0.37, 0.31) |
| W2 | Four spot voices, equal weights | as W1 with weight 1 each |
| W3 | B45 and B16, weighted | the two names whose lead exceeds the half-spread |
| W4 | B45 and B16, equal weights | |
| G1 | Commit only while they agree | full limit in a crop or the basket only while B45's and B16's own tallies are both beyond 0.25 on the same side; otherwise keep what is held |
| S1 | Scale in and hold | position = limit × tally ÷ F, growing as the tally grows and kept until the tally passes the threshold on the other side; F = 1, 2, 4 fills' worth |
| S2 | Position follows the tally | position = limit × tally ÷ F, up and down; F = 1, 2, 4 |
| C1 | One confidence per crop | B45's and B47's tallies added into one score that steers the crop's spot, every future and the basket |

Also, as description (`results/weights-agreement.csv`): the 200-tick move after a B45 crop fill, split by whether B16, B04 and B29 net agreed, were silent or disagreed in the 100 ticks before, and by whether B45 itself had just traded the same side once, twice or more, or the other side.

**Pass rule.** A variant improves on rule v0 only if it makes more on days 22–29 and on days 30–36, and on at least 10 of the 15 days. The weights use days 22–29 only, so days 30–36 check them.

**Expectations.** More voices help a little. Weights change little, because any one fill from B45 or B16 already passes the threshold; weights matter only when voices conflict. Requiring agreement loses most of the profit. Scaling in makes less on average than all-in, because in this replay prices do not react to our size and the first fill already carries the information, but it should vary less from day to day. One confidence per crop: unsure; I expect the futures to trade more often and make less. Agreement and streaks should show a larger move after the fill.

**Limit known in advance.** The replay cannot show the cost of size on a live day, where prices may react to our own taking. That is the case for scaling in, and nothing here can measure it.

### 13 result: weights per name pass; waiting for agreement and scaling in both make less

`results/weights-summary.csv`, `weights-by-day.csv`, `weights-agreement.csv`. Paper, per day.

| Variant | Days 22–29 | Days 30–36 | Days above rule v0 | Worst day | Lots a day | By the pass rule |
|---|---|---|---|---|---|---|
| R0 rule v0 | 81,843 | 61,231 | | 9,065 | 8,854 | reference |
| **W1 four voices, weighted by lead** | **89,761** | **66,866** | **13 of 15** | 19,577 | 11,982 | **improves** |
| W2 four voices, equal weights | 82,194 | 65,672 | 9 | 20,405 | 18,764 | no (9 days) |
| W3 B45 and B16, weighted | 86,363 | 67,334 | 11 | 16,133 | 10,840 | improves |
| W4 B45 and B16, equal weights | 87,264 | 70,420 | 10 | 20,039 | 12,986 | improves |
| G1 commit only while B45 and B16 agree | 73,592 | 59,224 | 3 | 2,740 | 7,071 | worse |
| S1 scale in and hold, full at 1 / 2 / 4 fills | 80,673 / 71,937 / 46,956 | 60,033 / 51,395 / 33,013 | 3 / 2 / 0 | 8,076 / 4,156 / 1,975 | 8,322 / 6,339 / 3,693 | worse |
| S2 position follows the tally, full at 1 / 2 / 4 | 58,181 / 39,907 / 21,294 | 40,413 / 27,127 / 15,091 | 0 | −12,656 / −13,454 / −8,783 | 16,367 / 12,817 / 7,435 | worse |
| C1 one confidence per crop | 76,899 | 53,743 | 5 | −21,573 | 12,527 | worse |

The 200-tick move after a B45 crop fill, by what came just before (days 22–29 / 30–36; the crop half-spread is 2.8):

| Before the fill | Fills | Mean move | Share that end B45's way |
|---|---|---|---|
| B16, B04, B29 net agreed in the last 100 ticks | 318 / 290 | +6.5 / +6.9 | 74% / 76% |
| They were silent | 348 / 325 | +6.8 / +5.8 | 75% / 71% |
| They net disagreed | 299 / 250 | +4.3 / +5.9 | 64% / 70% |
| B45's first fill in 200 ticks | 433 / 371 | +5.2 / +5.4 | 69% / 71% |
| B45 had traded the same side once in the last 200 ticks | 251 / 259 | +6.9 / +8.1 | 73% / 78% |
| B45 had traded the same side twice or more | 98 / 81 | **+10.5 / +10.6** | **88% / 86%** |
| B45 had just traded the other side | 183 / 154 | +3.9 / +2.7 | 65% / 60% |

- **More voices beat rule v0; what the weights are for is narrower than I first wrote.** Four voices weighted by lead add 7.9 and 5.6 thousand a day and beat rule v0 on 13 of 15 days, with weights taken from days 22–29 only. With equal weights the same four voices trade twice as much for a smaller gain, because B29 and B04, whose lead is under the half-spread, then move us by themselves. With lead as the weight they cannot: one B29 fill is worth 0.31 against a threshold of 0.5, so it only adds to what the others say. That is all the table supports for lead weights. It does not support them for B16: B45 and B16 at equal weight (W4) do as well as the four weighted voices, which against W4 are +2.5 thousand a day on days 22–29, −3.6 on days 30–36 and ahead on 7 of 15 days (reviewer's comparison). **The gain comes from adding B16 as a voice; whether B04 and B29 are added at small weights or left out is not settled by these days.** This also gives the threshold a meaning. In B45's units 0.5 is an expected move of about 3.1, just above the 2.8 it costs to cross the spread, so the rule reads: **add up the expected move each trusted name's recent trades imply, and act when the sum pays for crossing.**
- **Waiting for agreement makes less.** B45 alone is right 71–75% of the time when the others are silent, the same as when they agree; even when they disagree it is right 64–70% and the move is 4.3–5.9, still above the cost. Standing aside until a second name confirms gives up those trades (G1: −8.2 and −2.0 thousand a day).
- **How much B45 has committed is real information.** Marco's point about volume holds: a third same-side B45 fill within 200 ticks is followed by +10.5 and is right 86–88% of the time, twice the move of a first fill. **But scaling in does not pay in this replay**, because the first fill is already worth 5.2, nearly twice the cost, so holding less than the limit on it gives up money: full size at one fill's worth is 1.2 thousand a day lower than rule v0, at two 10 thousand lower, at four 28–35 lower. It is not steadier either: the spread of daily results falls only in step with the profit (my expectation here was wrong). The information in the streak is used by the tally in another way: after B45 trades the other side the tally nets out and the rule holds, which is the case where the move (2.7–3.9) is about the cost.
- **Letting the position shrink as the tally fades** is the worst of the sizing choices (S2), the same finding as "flat when quiet".
- **One confidence per crop is worse.** Mixing B45's 200-tick view and B47's 1,000-tick view into one score makes the futures follow short signals and the spot follow long ones (−4.9 and −7.5 thousand a day, with a losing day of −21.6 thousand). Confidence is per crop and per speed: a fast score for spot and the basket, a slow one for futures.

**What this changes in the design.** The rule to build has a small table of trusted names, each with a weight and its own fade time; the weighted sum per crop is the confidence; at the threshold we take the full limit and hold it. The table's values are an open choice between W1 (four names at lead weights) and W4 (B45 and B16 at weight 1), to be settled by the official backtests. A seeded player enters the same sum with the lead measured for it, which for the three players' basket trades is about 0.35–0.45 of B45's basket lead, so one player's basket trade alone does not move us and two agreeing do. That weighted form for players has **not** been run on Day 37 (12d used weight 1), to avoid a further look at the one live day; Day 38 tests it.

**Limits.** All-in wins in a replay where prices ignore our size. On a live day prices may react to our own taking (section 10), and then scaling in could be right. W1's gain over rule v0, 6–8 thousand a day, is small beside the day-to-day spread of 60 thousand. **Review (second agent, on 87b5d27).** An independent implementation reproduced R0, W1, W3 and W4 on every day. Its own control: with B45 unchanged and the three added voices' fills moved to another time of day, or replaced by the same number of fills from uninformed bots, the result is 5 to 8 thousand a day *below* rule v0 and none of 40 draws beats it, so W1's gain is information in those bots' timing and not a by-product of trading more. Weights taken from days 30–36 instead give 91,384 and 68,724, so nothing hangs on the block. Its caveat: the four names and their stopping ticks were chosen in section 3 on all 15 days, so days 30–36 check the weights, not the choice of voices.

## 14. Could the players' leads be luck, and how should a position be closed?

Marco, December 7 about 5:52 PM ET: how do we know Attis and Susie were not just lucky, with a price that wandered and happened to go their way; and once we are fully in, do we exit when the signal weakens or on a clock, and all at once or in steps. **Both parts are fixed here before either script is run**; only the exit engine's check against rule v0 has been run.

**14a. Luck (`scripts/luck37.py`, Day 37, description of one day).** For every name and product family with at least 30 scored fills, players and bots alike, the lead in half-spreads at the scorecard's horizon (section 11b), with:

- a 95% interval from a bootstrap over **clusters**. A cluster is that name's fills in the family less than one horizon apart: their outcome windows overlap, so they are one observation, not several. Section 12's *t* values ignored this.
- **Null A, the price just wandered:** each cluster gets a random direction. This is the question as Marco put it.
- **Null B, anyone who hit our quotes then would look the same:** names are shuffled among all named fills in the same product.
- **Null C, right about the day, not about the moment:** the name's whole series of fills is moved to another time of day, sides kept. A player who simply bought all day on a day that rose passes A and fails C.
- **Both halves of the day** separately.
- **The number of looks.** Each *p* value is multiplied by the number of name-families examined, since the best of many will look good by chance.
- **Fills needed:** how many fills at this lead and this clustering it takes to be three standard errors from zero.

A lead is called **unlikely to be luck within the day** if all three adjusted *p* values are under 0.01 and the lead is positive in both halves. Nothing here can show that it repeats on another day; one day is one draw of whatever that player was doing.

Expectation: Susie's options pass. The three basket families pass A, and are less clear on B, because the big taker bots that hit our basket quote also score above zero (0.5 to 1.5 half-spreads in 12c); after counting the looks I do not expect all three to pass.

**14b. Exits (`scripts/exits.py`, bot days 22–36, rule v0's entry in every variant).** A look-ahead is 200 ticks for spot and the basket and 1,000 for futures. "Quiet" means the tally is back inside the threshold. An exit only reduces the position.

| | Variant |
|---|---|
| X0 | Hold until the confidence turns to the other side, then reverse (rule v0) |
| X1 | Exit as soon as it is quiet (signal weakens) |
| X2 | Exit all at once on a clock: 1, 2 or 5 look-aheads after it went quiet |
| X3 | Exit in thirds, at 1, 2 and 3 look-aheads after it went quiet (same average time as X2 at 2) |

Same pass rule as section 13: better than X0 on both blocks and on at least 10 of 15 days. Because an exit is about risk, the worst day and the spread of daily results are reported beside the mean.

Expectation: X0 makes the most. After B45's 200 ticks the price does not come back (+6.2 at 200, +7.5 at 1,000 in section 4), so an exit pays half a spread to leave a position that is not expected to lose, and pays it again if the next signal is on the same side. Earlier exits cost more. Thirds and all-at-once at the same average time should be close. Exits should narrow the spread of daily results.

### 14a result: no player's lead passes the bar on one day; Susie's option trades come closest, and in the basket any taker of our quote led

`results/luck37.csv` (as stated above, 21 name-families) and `results/luck37-posthoc.csv` (two corrections made after the first run, below). **By the rule fixed beforehand, no name-family passes.**

Two faults in the stated method showed in the first run, and are corrected in a second table that is labelled post hoc:

1. Chain-linked clusters collapse a dense series into almost nothing (Susie's 153 option fills became 5 clusters, Attis's 110 futures fills one), so for futures and options a cluster is instead a fixed block of one horizon per crop.
2. The basket pool for Null B included B02, the basket's maker, whose 601 fills are trades where *we* were the taker and which average −1.7. That pulled the shuffled mean below zero and made everyone else look good. Null B is repeated among the names that took our quotes.

| Name and family | Fills | Separate episodes | Lead, half-spreads (95% interval) | Episode score | Null A: price wandered | Null B: any taker of our quote (their mean) | First / second half of day | Fills needed for 3 standard errors |
|---|---|---|---|---|---|---|---|---|
| Susie, options | 153 | 26 blocks (see below) | 4.26 (2.2 to 6.5) | 2.97 | 0.0003 | under 0.0002 (0.27) | 5.4 / 3.3 | 156 |
| Thomas, basket | 60 | 28 | 1.86 (0.9 to 2.9) | 2.75 | 0.002 | 0.29 (1.49) | 1.8 / 2.0 | 71 |
| Susie, basket | 57 | 25 | 2.62 (1.1 to 3.9) | 2.60 | 0.0006 | 0.035 (1.41) | 1.7 / 3.4 | 76 |
| Attis, basket | 79 | 26 | 2.58 (0.6 to 4.7) | 2.07 | 0.014 | 0.015 (1.36) | 2.0 / 3.3 | 166 |
| B13, basket (a taker bot with no lead on bot days) | 118 | 32 | 0.95 (0.4 to 1.6) | 2.78 | 0.002 | 0.93 (1.68) | 1.1 / 0.8 | 138 |
| B21, basket (the same) | 57 | 33 | 1.47 (0.2 to 2.9) | 2.09 | 0.016 | 0.53 (1.53) | 1.0 / 1.9 | 118 |
| Thomas, futures | 43 | 15 | 4.56 (−0.4 to 8.8) | 1.59 | 0.054 | 0.011 (0.80) | 0.3 / 4.8 | 153 |
| Attis, futures | 110 | 29 | 1.39 (−0.7 to 3.4) | 1.33 | 0.096 | 0.11 (0.74) | 0.7 / 2.0 | 563 |
| Attis, crops | 60 | 33 | 0.00 (−0.9 to 1.0) | 0.00 | 0.51 | 0.57 (0.16) | −0.1 / 0.1 | n/a |

The *p* values are before multiplying by the 20 name-families in the table's run; multiplied, only Susie's options stay small (0.006 and under 0.004), and that figure does not hold still (next paragraph). Null C (same trades at another time of day), from the first run: Susie's options under 0.0002, Susie's basket 0.002, Attis's basket 0.003, Thomas's basket 0.05; its draws are not independent of each other, so it is weaker than it looks.

- **A wandering price is unlikely for the basket trades taken one name at a time** (1 chance in 70 for Attis, 1 in 500 or less for Susie and Thomas), and each leads in both halves of the day. But twenty name-families were examined, and at Attis's level about one in four such searches turns up a result that good from nothing.
- **In the basket, part of the lead belongs to the act and more of it to the name.** *Corrected after review: I first wrote that everyone who took our basket quote led by about 1.5 half-spreads. That is the pooled mean, and the three players are 196 of its 574 fills.* Without the players the takers' mean is 1.09, and for the four plain taker bots it is 0.80: B13 0.95 and B21 1.47, while B07 (0.47) and B38 (0.31) show nothing. The players' 1.9 to 2.6 is two to three times that. Shuffled against the bots only, the players' *p* values are 0.016 (Susie), 0.011 (Attis) and 0.14 (Thomas), which still do not survive twenty looks. So a plain taker of our basket quote on a player day carries a small lead at most, and "someone took our quote" is not a signal by itself.
- **Susie's option trades are the strongest case, and borderline however they are counted**: 4.3 half-spreads, far above the other option takers at the same quotes (0.3), positive in both halves. Against a wandering price the answer depends on what counts as a separate episode, which the reviewer worked through exactly: the 26 fixed blocks give 0.0003 (0.006 after twenty looks, under the bar), but 20 of those blocks adjoin another block of the same crop and so are not separate, and sliding the same grid moves the figure between 0.0003 and 0.0096; chaining fills within a crop gives 10 episodes and 0.003; the definition fixed beforehand gives 5 episodes and 0.06. After twenty looks that is anywhere from 0.006 to above 1. Probably not luck inside the day, not shown. Still one day, and one player's view of two crops.
- **Episodes, not fills, are the unit.** Fills in a burst share one outcome. Counted by episode none of the four seeded families reaches the score of 3 that section 12c gave them by counting fills (2.1 to 2.8, and 2.97 for Susie's options).
- **The contrast with the bots** is the number of days: B45's lead is positive on 15 of 15 days with a day-level *t* of 17 to 18 (section 11a). A player has one day.
- **What settles it** is more days. At these leads a basket family needs about 70 to 170 fills to be three standard errors clear and has 57 to 79, so Day 38 roughly doubles the evidence: the same lead again and the two days together pass; no lead and the name is dropped.

### 14b result: holding until the confidence turns makes the most; no exit made the days steadier

`results/exits-summary.csv`, `exits-by-day.csv`. Paper, per day.

| Variant | Days 22–29 | Days 30–36 | Days above X0 | Worst day | Spread of daily results | Lots a day |
|---|---|---|---|---|---|---|
| X0 hold until it turns, then reverse | 81,843 | 61,231 | | 9,065 | 62,459 | 8,854 |
| X1 exit as soon as it is quiet | 63,285 | 40,794 | 1 | −18,620 | 59,177 | 17,046 |
| X2 all at once, 1 look-ahead after quiet | 76,580 | 58,916 | 5 | 9,827 | 60,166 | 11,232 |
| X2 all at once, 2 look-aheads | 79,743 | 60,328 | 2 | 7,998 | 62,753 | 9,802 |
| X2 all at once, 5 look-aheads | 81,724 | 61,201 | 2 | 9,065 | 62,377 | 8,929 |
| X3 in thirds at 1, 2, 3 look-aheads | 79,297 | 60,658 | 4 | 10,057 | 61,919 | 10,122 |

No exit improves on holding, and the earlier the exit the more it costs: leaving when the signal weakens gives up 18.6 and 20.4 thousand a day and creates losing days. Thirds and all-at-once at the same average time are the same within a thousand. The expectation that exits would steady the results was wrong: the spread of daily results is 59 to 63 thousand in every row, and the worst day is about the same except for X1, where it is a loss of 18.6 thousand. The reason holding wins is in section 4: after an informed bot's look-ahead the price stays where it went, so leaving pays half a spread for nothing, and pays it again when the next signal says the same.

**The same exits on the four-voice rule W1 (reviewer's independent calculation).** Against W1 held: exit when quiet −40.8 and −40.3 thousand a day (0 of 15 days above); clock at one look-ahead −2.9 and +0.9; clock at two look-aheads 0.0 and +0.4 (9 days above); thirds −0.9 and +0.4. So with more voices, leaving when the signal weakens costs twice as much, because the fast voices fade in 20 to 100 ticks, and a clock of two look-aheads ties holding instead of losing to it. No exit reaches the pass rule there either.

**Exit rule for the design.** For positions driven by the bots: no tiers, and no exit when the signal weakens; a long clock is neither better nor worse than none, so none is kept for simplicity; hold the limit until the confidence passes the threshold on the other side, then reverse in one go (which is an exit and an entry at once). For positions driven by a player, whose lead is gone after its window and sometimes reverses (12a), let go when the window ends, all at once, back to what the bots say (rule v0p). Two things this replay cannot price: carrying the limit into the close, where far futures are marked ±27 a lot from their mid (section 10), and prices reacting to our own exit on a live day.

**What section 14 changes in the design.**

1. The scorecard counts **episodes**: fills by one name in one family less than a horizon apart are one observation.
2. Susie, Thomas and Attis stay in the remembered table with their Day 37 evidence, as Marco asked, but by the episode count they are **just under the line**, not over it. They are followed on Day 38 only once that day's trades take them over (a few more leading episodes), and dropped if they do not lead.
3. In the basket the players' names carry more than a plain taker does (1.9 to 2.6 half-spreads against 0.8), but not enough to clear the bar on one day. *(Corrected after review; the first version said the name added little.)*

## 15. Do the bots lead on both sides, and how do the one-lot quotes keep listening at the limit?

Marco, December 7 about 6:00 to 6:12 PM ET: if we are all in at the limit, how does the one-lot detection stay on; if we stay one lot short and an uninformed trader takes that lot, we must pay the spread to get back to one short; do the bots that predict rises also predict falls; and does the signal count a trusted name lifting our ask as bullish.

**The sign, which needs no test.** In `follow.py` a fill counts +1 when the bot bought from us, which is a trade at our ask, and −1 when it sold to us at our bid. A trusted name lifting our ask raises the crop's tally and we buy; a trusted name hitting our bid lowers it and we sell. Section 5's flipped control is this rule with the sign reversed, and it loses 117 to 134 thousand a day.

**The limit problem, stated exactly.** The exchange refuses orders that could take a position past the limit. Long at the full limit we cannot rest a bid, and the bid is the quote that trusted *sellers* hit, which is the warning that the move is turning. So at the full limit we are deaf on exactly the side that matters. Holding one lot short keeps the bid alive until someone takes it, and most takers are uninformed (about 98% of the fills in a saved run).

**Both parts below are fixed before either script is run**; only the simulation's check against rule v0 has been run.

**15a. Both sides (`scripts/sides.py`).** The fills of B45 (crops and basket, 200 ticks), B16 (100), B04 (50), B29 (20) and B47 (futures, 1,000), pooled over the saved runs of days 22–36, split into fills where the bot bought and fills where it sold; by block and by crop; standard errors with each day as one observation. A bot **leads on both sides** if each side's mean is positive on at least 13 of 15 days and, for B45, B16 and B47, above the half-spread in both blocks. Expectation: symmetric; a bot that sees the price 200 ticks ahead sees falls as well as rises.

**15b. Listening at the limit (`scripts/ears_limit.py`).** Rule v0 with the ears made explicit. Every fill in that day's saved run is treated as a taker arriving at our one-lot quote on that side and at that price. We receive it, one lot, and hear it, only if that quote could rest: the bid needs a position below the limit, the ask a position above minus the limit, and at most one fill per side, product and tick. Only received fills from B45 and B47 reach the tallies. The lots the ears trade are in the position and the profit.

| | Variant |
|---|---|
| P | The paper model so far: full limit, every fill heard, ear lots not counted (rule v0) |
| L0 | Full limit, no reserve: at the limit the ear on that side is off |
| L1 | One lot short; when a taker uses the spare lot, stay deaf on that side until the position moves |
| L1p | One lot short; when a taker uses the spare lot, hand it back at the bots' quote on the next tick (pay the spread) |
| L2, L2p | The same with two lots short |

Reported for each: profit per day by block, B45 and B47 fills heard and missed per day, lots handed back, and how much of the time a product sat at its limit. Expectation: L0 loses most of the profit, because it cannot hear the turn. One lot short alone helps little, because an uninformed taker uses the spare lot within a few ticks. Paying to get back is the best of the four, at a cost of about two points a lot handed back. I am unsure of the sizes.

What this cannot show: the saved runs' quotes were larger than one lot and their prices were that trader's, so "the same takers arrive at our one-lot quote" is an assumption, the same one the paper model already makes.

### 15a result: the bots lead equally whether they buy or sell

`results/sides.csv`, `sides-by-crop.csv`. Days 22–36 pooled; the block figures are in the table file.

| Bot, product, stopping tick | When it bought: move, right, days positive | When it sold: move, right, days positive | Half-spread |
|---|---|---|---|
| B45, crops, 200 | +6.21, 72.5%, 15 of 15 | +6.10, 71.8%, 15 of 15 | 2.8 |
| B45, basket, 200 | +32.6, 73%, 14 of 15 | +28.6, 74%, 14 of 15 | 6.0 |
| B16, crops, 100 | +3.65, 67%, 15 of 15 | +3.44, 67%, 15 of 15 | 2.8 |
| B04, crops, 50 | +2.22, 64%, 15 of 15 | +2.23, 65%, 15 of 15 | 2.8 |
| B29, crops, 20 | +1.71, 67%, 15 of 15 | +1.95, 69%, 15 of 15 | 2.7 |
| B47, futures, 1,000 | +12.4, 64%, 14 of 15 | +10.8, 63%, 14 of 15 | 3.0 |

Every bot passes the rule on both sides, in both blocks (lowest block figure for a bot that must clear the half-spread: B16's sells on days 22–29, +3.19 against 2.75). By crop and block no side has the opposite sign; the thinnest cells are B47's (POTATO sells on days 30–36 +1.4, BROCCOLI buys +3.7), which rest on about 80 fills each. A fall is predicted as well as a rise.

### 15b result: keep one lot short and pay the spread to stay there

`results/ears-limit-summary.csv`, `ears-limit-by-day.csv`. Paper, per day, with the one-lot quotes' own trades in the position and the profit.

| Variant | Days 22–29 | Days 30–36 | Days positive | Worst day | B45 and B47 fills heard / missed a day | Lots handed back a day |
|---|---|---|---|---|---|---|
| P paper model (hears everything) | 81,843 | 61,231 | 15 | 9,065 | 220 / 0 | |
| L0 full limit, no spare lot | 31,881 | 33,587 | 12 | −12,984 | 137 / 83 | |
| L1 one short, stay deaf | 57,482 | 52,282 | 14 | −1,375 | 171 / 49 | |
| **L1p one short, pay to get back** | **80,178** | **58,705** | 15 | 4,979 | 211 / 10 | 3,056 |
| L2 two short, stay deaf | 62,282 | 57,984 | 14 | −1,176 | 183 / 37 | |
| L2p two short, pay to get back | 77,806 | 56,880 | 15 | 4,965 | 211 / 10 | 3,056 |

- **Going to the full limit with no spare lot costs half the profit or more**, as expected: 83 of the 220 trusted fills are never heard, and they are the ones on the turning side.
- **Marco's concern is right about the mechanism and the answer is to pay.** An uninformed taker does use the spare lot, about 3,000 times a day across the 19 products. Handing that lot back at the bots' quote keeps the hearing at 211 of 220 and leaves the result within 1.7 and 2.5 thousand a day of the ideal. Staying deaf instead ends 9 to 24 thousand a day below the paper model. *Corrected in section 16: I first wrote that paying is cheap, 2 thousand a day. That is a net figure. The one-lot quotes' own trades earn about 25 thousand a day on these days (benchmark PE: 107,195 and 85,025), and holding the position at exactly one short costs about 26 thousand of it back. Paying still beats staying deaf by 6 to 23 thousand, and a band around the target (16c) keeps 8 to 9 thousand more.*
- **A second spare lot does not replace paying.** Two short and deaf (62.3 and 58.0) is better than one short and deaf, and far below one short and paying. With paying, the second lot only gives up position (−2.4 and −1.8 thousand).
- The 10 trusted fills still missed are second fills on the same side in the same tick, which a one-lot quote cannot take.

**What section 15 changes in the design.** Follow orders stop one lot short of the limit in every product that has ears. When a taker uses the spare lot, the next tick hands one lot back at the bots' quote, whoever the taker was, unless it was a trusted name, in which case the tally has moved and the follow rule decides. The paper figure for rule v0 with this in it is **80.2 and 58.7 thousand a day** in place of 81.8 and 61.2, and 88.2 and 67.6 with the band of section 16c.

## 16. After a one-lot quote is taken: refill at once or wait?

Marco, December 7 about 6:25 PM ET: if a strategy decides our price is wrong it will take the same quote again and again, so do we replace a taken quote at once or wait. **Fixed here before either script is run**; only the simulation's check against rule v0 has been repeated.

What is at stake on each side. A quote that is taken costs us one lot at a price somebody else chose to trade at. If the taker knows something, that lot loses about their lead. That is the price of the information, and with a one-lot quote it is one lot per hit however often they come. Against that, a quote that is not there hears nothing, and section 13 found that a trusted name's *repeated* hits are the strongest signal there is (a third same-side B45 fill within 200 ticks is right 87% of the time).

**16a. How often it happens and what it costs (`scripts/repeats.py`).** A fill is a *repeat* if the previous fill on the same product and side came from the same name at most 20 ticks earlier. The result of a fill is what one lot on our side is worth 100 ticks later, from our fill price. On bot days 22–36 (the saved run per day): repeats per day and their result, for each look-ahead bot and for the rest. On Day 37 (our real fills, where flow v5 quoted ten lots on options and several on crops and futures): the same per player and family, both as it really was and as it would have been at one lot per fill.

**16b. Refill delay (`scripts/ears_limit.py refill`).** On top of section 15's chosen handling (one lot short, hand the spare lot back), bot days 22–36:

| | Variant |
|---|---|
| R0 | Refill at once: the quote is back on the next tick |
| R1, R5, R20 | After a quote is taken, leave that side empty for 1, 5 or 20 ticks |
| C20, C100 | Refill at once, except that when the same name takes the same quote twice within 20 ticks, leave it empty for 20 or 100 ticks |
| T20, T200 | Refill at once, except after a trusted name took it: leave that side empty for 20 or 200 ticks (we already have the signal, so stop paying for it) |

A quote cannot refuse one taker and serve another, so a cooldown "for one name" can only mean pulling the quote for everyone. Same pass rule as before: better than R0 on both blocks and on at least 10 of 15 days.

**Expectations.** On bot days repeats by the same name are a few percent of fills and their cost is small, because one lot is one lot. Waiting loses: fewer trusted fills are heard and the uninformed takers who pay us are missed. R1 costs little, R20 several thousand a day. The trusted-name cooldown I am unsure about: it saves a few lots that lose about 6 each, and gives up the repeated hits that keep the tally alive. On Day 37 I expect Susie's option fills to be the case Marco describes, back to back and costly at ten lots each, and about a tenth of that at one lot.

**What bot days cannot show.** A player who studies our quote and takes it deliberately is not in these days. Day 37 is the only evidence on that, and it is one day with a different trader's quotes.

**16c. Added after 16a and 16b were run, and stated before its own run: a band around the target.** Splitting section 15's result showed something I had described wrongly. The one-lot quotes' own trades earn about 25 thousand a day on bot days at the saved run's quote prices (benchmark PE: 107,195 and 85,025 with the ear lots counted and no limit on them, against 81,843 and 61,231 without), and keeping the position at exactly one lot short costs about 26 thousand of that back, in about 3,000 lots handed back and 1,900 lots bought again after an ear sold one. So "paying costs 2 thousand a day" was the net of two large numbers, not the cost of paying. The ranking in section 15 stands (paying beats staying deaf by 6 to 23 thousand). The question it opens is whether the position has to be pinned so tightly. Variants, on bot days, same pass rule against R0:

| | Variant |
|---|---|
| B1 | One lot short; hand a lot back only at the full limit; do not buy back a lot an ear sold until the position is more than 2 lots under the target |
| B1w | The same with 4 lots of slack |
| B2 | Target two lots short; hand a lot back only at the full limit (to one short); 2 lots of slack below the target |

Expectation: several thousand a day better than R0 with the same hearing, because fewer lots cross the spread; I do not expect all of the 26 thousand back, since a wider band also holds a smaller position.

### 16a result: back-to-back hits are rare from the bots that know, common from the bots that pay us, and cost a few hundred a day from players

Bot days 22–36, one lot per fill, result 100 ticks later from our fill price (`results/repeats-bot-days.csv`):

| Who took our quote | Fills a day | Repeats a day (share) | Result per lot: first hit / repeat | All their fills, per day | Their repeats, per day |
|---|---|---|---|---|---|
| B45 | 141 | 4.3 (3.0%) | −1.9 / −2.9 | −270 | −12 |
| B16 | 159 | 3.8 (2.4%) | −2.4 / −4.5 | −388 | −17 |
| B04 | 177 | 4.9 (2.8%) | −0.8 / −0.5 | −144 | −3 |
| B29 | 146 | 4.5 (3.1%) | −0.2 / −0.3 | −23 | −1 |
| B47 | 79 | 0.7 (0.8%) | +0.3 / −4.8 | +22 | −3 |
| All other bots | 8,973 | 1,550 (17%) | +2.1 / +2.1 | +19,167 | +3,321 |

The bots that know take about 800 a day from one-lot quotes in total, and 36 of it through repeats. That is what the information costs. The takers that know nothing hit the same quote again far more often, and each time they pay us the same 2 points.

Day 37, our real fills with the basket maker left out (`results/repeats-day37.csv`); flow v5 quoted one lot in the basket and several to ten elsewhere:

| Who, product | Fills (lots) | Repeats (share) | Per lot: first hit / repeat | As it was | At one lot per fill | Of which repeats |
|---|---|---|---|---|---|---|
| Attis, basket | 80 (80) | 24 (30%) | −7.6 / −13.7 | −757 | −757 | −329 |
| Thomas, basket | 61 (61) | 21 (34%) | −4.9 / −7.0 | −345 | −345 | −148 |
| Susie, basket | 57 (73) | 9 (16%) | −11.0 / −11.3 | −748 | −630 | −102 |
| Look-ahead bots, basket | 44 (44) | 0 | −13.0 | −572 | −572 | 0 |
| Susie, options | 162 (1,565) | 2 (1%) | −1.4 / −0.5 | −2,270 | −221 | −1 |
| Other bots, options | 1,818 (7,031) | 111 (6%) | +0.7 / +0.1 | +5,256 | +1,142 | +14 |
| Every fill of the day | | | | +129 | −960 | −371 |

- **Marco's worry is real in the basket and small in money.** Attis and Thomas did take the same one-lot basket quote back to back (30% and 34% of their basket fills), and a repeat cost more than a first hit (13.7 against 7.6 a lot for Attis). The three players' repeats cost 580 on the day; all their basket hits cost 1.7 thousand. One lot per hit is what keeps it small.
- **Susie's option trades were not repeats of one quote.** She took 29 different contracts, so a refill delay on one quote would not have stopped her. What made that expensive was ten lots a quote and the 500 ticks after (section 12c: −6.0 a lot at 500 ticks, −16.3 at the close); at one lot the first 100 ticks cost 221.
- **On a player day the one-lot quotes do not pay for themselves** (−960 at one lot each), where on bot days they earn about 18 thousand. They are a cost of listening there, as section 8 said.

### 16b result: refill at once; every wait and every cooldown fails the rule

`results/refill-summary.csv`, `refill-by-day.csv`. Paper, per day, on top of section 15's handling.

| Variant | Days 22–29 | Days 30–36 | Days above R0 | Trusted fills heard a day | Fills skipped while the quote was pulled |
|---|---|---|---|---|---|
| R0 refill at once | 80,178 | 58,705 | | 211 | 0 |
| R1 wait 1 tick | 82,872 | 56,350 | 8 | 200 | 460 |
| R5 wait 5 ticks | 61,111 | 54,763 | 2 | 169 | 1,761 |
| R20 wait 20 ticks | 50,679 | 47,756 | 0 | 116 | 4,086 |
| C20 wait 20 after the same name hits twice | 73,447 | 57,760 | 3 | 186 | 1,085 |
| C100 wait 100 after the same name hits twice | 63,714 | 48,982 | 3 | 132 | 3,283 |
| T20 wait 20 after a trusted name | 79,481 | 61,434 | 8 | 203 | 207 |
| T200 wait 200 after a trusted name | 68,707 | 60,192 | 6 | 168 | 1,541 |

No variant is better on both blocks. One tick of waiting and a 20-tick pause after a trusted hit are indistinguishable from refilling at once; everything longer loses, because a pulled quote hears nothing and the takers it misses are mostly the ones who pay. A cooldown after the same name hits twice is aimed at the wrong crowd on these days: 97% of those repeats are uninformed bots.

### 16c result: a band around the target passes on every day

| Variant | Days 22–29 | Days 30–36 | Days above R0 | Trusted fills heard | Lots handed back a day |
|---|---|---|---|---|---|
| R0 pinned at one short | 80,178 | 58,705 | | 211 | 3,056 |
| B1 one short, 2 lots of slack | 86,431 | 65,280 | 15 of 15 | 211 | 1,775 |
| B1w one short, 4 lots of slack | 87,678 | 66,909 | 15 of 15 | 211 | 1,246 |
| **B2 target two short, hand back only at the full limit, 2 lots of slack** | **88,152** | **67,640** | 15 of 15 | 211 | 1,238 |

Letting the position drift a few lots under the target instead of pinning it saves most of the lots that crossed the spread, with the same hearing: +8.0 and +8.9 thousand a day for B2, on all 15 days. These totals include what the one-lot quotes earn from uninformed takers, about 18 to 25 thousand a day at the saved run's quote prices (about one tick inside the bots' quotes). **That part is bot-day income and should not be expected on a live day** (16a). The follow part alone is what section 5 estimates.

**What section 16 changes in the design.**

1. A taken quote is replaced on the next tick. No waiting, no cooldown.
2. What limits the damage from a name that keeps taking a quote is the size: one lot per tick per quote. On Day 37 that would have been about a thousand for the whole day against every taker.
3. The follow orders aim two lots short of the limit; a lot is handed back only when a taker fills us to the full limit; a lot an ear sold is bought back only when the position is more than two lots under the target.
4. Not testable on these days: a player who takes the quote on purpose to move us. The exposure per false signal is one lot plus the cost of following a name that has not earned trust, and an untrusted name does not move us at all.

## 17. Where should the one-lot quotes sit to be taken by B45?

Marco, December 7 about 6:38 PM ET. **This section is description, written together with its results; nothing in it is a test, and no rule was tuned.** `scripts/sentinels.py`; every saved official run of days 22–36; tables `results/sentinel-distance.csv`, `sentinel-runs.csv`, `sentinel-sweep.csv`, `sentinel-lead.csv`. The saved runs do not record how long a quote sat at each distance, so fills by distance are read as a ratio to the plain takers (B07, B13, B21, B38 in spot; B66, B67 in futures), whose own rate by distance the [day-36 probe](../order-flow/README.md) measured: flat at about 0.45 to 0.5 lots a tick inside 1.5 of fair value in the crops, half that at 2.0, almost nothing at 2.75.

**B45 is not choosy about the price, inside about 1.75 of the mid.**

| Distance of our quote from the bots' mid, crops | under 0.75 | 0.75–1.25 | 1.25–1.75 | 1.75–2.25 | 2.25–2.75 | 2.75 and over |
|---|---|---|---|---|---|---|
| B45 fills per 100 plain-taker fills | 2.8 | 2.7 | 3.0 | 3.3 | 4.1 | 6.2 |
| B16 | 2.5 | 3.3 | 3.5 | 3.7 | 4.3 | 5.9 |
| B45's move after 200 ticks, when hit there | +6.8 | +6.4 | +5.5 | +6.6 | +5.9 | +6.6 |

Inside 1.75 B45 arrives in a fixed proportion to the plain takers, and their rate is flat there, so a quote nearer the mid is not hit by B45 more often. Further out the plain takers fall away faster than B45 does. The signal is as good at every distance. In the futures B47 shows the same pattern (1.5 to 2.0 per 100 out to 2.75, 2.7 beyond).

**Too wide does lose it.** The same seven days were run at two widths:

| Saved run | Crop quotes, distance from the mid (10th to 90th percentile of fills) | B45 fills a day | B16 | B04 | B29 | Plain takers |
|---|---|---|---|---|---|---|
| edge-study/center | 1.00 to 2.50 | 125 | 141 | 156 | 129 | 3,730 |
| edge-study/width | 1.50 to 3.00 | 81 | 73 | 74 | 55 | 1,782 |

Half a point wider costs a third of B45's fills and half of everyone else's. The longer a bot's look-ahead, the less it minds the distance.

**B45 and B47 sweep past the best price.** Their orders also exist in the recorded bot-only tape at the same tick (95% of B45's fills have such a print):

| | B45 | B47 | B16 | B04 | B29 | Plain takers |
|---|---|---|---|---|---|---|
| Print went beyond the bots' best price | 38% | 59% | 23% | 8% | 3% | 8% |
| Print larger than the size shown at the best price | 40% | 60% | 25% | 10% | 5% | 9% |

So B45 does not take only the best quote: four times in ten its order is bigger than the front of the book and walks on. A sweep is not a stronger signal for B45 (+6.5 against +6.3), and is for B47 (+13.6 against +8.8 at 1,000 ticks). Almost all the fills in the saved runs were on quotes exactly one tick inside the bots' quote (10th to 90th percentile of the gap: 1 to 1), and 6% were on quotes no better than the bots' own, which is a sweep reaching us.

**What this says for bot days.** The best place is the widest that still hears everything: one tick inside the bots' quote, about 1.8 from the mid in the crops, 2.2 in the futures and 5 in the basket. Tighter gives away edge on some 9,000 uninformed fills a day and hears no more; wider hears less.

**A live day is a different problem, and bot days cannot measure it.** Other players quote inside that. On Day 37, of the crop lots that traded inside the bots' spread, 46% traded within 0.75 of the mid and 76% within 1.25 (`results/day37-inside-prints.csv`). Flow v5's crop quotes sat about 2 out and were taken by B45 13 times, against about 125 on a bot day; its one-lot basket quote was taken 14 times, against 16. Proposed, untested: a **front** quote of one lot, one tick better than the best price showing on that side whoever it belongs to, never closer to the mid than a small floor; and a **back** quote of one lot, one tick inside the bots, which is where a sweep lands after it has cleared the tighter quotes. Day 38's fills, by the distance of the quote that was hit, are the first measurement of this.

## 18. The build: `harvest_listen_v1.py`

Marco asked for the build on December 7 at 6:44 PM Eastern ("can you hammer in the code?"). This section was written before the trader file existed, with one exception stated below. Nothing here is a submission; flow v5 stays the live entry until Marco asks otherwise.

### What is built

One new file, `strategies/forward-test/harvest_listen_v1.py`. It reads the three crops, the basket and every future (19 books; no options) and does four things each tick.

- **Listen.** One lot rests on each side of every product, one tick inside the bots' quote (section 17), refilled the tick after it is taken (section 16b).
- **Tally.** A fill from a trusted bot on a crop or basket quote adds its weight to that bot's fading tally, plus when the bot bought from us and minus when it sold: B45 and B16 at 1, B04 and B29 at one third, each with its own half-life (200, 100, 50 and 20 ticks; section 3). B47's fills on a crop's futures feed a separate tally with a half-life of 1,000 ticks. A crop's confidence is the sum of its spot tallies; the basket's is its own tallies plus half of the three crops'; a crop's futures use the B47 tally (rule v0's structure, section 5).
- **Follow.** Confidence at or beyond 0.5 either way sets the side. The position goes to two lots short of the limit on that side by taking the bots' best quote, never more than the size shown, and stays until the confidence passes 0.5 the other way (section 14b). **Corrected after check H1, see the results below:** takes are sent only while the confidence is at or beyond 0.5; inside it the position held is kept and nothing more is taken. No top-up while within two lots of the aim; one lot is handed back only at the full limit (section 16c, variant B2). The future expiring today is listened to and not traded.
- **Score the players.** A name that is not a bot code is scored on its fills against our resting quotes only: the move its way after 100 ticks (500 for futures) in half-spreads, counted by episode (fills less than one horizon apart share one outcome; section 14a). It is followed once it has at least 10 episodes, at least 5 of them today, an episode score of 3 or more and a mean lead of one half-spread or more, and dropped below a score of 2 or a mean of 0.5 (the thresholds of section 11). Susie, Thomas and Attis start with their Day 37 basket episodes as a prior, which leaves them just under the line. A followed player's fill adds 0.4 to a separate tally that fades with a half-life of 100 ticks (500 for futures), so the position it causes is given back when that tally fades and the bots' side takes over again (section 12d). **Changed after review, see the results below:** the position goes back to where it stood before the player's tally took over. On bot days this part does nothing, because every counterparty is a bot code.

Two switches stay off: `FLIP` (the control) and `FRONT` (a tighter quote for live days, untested, section 17).

**Stated after its run:** the weights (B45 and B16 at 1, B04 and B29 at one third) were told to Marco at about 7 PM before any run with them. I ran them through section 13's paper engine before writing this section: 90,972 a day on days 22–29 and 70,365 on days 30–36, against 89,761 / 66,866 for W1, 87,264 / 70,420 for W4 and 81,843 / 61,231 for rule v0. That figure did not choose anything; it is recorded here because it was seen first.

Two choices are new in the build and rest on no test: a seeded player needs 5 episodes today before it can be followed, and a followed player's weight is 0.4 (its basket lead in half-spreads against B45's).

### Checks, in order

1. **H1, the file does what the paper rule says (local).** `scripts/replay_named.py` runs the real trader file on the recorded books, fills its marketable orders at the bots' displayed quotes, applies the exchange's limit rule (all of a product's orders refused when the buys or the sells could pass the limit), and delivers each fill of that day's saved official run as a taker arriving at our resting quote on that side, one lot per side, product and tick, when our price is at least as good. These are section 15b's assumptions. With the voices cut back to rule v0's (B45, B47) the trader's crops, basket and traded futures must come within **5%** of variant B2's paper figure on each block (88,152 on days 22–29, 67,640 on days 30–36), with no refused order and no error. This checks the code, not the idea. The build as specified is then reported the same way, and Day 37 is replayed once with that day's own named fills (in-sample for the three names; reported only).
2. **Review.** A second agent reads the same commit and reruns H1.
3. **Official backtests, section 9's rule, unchanged.** T1: days 30–36, mean at least 40,000 a day and positive on at least 6 of 7 (days 22–29 reported beside it). T2: at least 150 fills a day heard from B45 and B47 together. T3: with `FLIP = -1` it loses on each of days 31, 33 and 36. T4: at most 30 µs per call. T5, reported only: with no trusted names and every name scored from zero.
4. **B04 and B29, settled officially.** The same file with only B45 and B16 as spot voices (W4) is run on days 22–29. B04 and B29 stay unless that version's mean is higher there; days 30–36 are reported for both and decide nothing.

### Results

**Status when these results were written: built, reviewed and backtested, not submitted. Marco then chose to submit it for Day 38 (end of this section).** The trader is [`strategies/forward-test/harvest_listen_v1.py`](../../../strategies/forward-test/harvest_listen_v1.py) at revision 0b0028f (SHA-256 `81677f8f28742f0f933b72cbda0d6865162dff10565a471192dc7296b37e88b5`): 318 lines, 259 of them code, about 65 of those the player scorecard. It is not the 100 lines hoped for. It was first frozen at f28f519 and changed once, after the review. Tables: `results/listen-v1-local-by-day.csv` and `results/listen-v1-official.csv`.

**H1 failed at first, and why.** The first draft did what the Follow bullet above says: a side, once set, stayed set, and the trader went on taking toward the aim after the confidence had faded. With rule v0's voices it made 85,002 a day on days 22–29 and 63,397 on days 30–36 in the local replay, against variant B2's 88,152 and 67,640. That is 3.6% and 6.3% short, so **the check failed on days 30–36**. Changing the replay's assumptions one at a time (fills at the saved run's price, both quotes sent on a tick with a take, a bid allowed at the limit) did not close the gap. A tick-by-tick comparison did. Variant B2 takes only on ticks where the confidence is at or beyond 0.5 and otherwise keeps what it holds, so a tally that touches the threshold for a single tick (one crop fill puts exactly 0.5 into the basket's confidence for one tick) buys what is shown on that tick and stops. My wording in this section, and the draft, kept buying.

The trader was changed to the paper rule. The same check then gives 88,560 and 68,955, and 88,417 and 68,863 once the confidence is read only at a trusted fill and otherwise every fourth tick (`EVERY = 4`, added to save CPU): 0.3% and 1.8% from B2, with no refused order and no error. **H1 passes after one correction.** The correction came after a failed check and is recorded for that reason. It moved the code to the rule the check names, and the rule it left made less.

**Local replay of the final file** (`scripts/replay_named.py`; per day; crops, basket and traded futures at close marks; the one-lot fills in the expiring future add 559 and 416 a day):

| Version | Days 22–29 | Days 30–36 | Positive days | B45 + B47 heard a day |
|---|---:|---:|---:|---:|
| The build | 91,704 | 78,428 | 15 of 15 | 209 / 202 |
| Rule v0's voices, B45 and B47 (check H1) | 88,417 | 68,863 | 15 of 15 | 210 / 205 |
| Confidence read every tick (`EVERY = 1`) | 92,095 | 78,713 | 15 of 15 | 209 / 202 |
| B45 and B16 as the only spot voices | 91,829 | 79,071 | 15 of 15 | 209 / 203 |
| Flipped (`FLIP = -1`) | −145,414 | −131,536 | 0 of 15 | 209 / 205 |
| No trusted names, every name scored from zero | 7,069 | 9,313 | 13 of 15 | 212 / 208 |

No order was refused, no call raised an error and no order crossed another of ours in any of these runs. Reading the confidence every fourth tick costs about 350 a day.

**Review.** A second Claude agent (same model, separate context) reviewed revision f28f519 and found no blocking bug.

- *Rerun of the author's code:* every local figure reproduced exactly.
- *Independent calculation, with its own code and no repository imports:* P&L by day from the replay's fill logs and the raw price files, within 0.1 of the harness on all 15 days (`scripts/review3/indep.py`); and the takes variant B2 would make given what the trader heard and held, which equal the trader's takes on every product and tick when `EVERY = 1` (`scripts/review3/paperrule.py`).
- *Tests of the file:* 252,000 ticks of random books, positions, fills and names with the exchange's rules checked on each (`fuzz.py`): no exception, no order that could pass a limit, no self-cross, no take above the size shown. A synthetic player who sells before each fall is scored, followed and released as described, and the scorecard does nothing on bot days.
- *Read, not recalculated:* the replay harness, which it judged fair and not flattering.

It raised two things, both fixed in 0b0028f:

1. A trusted bot's fill was counted wherever it happened. Had one of our own takes ever traded against a trusted bot, the trader would have read its own order as a signal. In the official runs every fill of two or more lots, which can only be a take of ours, was against one of the bots' market makers (over the 15 days of the build B02, B03, B09 and B11 account for 53,660 fills, B02 and B03 for all but 497), so it has not happened, but nothing prevented it. Now a fill counts only when its price is strictly inside the previous tick's best bid and ask, where our resting quotes are and our takes are not.
2. When a followed player's tally faded, the group went back to the bots' last side. That could open a position the bots had not asked for, and the side could alternate from tick to tick. Now each position of the group is remembered when the player's tally takes over and restored when it fades.

The reviewer did not read the fixed file. I reran its fuzz on it (clean) and adapted its two player scripts (`scripts/review3/zed.py`, `led.py`): a followed player's short is taken and the position returns to where it stood. Neither fix can act on a bot day, and the reruns below confirm it.

Recorded as limits and not changed: a name's fills less than one horizon apart share an episode, so a name that trades futures more often than once in 500 ticks all day is one episode and can never reach the ten needed; a listing that appears or disappears during a day resets the tallies; the expiring future is quoted and its one-lot fills are held to expiry (−319 to +2,027 a day officially); the timestamps of the fills the exchange reports are not checked.

**Official backtests** (the exchange's own engine, bot-only, run from the signed-in browser on December 7 between 7:20 and 8:05 PM Eastern; 65 runs, none with an error or a rejected order):

| Day | Listen v1 | Crops | Basket | Futures | Expiring future | B45 + B47 heard | CPU, µs a call | B45 and B16 only | Flow v5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 22 | 90,757 | 12,157 | 14,816 | 63,930 | −167 | 230 | 33.7 | 86,554 | 92,806 |
| 23 | 250,309 | 38,901 | 41,495 | 169,390 | 568 | 236 | 34.9 | 243,013 | 168,184 |
| 24 | 103,743 | 32,099 | 39,044 | 32,522 | 79 | 257 | 33.3 | 102,858 | 98,481 |
| 25 | 143,515 | 23,209 | 26,045 | 93,642 | 627 | 298 | 34.5 | 144,578 | 105,240 |
| 26 | 74,176 | 38,620 | 16,644 | 17,158 | 1,740 | 249 | 31.8 | 68,474 | 106,933 |
| 27 | 83,777 | 41,142 | 20,826 | 21,448 | 307 | 218 | 33.4 | 88,314 | 108,873 |
| 28 | 76,321 | 17,118 | 18,190 | 38,958 | 2,027 | 255 | 33.7 | 69,958 | 101,724 |
| 29 | 27,468 | 14,911 | 13,524 | −2,257 | 1,308 | 254 | 32.2 | 19,881 | 91,991 |
| **22–29, a day** | **106,258** | 27,270 | 23,823 | 54,349 | 811 | 250 | 33.4 | 102,954 | 109,279 |
| 30 | 65,767 | 20,264 | 32,466 | 10,978 | 2,013 | 224 | 34.4 | 63,014 | 105,791 |
| 31 | 114,482 | 19,715 | 17,423 | 77,675 | −319 | 259 | 35.4 | 120,608 | 72,677 |
| 32 | 33,863 | 21,971 | 19,306 | −8,377 | 1,029 | 251 | 33.8 | 30,068 | 101,970 |
| 33 | 168,977 | 44,384 | 39,783 | 83,300 | 1,535 | 254 | 34.5 | 160,329 | 88,777 |
| 34 | 115,346 | 20,257 | 23,334 | 70,537 | 1,190 | 234 | 30.3 | 108,303 | 90,407 |
| 35 | 68,843 | 8,013 | 27,523 | 33,169 | 94 | 255 | 30.3 | 63,573 | 107,651 |
| 36 | 52,114 | 33,028 | 14,060 | 4,374 | 639 | 242 | 29.2 | 46,328 | 92,869 |
| **30–36, a day** | **88,485** | 23,947 | 24,842 | 38,808 | 883 | 246 | 32.6 | 84,603 | 94,306 |

The listen v1 columns are the fixed file (0b0028f). The first freeze was run on the same 15 days and, flipped, on days 31, 33 and 36: all 18 give the same P&L and the same list of fills as the fixed file, so the two revisions send the same orders on bot days.

- **T1 passes.** Days 30–36: 88,485 a day, positive on 7 of 7, against the 40,000 and 6 of 7 required.
- **T2 passes.** B45 and B47 were heard 224 to 259 times a day on days 30–36, against the 150 required.
- **T3 passes.** Flipped it loses 185,694 on day 31, 201,348 on day 33 and 94,896 on day 36.
- **T4 is missed.** 29.2 to 35.4 µs a call on days 30–36, mean 32.6 (the first freeze 30.4 to 36.0, mean 33.0), against the 30 allowed. Flow v5 measured 103 to 149 µs. The slowest single call in any run took 2.3 ms.
- **T5, reported only.** With no trusted names and every name scored from zero: 13,929 a day on days 30–36, positive on 7 of 7 (14,249 for the first freeze; the second fix changes this version because the bots are then released the way players are). A day's own evidence finds the informed names late, as section 11 found.
- **B04 and B29 stay.** With B45 and B16 as the only spot voices the mean on days 22–29 is 102,954 against the build's 106,258, so by the rule written beforehand they stay; the build is ahead on 6 of those 8 days and on 6 of 7 on days 30–36 (84,603 against 88,485). In the local replay the two are level, so their contribution is small either way.

Against flow v5 over the 15 days: 1,469,459 against 1,534,376, or 97,964 a day against 102,292, ahead on 6 of 15 days. It is much less steady: 27 to 250 thousand a day against 73 to 168 thousand, the futures leg alone ranges from −8,377 to +169,390, and days 23 and 33 are 29% of its total (80,782 a day without them). The official totals are above the local replay's by 10 to 15 thousand a day, spread over crops, basket and futures and not alike in the two blocks (futures +6 thousand on days 22–29 and −1 thousand on days 30–36; on day 25 alone the futures leg is 93,642 officially and 36,894 locally). Two things differ. The official engine sends about 12,500 takers a day to the one-lot quotes where the saved runs supplied about 9,400, and on bot days each of those fills earns part of the spread (section 15b). And which of B47's trades reach our quotes differs, which matters because one of them can turn a crop's whole futures position for a thousand ticks. The local replay is a check of the code and a cautious guide to the total, not a day-by-day prediction.

**Day 37, replayed locally** (that day's books; the arrivals are flow v5's own live fills on its resting quotes; in-sample for the three seeded names; reported only): **+5,572** (crops −3,508, basket −3,110, traded futures +12,190) with 36 fills heard from the trusted bots. Flipped: −32,047. With followed players given no weight (`NEW_W = 0`): +5,239, so the scorecard added 333. Half the gap between the build and its flip, about 19 thousand, is what the direction earned; the trading itself cost about 13 thousand. Three reasons not to lean on this figure: the futures are valued at the day's last midpoints because the exchange's Day 37 marks are not in our files, which could move it by about 8,000 either way; the arrivals are what flow v5's quotes received, and this file quotes in other places; and a replay cannot show other players reaching the bots' quotes first or our own effect on prices. For scale, flow v5's real result that day was −11,232 (option quotes −21,552), and the mechanism note's replay of flow v6 on the same day gave +7,179 in a different harness that puts flow v5 at −15,022.

**What this shows and what it does not.** The file does what the paper rule says, and the exchange's own engine confirms the paper estimate on bot days: about 98 thousand a day, 96% of flow v5, from one-lot quotes and takes alone, with no option position and a third of the CPU. It does not show what a live day pays. The one piece of live evidence is a replay worth a few thousand either side of zero, with one trusted fill heard for every seven on a bot day. The Day 38 forward check of section 9 stands whichever entry runs.

**Decision and submission.** The choice was put to Marco on a decision card with three options: submit listen v1, submit flow v6 (flow v5 with the options guard), or keep flow v5. He chose "Submit listen v1 for Day 38" on December 7 at 8:11 PM Eastern. Claude submitted revision 0b0028f at 8:12 PM; the exchange's account record shows the submission for Day 38 stamped 8:12:31 PM, and the saved draft has the tested file's SHA-256 ([submission ledger](../../../submissions/README.md)). It runs on Tuesday, December 8 at noon Eastern and has never run with players present.

**Next action** (Claude): after that run, read the day's fills by counterparty: how many trusted fills its quotes heard, what the scorecard did, and the forward check of section 9. *Later that evening listen v1 with the jump rule of section 20 replaced this file as the Day 38 entry; it sends this file's orders unless B33 trades on our BROCCOLI quote, so the same reading applies.* *Done on December 8: [section 21](#21-day-38-the-first-live-day-of-listen-v1-with-the-jump-rule-45324-fifth-of-eight).*

## 19. Why BROCCOLI lost in the Day 37 bot-only backtest

Marco, December 7 at 8:16 PM Eastern, with the exchange's bot-only backtest of listen v1 on Day 37 in front of him: +31,504 in all, CARROT +15.3 thousand, POTATO +17.6 thousand, the basket +10.2 thousand, BROCCOLI −11.6 thousand. "What happened in broccoli?" **This section is a description after the fact, written with its results. Nothing in it is a test, nothing was tuned, and a second agent has not reviewed it.** That backtest replays Day 37's recorded book with the bots' orders and no players, so it is a sixteenth bot day and not the live day; the local replay of section 18 (+5,572) used the fills flow v5 really received and is a different thing. The run was repeated from the signed-in exchange page (same total, 16,185 fills, no errors) and split in the page from its own fills and the exchange's Day 37 prices. The bot-day comparisons are `scripts/jumps_b33.py` (tables `results/b47-lead-by-crop.csv`, `broccoli-jumps-by-day.csv`, `b33-before-jumps.csv`) and `scripts/by_crop.py` on the local replay's fill logs (`results/listen-v1-local-by-crop.csv`).

**The loss is in the five futures.** BROCCOLI spot ended at −305. The futures lost 11,269 between them (−1,586 to −2,720 each). A crop's futures follow one voice, B47.

| BROCCOLI on Day 37, bot-only | Direction held | One-lot quotes | Cost of takes | Total |
|---|---|---|---|---|
| Five futures | −13,393 | +5,217 on 2,216 lots | −3,235 on 948 lots | −11,411 (the exchange: −11,269) |
| Spot | +3,994 | +3,470 | −7,755 on 2,393 lots | −291 (the exchange: −305) |

**B47 was wrong in BROCCOLI that day, and we were not late.** It traded on our BROCCOLI futures quotes 37 times, 19 buys and 18 sells. The split values positions at midpoints, which is why its totals differ slightly from the exchange's. The futures' move B47's way after each trade:

| B47's trades on a crop's futures: move its way | after 200 ticks | 500 | 1,000 | 2,000 | Right at 1,000 |
|---|---|---|---|---|---|
| BROCCOLI, Day 37 bot-only (34 trades with 1,000 ticks left) | +1.9 | −0.3 | **−1.1** | −9.7 | 41% |
| BROCCOLI, bot days 22–36 (355) | +4.5 | +6.7 | **+10.4** | +13.2 | 61% |
| CARROT, same Day 37 run (26) | | | +6.4 | | |
| POTATO, same Day 37 run (34) | | | +6.4 | | |
| CARROT, bot days (330) | +6.0 | +9.9 | +15.9 | +17.9 | 65% |
| POTATO, bot days (380) | +2.7 | +5.8 | +9.0 | +12.5 | 64% |

One trade's outcome has a standard deviation of 37 points, so 34 trades averaging −1 against an expected +10 is about 1.8 standard errors low. Two of the 15 bot days (27 and 30) also came in at −1, and BROCCOLI's range by day is −1 to +23. So this is a poor day of a kind seen twice in fifteen, not evidence that B47 has stopped leading. The futures side changed three times, each time on the tick after B47's trade:

| Ticks, by thousand | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Direction P&L, five futures | −31 | −1,589 | +952 | +57 | +975 | −4,574 | −1,090 | −2,854 | −1,924 | −3,315 |

It went short at tick 141, long at 2,628 and short again at 6,432. The long sat through an 80-point fall between ticks 5,000 and 6,000. The last short was held while the futures rose about 130 points and lost 8.1 thousand from tick 7,000 on; after tick 6,961 B47 traded only five more times, alternating, so nothing turned it.

**Jumps did most of the damage, and B47 does not see them.** BROCCOLI is the one crop whose price moves in single-tick jumps of 13 to 40 points (1 to 12 a day on bot days, 111 in 15 days; the other crops have none). Day 37 had ten: seven up and three down, adding up to +137 against a day's move of +67 in spot and +114 to +160 in the futures. The futures position was on the wrong side of seven of the ten and lost 6,105 on those ten ticks alone; spot gained about 3,090 on them. On bot days, of B47's +10.4 only +0.8 comes on jump ticks (standard deviation 23 per trade) and +9.6 from the rest, so B47 knows the drift between jumps and nothing about the jumps. On Day 37 the split was +0.7 and −1.8.

**One bot does see them: B33.** In that run B33 traded on our one-lot BROCCOLI quote 16 times and on the basket quote 17 times, always one or two ticks before a jump and in its direction, and it did so before every one of the ten jumps; before nine of them its first trade left one tick to act. On bot days 22–36 (one saved run a day) all 159 of its BROCCOLI trades were followed by a jump its way, 77 on the next tick and 82 on the one after; 104 of the 111 jumps had such a trade in the three ticks before, and 82 had one two ticks before. It trades nothing but BROCCOLI spot and the basket. Listen v1 ignores B33, as it ignores every unlisted bot, and resting one lot in front of it costs about one jump per trade. On the live Day 37, B33 reached flow v5's quotes four times.

**Spot was flat for a different reason.** Its voices led as usual (B45 +6.9 after 200 ticks and right 67% of the time, B16 +3.1, B04 +2.2, B29 +1.8), and the direction earned +3,994. But the side changed 31 times and each change crosses the spread on up to 76 lots: takes cost 7,755. CARROT and POTATO spot paid the same kind of bill (11,377 and 10,186) against directions worth 12,508 and 13,463.

**Against bot days.** In the local replay of days 22–36 BROCCOLI's futures made 6,595 a day and lost on one day of fifteen (−2,761 on day 27, one of the two days B47's lead was −1). BROCCOLI is the smallest of the three crops for this trader (limits of 40 and 15 against 80 and 30, 100 and 40): CARROT's futures made 22,236 a day and POTATO's 13,587.

**What this shows and what it does not.** The loss is B47 leading the wrong way through an unusually one-sided set of jumps, on the crop where its lead is smallest and noisiest. Nothing in it says the rule is broken, and nothing in it is a reason to change B47's weight on one day's evidence. It does show a second source of information that the trader hears and throws away: B33. Section 20 tests a rule for it.

## 20. A jump rule for B33: the test, written before the rule exists

Marco, December 7 at 8:26 PM Eastern: "Yes, test that as well." This section was committed before the rule was coded and before any profit of it was computed on any day. Research only: listen v1 (0b0028f) stays the Day 38 entry unless Marco asks otherwise, and the submitted file is not touched.

**Hypothesis.** B33 knows a BROCCOLI jump two ticks ahead and trades on any quote that will be stale after it. When it trades on our one-lot BROCCOLI quote and the price has not yet jumped, the jump comes on the next tick, and for that one tick the bots still quote the old price in BROCCOLI spot, in its futures and in the basket, all of which move by the whole jump.

**What the design days say** (days 22–29, one saved run a day, 59 jumps; these numbers set the rule's constants and nothing else was looked at). A jump moved spot by 25.4 on average and never less than 14.5; the basket by 25.0 (least 10.0); the futures by 25.3, in the same tick as spot. On the tick before, the bots' best quote showed 8 lots in spot (least 4) and the second level 18; the basket 6 and 12.5; each future 8 and 17.5. The spread was 6.5 in spot, 12 in the basket and 6.7 in the futures, so the second level is about 7 points from the mid, under half the smallest jump. After a jump the price gave back 0.5 in 5 ticks, 0.9 in 20 and 4.6 in 100 (standard deviation 11.7), so most of a jump stays. All 87 of B33's BROCCOLI trades were followed by a jump its way, 43 on the next tick and 44 on the one after; 44 of the 59 jumps had a trade two ticks before. B33's basket trades are not as clean: 28 of 97 came with no BROCCOLI jump (the basket alone then moved about 15 its way over two ticks), so the basket is not used as a trigger.

**The rule**, added to a copy of listen v1 in a separate file; everything else is 0b0028f unchanged.

1. *Trigger.* Last tick's fills include B33 on our resting BROCCOLI spot quote (the same resting-quote check as for every other name). Up if it bought from us, down if it sold to us.
2. *Not yet shown.* If BROCCOLI's midpoint has already moved 8 points or more that way since the previous tick, the jump has shown and nothing is done.
3. *Take.* Otherwise, on that one tick, in BROCCOLI spot, in each BROCCOLI future not expiring today and in the basket: one order that way, priced at the bots' second-best quote, for the size those two levels show and no more than brings the position to one lot short of its limit. In those products the one-lot quote on the side the jump will run over is not sent on that tick.
4. *After.* Nothing new. Where the follow rule has a side, its band already takes the position back toward its aim through the bots' best quote. Where it is only keeping what it holds, the position returns to where it stood before the jump trade, by the mechanism listen v1 already uses when a followed player's tally fades.

Fixed before any run: B33 on BROCCOLI spot as the only trigger, 8 points, two levels, those products, one lot short of the limit. One sensitivity is reported and not chosen from: best level only.

**Comparison.** Listen v1 (0b0028f) in the exchange's bot-only backtests of the same days; its numbers are those already in `results/listen-v1-official.csv`. The local replay is used to check the file and is reported, and does not decide anything.

**Days.** 22–29 are the design days. 30–36 are the test days: no profit of this rule has been computed on them, but section 19's count of B33's trades before jumps used all 15 days, so the pattern itself is not new there. Day 37's bot-only backtest is the run in which the loss was noticed, so it is a consistency check and not independent evidence.

**Pass rule.**

- **J1, profit.** On days 30–36 the rule's total less listen v1's is at least +3,000 a day on average and positive on at least 6 of the 7 days.
- **J2, where.** At least 80% of that gain is in BROCCOLI spot, BROCCOLI futures and the basket, and CARROT's and POTATO's products together change by less than 1,000 a day.
- **J3, the trigger.** Of the ticks on which the rule fires on days 30–36, at least 90% are followed by a jump of 8 points or more its way on the next tick.
- **J4, cost.** No errors and no refused orders; CPU within 2 µs a call of listen v1's on the same days.
- **J5, Day 37 bot-only, reported.** The total against listen v1's 31,504 and BROCCOLI's products against −11,574.

Also reported: the same figures on days 22–29, firings and lots taken a day, and the gain per firing. If J1 to J4 pass the rule becomes a forward-test variant, a second agent reviews the file at its commit, and the choice of entry goes to Marco; if J1 fails it is recorded as a null result.

**What bot days cannot show.** Whether we hear B33 when players are present. B33 trades on the best quote there is, and on Day 37 players' quotes sat inside ours: B33 reached flow v5 four times live, against 16 times for listen v1 in the bot-only backtest of the same day. Other players are named B33 on their own fills too and may take the same quotes on the same tick. Day 38 measures this with no change to the entry, because listen v1's fills name B33 even though it ignores it. Written now: count the BROCCOLI jumps on Day 38 and how many were announced on our quote two ticks before; under a third and the rule is bot-day money only.

### 20 result: the rule passes J1 to J4 in the exchange's backtests

**The exchange's own backtests** were run from the signed-in page on December 7 between 8:50 and 9:15 PM Eastern, once the computer could be reached: the tested revision 9150e94 (the page's copy was built from the submitted bytes and checked against the file's SHA-256) on days 22–36 and on Day 37, the same with `JUMP_LEVELS = 1`, and listen v1 again on days 22–36 so that both arms have the exchange's P&L by product. Those 15 listen v1 reruns returned the earlier P&L and the earlier list of fills on every day. `scripts/jump_official.py`; `results/jump-official.csv` (the exchange's figures), `jump-official-b33.csv`, `jump-official-firings.csv` (read in the page from each run's fills) and `jump-official-by-day.csv`. None of these runs touched the saved draft or the Day 38 submission, which the page still showed as listen v1 afterwards.

| Day | Listen v1 | With the jump rule | Difference | of which BROCCOLI spot | BROCCOLI futures | basket | Best level only | Jumps | Firings | Followed by a jump | Lots filled of ordered |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 90,757 | 97,192 | +6,435 | +812 | +5,057 | +566 | +2,594 | 9 | 3 | 3 | 316 of 316 |
| 23 | 250,309 | 260,253 | +9,944 | +696 | +8,525 | +722 | +4,939 | 11 | 11 | 11 | 804 of 804 |
| 24 | 103,743 | 109,280 | +5,537 | +263 | +5,098 | +176 | +2,747 | 6 | 5 | 5 | 278 of 278 |
| 25 | 143,515 | 150,235 | +6,720 | +1,302 | +4,791 | +627 | +3,541 | 9 | 8 | 8 | 426 of 426 |
| 26 | 74,176 | 74,586 | +410 | +137 | +182 | +91 | +410 | 2 | 2 | 2 | 16 of 16 |
| 27 | 83,777 | 85,492 | +1,715 | −19 | +1,666 | +68 | +882 | 4 | 1 | 1 | 125 of 125 |
| 28 | 76,321 | 81,078 | +4,757 | +632 | +3,843 | +281 | +2,660 | 6 | 5 | 5 | 358 of 358 |
| 29 | 27,468 | 39,117 | +11,649 | +1,862 | +8,950 | +836 | +5,619 | 12 | 9 | 9 | 742 of 742 |
| **22–29, a day** | 106,258 | 112,154 | **+5,896** | +711 | +4,764 | +421 | +2,924 | 59 in all | 44 | 44 | 3,065 of 3,065 |
| 30 | 65,767 | 68,498 | +2,731 | +138 | +2,505 | +88 | +1,122 | 1 | 1 | 1 | 121 of 121 |
| 31 | 114,482 | 124,289 | +9,807 | +1,189 | +7,355 | +1,262 | +5,004 | 11 | 10 | 10 | 562 of 562 |
| 32 | 33,863 | 43,352 | +9,489 | +1,536 | +7,116 | +836 | +4,444 | 10 | 6 | 6 | 393 of 393 |
| 33 | 168,977 | 172,461 | +3,484 | +621 | +2,479 | +384 | +2,142 | 7 | 5 | 5 | 193 of 193 |
| 34 | 115,346 | 123,691 | +8,344 | +330 | +7,764 | +250 | +3,691 | 8 | 6 | 6 | 366 of 366 |
| 35 | 68,843 | 73,469 | +4,626 | +1,163 | +3,387 | +75 | +2,829 | 8 | 7 | 7 | 232 of 232 |
| 36 | 52,114 | 58,200 | +6,086 | +850 | +3,719 | +1,517 | +2,736 | 7 | 3 | 3 | 222 of 222 |
| **30–36, a day** | 88,485 | 94,851 | **+6,367** | +832 | +4,904 | +630 | +3,138 | 52 in all | 38 | 38 | 2,089 of 2,089 |

- **J1 passes.** Days 30–36: +6,367 a day against the +3,000 required, ahead on 7 of 7 (least +2,731 on day 30, which had one jump). Days 22–29: +5,896 a day, ahead on 8 of 8.
- **J2 passes.** All of the gain is in BROCCOLI spot, BROCCOLI futures and the basket. CARROT's and POTATO's products end every day with exactly listen v1's P&L.
- **J3 passes.** The rule fired 38 times on days 30–36 and 44 times on days 22–29, and all 82 firings were followed by a jump its way on the next tick. It fired before 82 of the 111 jumps; on 21 other occasions B33's fill arrived with the jump already showing and nothing was done. As the reviewer says below, this check could hardly have failed, because section 19 had already counted B33's trades on all 15 days.
- **J4 passes on the count that was written down, and the measurement is too coarse to say more.** No errors and no refused orders in 46 runs. CPU a call on days 30–36 measured 33.1 µs for the variant against 31.4 for listen v1's reruns: +1.7, inside the 2 allowed. But on days 22–29 the same comparison gave +3.3, and those two sets of runs were made ten minutes apart. So the two files were then run alternately on days 25, 30, 33 and 36, twice each (`results/jump-official-cpu.csv`): 33.8 against 33.5, a difference of 0.3, while one file on one day came out up to 3.9 apart between its two runs. The rule has no measurable CPU cost, and the exchange's CPU figure is good to about 2 µs.
- **J5, Day 37 bot-only, reported.** 46,573 against listen v1's 31,504, so +15,069. BROCCOLI's products made +2,205 where they had lost 11,574; CARROT and POTATO are unchanged. Nine firings before nine of the ten jumps, all nine right. This is the run in which the loss was noticed, so it confirms the arithmetic and is not independent evidence.

**The exchange fills both levels.** The one thing a local replay cannot show is whether the two levels the bots display are really ours on the tick B33 is also trading. They were: across the 91 firings of the 16 runs, every lot ordered was filled (6,053 of 6,053; no order came back short). A firing took about 7 lots of spot, 42 to 55 of futures and 6 or 7 baskets, worth about 1,300 to the next tick's midpoint, or 7,100 a day; handing them back afterwards cost about 1,000 a day of that. Taking only the best level makes half as much (+2,924 and +3,138 a day), as the local replay said.

Over the 15 bot days listen v1 with the rule makes 1,561,193, against 1,469,459 without it and flow v5's 1,534,376: 104,080 a day against 97,964 and 102,292.

**Review** (a second Claude agent, same model, separate context, on 9150e94; scripts in `scripts/review4/`). It read the diff and formed its view before reading the results. *Its own tests:* 11,664 firing-tick states (every position, both directions, one to three levels, every side) with no limit breach and no order crossing our own; a closed loop of 18,000 bot-day ticks in which a position the rule moved always came back and was released, CARROT's and POTATO's sides never differed from listen v1's, and a heard bot always took the side back; with the rule off, order for order listen v1 over 20,000 random ticks, and again with the rule on and no B33. *Independent calculation* from the raw price files: with the saved runs' B33 fills as triggers, 42 firings on days 22–29 and 34 on days 30–36, every one followed by a jump, and an upper bound, if room were no constraint, of 2,781 and 3,836 a firing (the exchange realised about a third to a half of it). *Rerun of the author's code:* the local replay reproduced on every day. **No fault found.** What it wants known: (1) the return stops within two lots of where the position stood, so up to two lots a product stay; (2) on the firing tick and the one to three ticks of the return one of the two one-lot quotes is not resting, and a trusted bot's trade on that side is not heard then; (3) when a player is being followed the variant's sides in CARROT and POTATO can come to differ from listen v1's. The author traced this in the reviewer's own simulation: the two arms had first received different player fills hundreds of ticks earlier (a quote was not resting during a return), and players are scored on what they are seen to do, so this is the scorecard reading different evidence and not a state fault. It does mean that on a live day the variant is not listen v1 plus an independent extra. (4) The reviewer's two points on the design: days 30–36 were not untouched for the pattern, only for the profit, so J1 and J3 confirm an arithmetic that section 19 had made foreseeable; and the comparator should be rerun alongside, which the 15 reruns above do. It did not check the exchange runs, the CPU figures or Day 37.

**A correction to the local replay's description.** The replay's arrivals come from the saved runs `follow.py` uses (issue 6 "center" and edge-study "center"), not from the runs with the most fills that sections 19 and 20 took their counts from. The reviewer found this; it explains why its count of firings (42 and 34) and the replay's (42 and 36) differ by two.

**What this shows and what it does not.** On bot days the rule is worth about 6 thousand a day on top of listen v1, on every day, with no firing that lost and nothing changed outside BROCCOLI and the basket. It shows nothing about a day with players. The rule can only fire when B33 trades on *our* quote, and on the live Day 37 B33 reached our BROCCOLI quote once in ten jumps, because players' quotes sat inside ours. On such a day two price levels may also be a few one-lot quotes of other players and not the bots' 26 lots. When it does not fire it sends listen v1's orders. A false firing was never seen in some 270 of B33's BROCCOLI trades (the saved runs' and these runs', on the same 16 days); it would cost the spread on the lots taken and handed back, some 500 to 750.

**Status and decision.** By the rule written beforehand the variant is a forward test, reviewed at its commit, and the choice of entry is Marco's. It was put to him on a decision card with two options, submit the jump-rule version (recommended, with the caution above that it may rarely fire on a live day) or keep listen v1. He chose "Submit the jump-rule version" on December 7 at 10:58 PM Eastern. Claude submitted revision 9150e94 at 10:59 PM; the exchange's account record shows the submission for Day 38 stamped 10:59:05 PM, and the saved draft has the tested file's SHA-256 ([submission ledger](../../../submissions/README.md)). Listen v1 (0b0028f) was the entry from 8:12 PM until then and did not run. The Day 38 reading stands whichever file runs: count that day's BROCCOLI jumps and how many B33 announced on our quote two ticks before. *Day 38 result: six jumps, B33 on our BROCCOLI quote before four of them and two ticks ahead on two; the rule fired twice, both right, about +2,200 ([section 21](#the-jump-rule)).*

### 20, before the exchange runs: the file and its local replay

**The file.** `strategies/forward-test/harvest_listen_v1_jump.py`, revision 9150e94, SHA-256 `f5ffac6d…2e63a0`: listen v1 (0b0028f) with 57 more lines; three of listen v1's lines are changed, two of them in the description at the top and one so that a position the rule moved is taken back. The submitted file is untouched. Checks before any exchange run: with `JUMP_BOT = None` its local replay of days 22–36 equals listen v1's in every column; the reviewer's fuzz (`scripts/review3/fuzz.py`, now with B33 among the names and sweeps allowed) ran 252,000 ticks in seven configurations with no error, no limit breach and no order crossing our own. The fuzz's first run found the rule sending an order into a one-sided book; the rule now leaves a missing, one-sided or crossed book alone, as the rest of the file does, and that fix is in the tested revision.

**Local replay, days 22–36** (`scripts/replay_named.py`, the harness of section 18; `results/jump-local-by-day.csv`, firings from `scripts/jump_check.py` in `results/jump-local-firings.csv`). The arrivals are the saved runs' fills (the runs `follow.py` uses), so B33 reaches our quote when and where it reached theirs.

| Day | Listen v1 | With the jump rule | Difference | of which spot | basket | futures | Best level only | Jumps | Firings | Followed by a jump |
|---|---|---|---|---|---|---|---|---|---|---|
| 22 | 78,913 | 85,019 | +6,106 | +833 | +390 | +4,883 | +2,369 | 9 | 3 | 3 |
| 23 | 238,266 | 248,281 | +10,015 | +836 | +1,330 | +7,849 | +5,586 | 11 | 11 | 11 |
| 24 | 92,487 | 97,958 | +5,471 | +330 | +86 | +5,055 | +2,758 | 6 | 5 | 5 |
| 25 | 69,255 | 77,327 | +8,072 | +1,500 | +606 | +5,966 | +3,596 | 9 | 7 | 7 |
| 26 | 79,864 | 80,109 | +245 | +145 | +52 | +48 | +245 | 2 | 2 | 2 |
| 27 | 99,602 | 101,310 | +1,708 | +48 | +64 | +1,596 | +838 | 4 | 1 | 1 |
| 28 | 55,517 | 60,376 | +4,859 | +710 | +252 | +3,897 | +2,739 | 6 | 5 | 5 |
| 29 | 19,728 | 30,923 | +11,195 | +2,003 | +960 | +8,232 | +5,535 | 12 | 8 | 8 |
| **22–29, a day** | 91,704 | 97,663 | **+5,959** | +801 | +468 | +4,691 | +2,958 | 59 in all | 42 | 42 |
| 30 | 59,333 | 61,897 | +2,564 | +118 | −27 | +2,473 | +933 | 1 | 1 | 1 |
| 31 | 113,798 | 128,250 | +14,452 | +1,481 | +744 | +12,227 | +6,425 | 11 | 8 | 8 |
| 32 | 38,431 | 46,680 | +8,249 | +1,439 | +944 | +5,866 | +3,855 | 10 | 7 | 7 |
| 33 | 165,277 | 166,263 | +986 | +204 | +189 | +593 | +986 | 7 | 4 | 4 |
| 34 | 93,327 | 102,579 | +9,252 | +380 | +923 | +7,949 | +4,031 | 8 | 6 | 6 |
| 35 | 50,205 | 52,714 | +2,509 | +325 | −903 | +3,087 | +749 | 8 | 7 | 7 |
| 36 | 28,627 | 30,255 | +1,628 | +880 | +315 | +433 | +637 | 7 | 3 | 3 |
| **30–36, a day** | 78,428 | 84,091 | **+5,663** | +690 | +312 | +4,661 | +2,517 | 52 in all | 36 | 36 |

Ahead of listen v1 on 15 of 15 days. The rule fired 78 times, before 78 of the 111 jumps, and every firing was followed by a jump its way on the next tick. On the other occasions B33's fill arrived with the jump already showing (24 times) and the rule did nothing. A firing took about 8 lots of spot, 42 to 56 of futures and 6 or 7 baskets, worth about 1,350 to the next tick's midpoint, or 7,000 a day; handing the lots back costs about 1,200 a day of that. Taking only the best level makes half as much. Four fifths of the gain is in the futures, whose five contracts have the room.

**Day 37 in the local replay** (flow v5's live arrivals): identical to listen v1, +5,572. The rule never fired. On the live day B33 reached flow v5's quotes four times, three of them on the basket, and its one BROCCOLI trade (tick 8,007, two ticks before the jump at 8,009) was on a bid above where listen v1's one lot would have rested. That is one BROCCOLI trade heard for ten jumps, against 16 in the bot-only backtest of the same day.

## 21. Day 38, the first live day of listen v1 with the jump rule: +45,324, fifth of eight

**Kind of work:** a description of one live day, written after the fact at Marco's request ("Today's results are in. Check what worked and what failed"). It is not a test and nothing is fitted to it. Author: Claude (Fable 5.2), December 8, 2026. Entry: `harvest_listen_v1_jump.py`, revision 9150e94, as submitted. Data: Day 38's own files (our fills with names, the books, the result), read inside the signed-in exchange page with [`scripts/day38_page.js`](scripts/day38_page.js); the files are not in the repository and were not saved to disk. Not reviewed by a second agent.

### Result

The exchange's result is **+45,323.60, fifth of the eight entrants**, on 30,578 lots, with no rejected orders and one error (below). Day 37, with flow v5, was −11,232. The others: Attis +292,880, Susie +191,256, Frank +71,448, Thomas +67,740, Jerry −5, Arien −1,888, Buju −104,135 ([`results/day38-leaderboard.csv`](results/day38-leaderboard.csv)). Over all counted days Marco is sixth of thirteen at +34,092.

| Product group | Day 38, live | Same file, bot days 22–36, mean a day |
|---|---|---|
| CARROT futures | +28,619 | +23,680 |
| Basket | +22,899 | +24,817 |
| CARROT spot | +6,044 | +8,184 |
| BROCCOLI futures | +6,031 | +13,645 |
| BROCCOLI spot | −1,757 | +4,597 |
| POTATO futures | −2,986 | +15,445 |
| POTATO spot | −13,515 | +13,705 |
| Total | +45,324 | +104,080 |

CARROT and the basket came in at their bot-day level with players present. The shortfall against a bot day is POTATO (45 thousand of the 59) and BROCCOLI (14). POTATO spot was positive on all 15 bot days. Per product: [`results/day38-official-by-product.csv`](results/day38-official-by-product.csv).

### What the money was made of

Every fill is valued three ways: against the bots' midpoint at the fill, by the move of the position it joins, and at the last midpoint of the day (which gives 45,132 in total, 192 from the official figure). A *take* is an order of ours that crossed to the bots' quote; the rest are fills on our resting one-lot quotes. The trader's own state (tallies, sides, player cards) was rebuilt tick by tick from the day's fills and books; while a side had stood for 30 ticks, the real position was within 5 lots of the limit on that side on more than 99.9% of ticks in every group, so the rebuilt sides are the ones the trader held.

| | Lots | Result |
|---|---|---|
| Positions, while a side was set (confidence at or beyond 0.5) | | +113,833 |
| Positions, while only held after the confidence had faded | | −36,474 |
| Spread paid on takes | 16,461 | −56,517 |
| One-lot quotes hit by bots, at the fill | 5,897 | +12,503 |
| One-lot quotes hit by players, at the fill | 8,220 | +11,798 |
| Total at last midpoints | 30,578 | +45,143 |

By group ([`results/day38-by-group.csv`](results/day38-by-group.csv)): the position result while a side was set was positive in all seven groups, and the result while the position was only held was negative in six of seven (the basket, +535, is the exception). POTATO spot: +5,467 while set, −12,019 while held, and −10,191 of spread on 39 changes of side.

### What the quotes heard

Fills strictly inside the bots' quote, which is the trader's own test of "our resting quote": B45 79, B16 77, B04 95, B29 62 and, on futures, B47 58: 371 trusted fills, against 95 that flow v5's quotes received on Day 37. From B45 and B47 alone it heard 137, against 224 to 259 a day in the bot-only backtests (section 18). They still lead the price with players present ([`results/day38-leads.csv`](results/day38-leads.csv); the move in the bot's direction from the midpoint at the fill, in points):

| Name | Product | Fills | After 100 ticks | After 500 | After 1,000 | Right at 500 |
|---|---|---|---|---|---|---|
| B45 | CARROT | 29 | +4.2 | +16.3 | +13.5 | 86% |
| B45 | BROCCOLI | 17 | +7.4 | +4.6 | +3.2 | 75% |
| B45 | basket | 14 | +42.1 | +125.4 | +91.8 | 92% |
| B45 | POTATO | 19 | +3.2 | −5.7 | −6.1 | 50% |
| B16 | CARROT | 18 | +6.7 | +2.7 | −2.4 | 59% |
| B16 | POTATO | 27 | +4.7 | +0.5 | −2.1 | 38% |
| B16 | basket | 15 | +11.9 | +35.3 | +12.5 | 64% |
| B47 | CARROT futures | 20 | +7.0 | +20.0 | +31.8 | 85% |
| B47 | BROCCOLI futures | 25 | +6.2 | +12.2 | +5.5 | 59% |
| B47 | POTATO futures | 13 | +4.7 | +6.9 | +12.7 | 58% |

POTATO is where the voices failed on this day: B45's 19 fills there were followed by a move against it, and B16's and B04's lead was gone within 500 ticks. Nineteen fills is a small count, and this is one day.

### Players on the one-lot quotes

Players took 8,220 lots from the one-lot quotes: Thomas 2,916, Attis 1,920, Susie 1,531, Frank 1,522, Buju 279, Arien 52 ([`results/day38-by-counterparty.csv`](results/day38-by-counterparty.csv)). At the fill those lots were worth +11,798 to us (the half-spread); 500 ticks later they were worth −23,246, and at the close −29,498. The bots' 5,897 lots on the same quotes went from +12,503 at the fill to −1,606 after 500 ticks. On a bot day the one-lot quotes earn about 25 thousand; with players present they are a cost of about that size.

Every large player led the price after hitting our quote. Thomas's 992 fills on CARROT futures were followed by +7.3 points after 500 ticks (half-spread 2.9), his 455 on POTATO futures by +4.7, his 313 on BROCCOLI futures by +5.0; Attis's 807 on POTATO by +3.0 after 500 and +10.9 after 1,000; Susie's 638 on POTATO by +4.1 and +7.3.

### The scorecard

Rebuilt from the day's fills ([`results/day38-scorecard.csv`](results/day38-scorecard.csv)): Susie's basket fills were followed from tick 754 and Thomas's from tick 1,181, both to the close; Attis's basket card ended at z 2.57 and was not followed. No player was followed in crops or futures.

- **Following two players in the basket came to nothing.** While the basket's side was set by a followed player's tally (2,863 ticks) its position made +14,353 and its takes cost 14,647 of spread. On the other 7,137 ticks: +25,328 and 6,498.
- **The scoring cannot count a player who never pauses.** An episode closes only when a name goes a full horizon without a fill (500 ticks on futures, 100 elsewhere), and a name needs ten episodes. Thomas's 1,760 futures fills and Attis's 536 never left such a gap, so each ended the day with no closed episode and could not qualify, with mean leads of 2.3 and 2.1 half-spreads. Susie's 1,211 crop fills closed two episodes. This is a property of the rule as written, visible without any outcome data. Thomas's crop card reached z 2.92 against the 3.0 needed.

### The jump rule

BROCCOLI jumped six times ([`results/day38-jumps.csv`](results/day38-jumps.csv)). B33 traded on our BROCCOLI quote before four of them: two ticks before on two, which the rule can use, and one tick before on two, which is seen only as the jump shows. The rule fired twice and both jumps followed on the next tick. At tick 3,358 it sold 117 lots to the bots' first two levels one tick before a 22-point fall (+1,854 to the next midpoint, +2,170 after 50 ticks); at tick 9,555 it bought 9 lots, the positions being already near their limits, before a 38-point rise (+312). Both orders filled in full once the lots a player's better quote filled are counted (120 of 120 and 10 of 10, by the sizes the code would have sent against the books shown). B33's basket-only fills came before two other jumps and twice with no jump, as on bot days. So with players present B33 reached our quote in time before a third of the jumps, against one in ten for flow v5's quotes on Day 37.

### The timeout

The day's log has one line: at timestamp 925500 `Trader.run` took 1,293 ms against a limit of 400 ms and that tick's orders were ignored. No fill was lost that can be seen (there were fills on the ticks before and after). The cause is not known. The trader has no loop whose length depends on the day and took 33 µs a call in the exchange's backtests, so a pause of the exchange's machine is the likely cause, but nothing here proves it. The exchange reports no CPU figure for a live day.

### Section 9's forward check

Not run: it needs the day's files in the workspace (`follow.py` on Day 38's named fills). The live result speaks to the same question more directly: the positions made +113,833 while the trusted names' confidence was beyond the threshold.

### What this shows and what it does not

It shows that listening works with players present (371 trusted fills heard, and their lead intact in CARROT, BROCCOLI and the basket), that a trader with no option quotes and no fair-value model made +45 thousand on a day when the two best players made 190 to 290 thousand, and where the result fell short of a bot day. It is one day. By Marco's rule a live day is for testing, not for fitting, so the following are questions for other data, not changes:

1. **Hold or exit when the confidence fades.** On bot days holding beat every exit ([section 14b](#14b-result-holding-until-the-confidence-turns-makes-the-most-no-exit-made-the-days-steadier)). On Day 38 held positions lost 36 thousand. Day 37's replay is a second live day on which both can be run.
2. **Episodes for a player who never pauses.** A rule that closes an episode after a fixed span would let Thomas and Attis be scored. Whether following them pays after the spread is a separate question for Day 37's fills and any later day.
3. **POTATO.** One bad day in a product that never lost on bot days is not a pattern yet.
4. **What the ears cost.** The one-lot quotes are what hear the bots, and players took 23 thousand from them. Whether a narrower set of quotes hears as much is untested.

**Limits.** Marks are last midpoints, not the exchange's close marks (192 apart in total). The split between "side set" and "held" rests on the rebuilt state, checked against the real positions as described. Results by counterparty at the close include the day's drift after the fill. Counts for single bots in single products are small (13 to 29 fills). The page script is a port of the trader's listening logic to JavaScript; the port, not the Python file, produced the sides, and its agreement with the real positions is the check on it.

## 22. Exits: how long to hold after a signal (the test, written before any variant is run)

**Asked by Marco** on December 8 after the Day 38 reading: "we need to find an optimal exit strategy, because it seems like our signal is able to make us big money. We just need to exit in time and trade more frequently with the right signal", with fixed holding times, holding times that vary with the signal, and trading only on strong signals as the things to try. Author: Claude (Fable 5.2). Written and committed before the variant file exists or any variant is run.

**What is known going in.** On Day 38 positions made +113,833 while a side was set and −36,474 while only held after the confidence had faded ([section 21](#21-day-38-the-first-live-day-of-listen-v1-with-the-jump-rule-45324-fifth-of-eight)); getting into the positions cost 56,517 of spread, so an exit can win back at most the 36 thousand and every exit that is followed by a re-entry the same way pays the spread twice more. On bot days, on paper, holding until the confidence turns beat every exit: exit as the confidence fades made 23 to 33% less, a clock of two look-aheads 2 to 3% less and of five look-aheads the same as holding ([section 14b](#14b-result-holding-until-the-confidence-turns-makes-the-most-no-exit-made-the-days-steadier)); waiting for two voices to agree made about 15% less ([section 13](#13-result-weights-per-name-pass-waiting-for-agreement-and-scaling-in-both-make-less)). The idea comes from Day 38, so Day 38 cannot confirm it.

**Hypothesis.** With players present, a position held after its signal has faded earns nothing or loses, so taking it back to flat some time after the fade makes more than holding. On bot days the same exit costs little if the hold is long enough, because by then the bot's look-ahead has passed and the price has no drift left.

**Unit (comparator).** The live entry, `harvest_listen_v1_jump.py` at 9150e94: hold until the confidence turns.

**Variant file.** `strategies/forward-test/harvest_listen_v1_exit.py`: the unit plus switches that are off by default. With them off it must send the unit's orders (check: identical fills in the local replay on days 22–37). An exit takes the group's positions back to within two lots of zero, once, by taking the bots' quotes; the position is then left free until a new side is set. Positions a followed player or the jump rule caused keep their own "return home" rule.

- `OUT` (holding time that varies with the signal): exit once the group's confidence, having set a side, has faded to below `OUT` × the threshold. The tallies halve every half-life, so `OUT` = 1 exits as the side lapses and 1/2, 1/4, 1/8 hold one, two and three half-lives longer, and a side set by several fills or by a slower voice is held longer in ticks.
- `CLOCK` (fixed holding time): exit this many ticks after the confidence last stood at or beyond the threshold.
- `THR` (trade only on a strong signal): the confidence needed to set a side, 0.5 in the unit. At 1.2 a single fill of B45 or B16 no longer sets a side; at 1.9 it takes about two full-weight fills close together.

**The 27 variants, fixed now.** `THR` in {0.5, 1.2, 1.9}, each with nine exits: none, `OUT` in {1, 1/2, 1/4, 1/8}, `CLOCK` in {100, 300, 1,000, 3,000}.

**Instrument.** `scripts/replay_named.py`, the local replay of a real trader file on recorded books with named arrivals (section 18): bot days from the saved official runs' fills, Day 37 from that day's live fills on resting quotes, and Day 38 the same way once its files are in the workspace. The figure is `total` (spot, basket and futures).

**Days.** Design: bot days 22–29. Test: bot days 30–36. Live check: Day 37 and Day 38, used only as below.

**How the pick is made, on days 22–29 only.**

1. Among the eight exits at `THR` 0.5, keep those that make at least 97% of the unit's mean daily profit. The pick is the one of these with the least *stale exposure*: lots × ticks held in groups whose side is not set, summed over the day. If none keeps 97%, there is no pick and the answer on bot days is "hold".
2. A higher `THR` is carried forward only if, with any of its nine exits, it makes at least 97% of the unit. Otherwise it is reported and dropped.

**Pass marks for the pick.**

- X1 (cost on untouched bot days): at least 95% of the unit's mean on days 30–36 in the local replay.
- X2 (the same in the exchange's engine): at least 95% of the unit's mean on days 30–36 in official bot-only backtests, with no errors or refused orders and CPU within 2 µs. Needs the signed-in exchange tab.
- X3 (replay is fit to judge Day 38): the unit's Day 38 replay is within 10,000 of its real +45,324.
- X4 (live days): ahead of the unit by at least 10,000 on Day 38's replay, and not behind by more than 2,000 on Day 37's.

X4 on Day 38 is necessary and not sufficient, since that day suggested the idea; Day 37 has only 36 trusted fills. The first untouched live day would be Day 39.

**Also reported, not used to choose.** All 27 variants on Day 37 and Day 38, labelled as a description. And a noise check on the idea itself: the unit's position result while no side is set, by bot day (15 values), against Day 38's −36 thousand.

**Decision.** If the pick passes X1 to X4 it is a forward-test candidate and the choice of entry is Marco's; otherwise the entry stays as it is. Nothing is submitted without his request. A second agent reviews the variant file and the numbers at the tested commit.

### 22 result, part 1: the design days (written before the test days were run)

Variant file and driver at d2a2f23; with the switches off the variant's fill logs equal the entry's on days 22–37. All 27 variants on days 22–29 are in [`exits-live-design.csv`](results/exits-live-design.csv). The unit makes 97,663 a day, so the 97% line is 94,733.

- Step 1. Of the eight exits at `THR` 0.5 only `CLOCK` 3,000 keeps 97%, and it does so because it never sent a group flat on these eight days: it is the unit there. The exits that act make 59% (`OUT` 1), 84%, 93.5%, 95.4% (`OUT` 1/8), 85% (`CLOCK` 100), 94.2% and 96.4% (`CLOCK` 1,000). **The pick by the rule is `CLOCK` 3,000**; on bot days the answer is "hold".
- Step 2. `THR` 1.2 makes at most 89.9% of the unit (with `OUT` 1/8) and `THR` 1.9 at most 71.4%. Both are dropped.

Order of events: this part was written before any other day was run, but its commit was held up by the link check (the strategy index had no row for the variant yet), and the 27 Day 37 replays ran in between. Days 30–36 had not been run for any variant when it was committed.

### 22 result, part 2: over the 15 bot days no exit that acts beats holding, and a 1,000-tick clock is level with it

Tested with the variant file at d2a2f23 (unchanged since) and the driver as committed with this part. All 27 variants were run three times on days 22–37; the runs agree exactly except for 0.1 in a few rows (9 of 432 between the first two runs, 5 between the last two: the rounding of a sum that was first taken in no fixed order; the order is fixed now, and the published files are the third run). The headings and several sentences of this part were corrected after the review recorded at its end. One row per variant and day: [`exits-live-design.csv`](results/exits-live-design.csv), [`exits-live-test.csv`](results/exits-live-test.csv), [`exits-live-day37.csv`](results/exits-live-day37.csv); one row per variant: [`exits-live-summary.csv`](results/exits-live-summary.csv). Local replay, profit a day.

| Exit, at the entry's threshold of 0.5 | Days 22–29 | Days 30–36 | Share of holding | Ahead of holding on, of 15 days | Spread paid | Times sent flat | Day 37 replay |
|---|---:|---:|---:|---:|---:|---:|---:|
| **None: hold until the confidence turns (the entry)** | **97,663** | **84,091** | | | 49,634 | 0 | +5,572 |
| `OUT` 1: as the side lapses | 57,798 | 44,428 | 59% and 53% | 0 | 95,418 | 227 | +1,118 |
| `OUT` 1/2: one half-life later | 82,141 | 67,008 | 84% and 80% | 1 | 74,274 | 146 | +3,834 |
| `OUT` 1/4: two half-lives later | 91,331 | 77,009 | 93.5% and 91.6% | 3 | 68,046 | 119 | +9,346 |
| `OUT` 1/8: three half-lives later | 93,131 | 79,552 | 95.4% and 94.6% | 3 | 66,041 | 108 | +7,486 |
| `CLOCK` 100 | 83,408 | 72,401 | 85% and 86% | 2 | 63,710 | 69 | −6,321 |
| `CLOCK` 300 | 91,983 | 79,192 | 94.2% and 94.2% | 3 | 53,944 | 16.5 | −7,258 |
| `CLOCK` 1,000 | 94,144 | 85,613 | 96.4% and 101.8% | 6 (behind on 5, equal on 4) | 50,016 | 1.5 | −13,104 |
| `CLOCK` 3,000 (the pick by the rule) | 97,663 | 84,091 | 100% and 100% | equal on all 15 | 49,634 | 0 | +5,756 |

Spread paid and times sent flat are means over the 15 bot days.

Against holding, over the 15 bot days, with the standard error of the mean daily difference: `OUT` 1 −39,770 (3,580), `OUT` 1/2 −16,250 (3,003), `OUT` 1/4 −6,682 (2,894), `OUT` 1/8 −4,535 (2,721), `CLOCK` 100 −13,058 (2,422), `CLOCK` 300 −5,316 (1,533), `CLOCK` 1,000 −1,167 (1,375). Every acting exit has the lower mean. `CLOCK` 1,000, which acted 23 times in the 15 days, cannot be told apart from holding and was ahead of it on the test days; `OUT` 1/8 is 1.7 standard errors behind.

| Threshold to set a side, no exit | Days 22–29 | Days 30–36 | Share of the entry | Lots taken a day | Spread paid | Day 37 replay |
|---|---:|---:|---:|---:|---:|---:|
| 0.5 (the entry) | 97,663 | 84,091 | | 15,673 | 49,634 | +5,572 |
| 1.2: one full-weight fill is not enough | 84,004 | 84,626 | 86.0% and 100.6% | 8,538 | 27,947 | −17,112 |
| 1.9: about two full-weight fills together | 63,976 | 59,833 | 65.5% and 71.2% | 4,829 | 16,781 | −6,243 |

With an exit added, a threshold of 1.2 makes at most 87,760 on the design days (`OUT` 1/8) and 83,871 on the test days (`CLOCK` 3,000, which acts less than once a day there), and 1.9 at most 69,715 and 65,257 (`OUT` 1/8).

**The pass marks.**

- The pick, `CLOCK` 3,000, did nothing on a bot day: on all 15 the confidence came back within 3,000 ticks, so it sent no group flat and its fills are the entry's. X1 is met (84,091 against 84,091) and says nothing.
- X2 (official backtests) was not run: the signed-in exchange tab on Marco's Mac could not be reached. For a rule that does not act on bot days it would repeat the entry's figures unless the exchange's arrivals leave a 3,000-tick gap.
- X3 and the Day 38 half of X4 were not run when this part was written; they are in part 3 (X3 met, X4 missed). The Day 37 half of X4 is met: +5,756 against +5,572, with four groups sent flat.
- So nothing has passed, and the entry stays as it is. The rule let a variant that never acts qualify; a rule written again should require at least one exit on the design days.

**What the money was made of** (means over the 15 bot days; the five parts add up to the total on every run):

| | Positions while a side was set | Positions while none was set | Spread paid on takes | Resting fills, at the fill | Lots taken |
|---|---:|---:|---:|---:|---:|
| Hold (the entry) | +121,327 | −2,380 | −49,634 | +20,064 | 15,673 |
| `OUT` 1 | +122,246 | +3,034 | −95,418 | +19,903 | 29,993 |
| `OUT` 1/8 | +123,264 | +7,547 | −66,041 | +20,013 | 20,850 |
| `CLOCK` 1,000 | +120,994 | −2,767 | −50,016 | +20,065 | 15,808 |
| Threshold 1.2, hold | +78,884 | +10,899 | −27,947 | +20,207 | 8,538 |

- **An exit costs spread and saves little.** Leaving as the side lapses sends a group flat 227 times a day, because the same bot trades again soon after and the position has to be bought back: the lots taken nearly double and so does the spread, for 6 thousand more from positions. Waiting three half-lives saves 12 thousand in positions and costs 16 thousand in spread. Day 38's 56 thousand of spread (section 21) is the same bill, and each extra round trip adds to it.
- **Trading only on strong signals halves the spread and gives up more than that.** At a threshold of 1.2 the takes fall from 15,673 lots to 8,538 and the spread by 22 thousand, and positions earn 42 thousand less while a side is set, with 13 thousand of that returning while none is set. It lost 14% on the design days and tied on the test days; by the rule it is dropped.
- **The exits lowered the spread of days a little and the mean by more.** The standard deviation of the daily total is 52.7 to 56.0 thousand with an acting exit against 56.7 thousand. Relative to the mean only `CLOCK` 1,000 is steadier (0.595 against 0.620; the others 0.63 to 1.02), and the worst day is lower with each of them (−18,860 with `OUT` 1; 30,216 with `CLOCK` 1,000 against the entry's 30,255).

**The noise check: is Day 38's −36 thousand while holding unusual?** For the entry, on the 15 bot days, positions made this while no side was set:

| | Mean a day | Standard deviation | Range | Negative on |
|---|---:|---:|---:|---:|
| All positions while no side was set | −2,380 | 12,113 | −28,714 to +19,324 | 9 of 15 |
| of which the position standing when the side lapsed | −5,087 | 13,523 | −33,894 to +20,586 | 11 of 15 |
| of which everything that arrived afterwards | +2,707 | 4,380 | −1,276 to +13,744 | 4 of 15 |
| … lots that arrived on our resting quotes | −159 | 1,041 | −1,880 to +2,230 | 10 of 15 |
| … the trader's own takes (jump orders and their return, a lot handed back at the limit) | +2,866 | 4,076 | −1,238 to +11,792 | 2 of 15 |

Day 38's −36,474 (from the live fills, section 21) is lower than any of the 15 and 2.8 standard deviations below their mean. Day 37's replay gives −8,034 (−5,459 left behind, −3,904 on the resting quotes, +1,330 own takes). On bot days the lots that arrive on the resting quotes while no side is set make nothing either way; the +2,707 is the jump rule's lots.

The position left behind gave some back on 11 of 15 bot days, 5,087 a day on average with a standard error of 3.5 thousand. That sum hides two parts with opposite signs. Split at the `OUT` 1/8 line (the lapsed side's confidence still at or above an eighth of the threshold, about three half-lives after the lapse):

| The position left behind | Mean a day | Standard error | Sign | Days 22–29 | Days 30–36 |
|---|---:|---:|---|---:|---:|
| In the first three half-lives after the lapse | +7,583 | 2,719 | positive on 12 of 15 | +7,163 | +8,064 |
| After that | −12,670 | 2,534 | negative on 14 of 15 | −13,528 | −11,690 |

So on bot days a position held past three half-lives does lose, as Marco's reading of Day 38 said, by about 12.7 thousand a day. `OUT` 1/8 wins that back (+11.9 thousand in positions) and pays 16.4 thousand more spread. Both splits were made after the results were seen: the first (left behind against arrived) was added to the driver between the design-day commit and this one, and the second and the split by source were first cut by the reviewer and then added to the driver, whose figures agree with the reviewer's independent ones to 110 on a day. They describe; they were not tests.

**What this shows and what it does not.**

- It shows that over 15 bot days, in the local replay, taking a faded position off by crossing the spread makes less than holding on average at every setting tried, that the reason is the spread on the round trips, and that a higher bar to enter makes less or the same. The slowest acting exit, `CLOCK` 1,000, is level with holding within its error.
- It does not show what an exit does with players present. Day 37's replay hears 36 trusted fills; its 27 results run from −19 thousand to +9 thousand in no order that matches the bot days (`CLOCK` 1,000, the cheapest acting exit on bot days, is the worst at the entry's threshold there at −13,104, and `OUT` 1/4 the best at +9,346). A few positions decide each figure: the largest group carries 29% to 54% of each variant's difference from the entry.
- It does not say where Day 38's 36 thousand went (part 3 does). There are two candidates, and they call for different rules. One is the stale position itself losing more when players trade against the bots' push; an exit of the kind tested here is the remedy, at a bot-day cost of about 4.5 thousand a day for `OUT` 1/8 (standard error 2.7 thousand). The other is players' lots piling up while no side is set: players took 8,220 lots from the one-lot quotes on Day 38 and the price went their way afterwards (section 21), and an exit that fires once does nothing about lots that arrive later. The four-way split below, run on Day 38's files, separates the two.
- Every exit here leaves by taking. Leaving through resting orders was not tested and cannot be in this replay, which fills one lot per arrival.

**The Day 38 split, written before that day's files are opened.** When the files are in the workspace, in this order:

1. Replay the entry on Day 38's own arrivals. X3 stands: the replay's total must be within 10,000 of the real +45,324 for the rest to be read.
2. Split the entry's result while no side was set, on that replay, four ways with `exit_study.py`: the position left behind in the first three half-lives after the lapse; the same position after that; lots that arrived on our resting quotes; our own takes. The bot-day means are +7.6, −12.7, −0.2 and +2.9 thousand a day.
3. Read it by this rule. If the left-behind position after three half-lives carries more than half of the loss made while no side was set, the loss is the stale position's and an `OUT`-type exit is the remedy to test forward. If the lots that arrived on the resting quotes carry more than half, no exit of this kind touches it, and the rule to design is what to do with a lot a player gives us. Anything else is reported as mixed.
4. Then the 27 variants on Day 38, as a description (X4).

Section 21's −36,474 was read from the real fills and the replay's figure may differ; both are reported.

**Limits.** The local replay is not the exchange's engine (it puts the entry at 97,663 and 84,091 a day where the official bot-only backtests gave 112,154 and 94,851), its arrivals are those of the saved runs and do not react to us, and Day 37 is one day whose arrivals are flow v5's fills, not this trader's. The idea came from Day 38, so that day's replay describes and cannot confirm; the first untouched live day is Day 39. No live submission has occurred since December 7 at 10:59 PM Eastern.

The review found four edges in the variant file. They moved no reported number and are not fixed; they would need fixing and a rerun before an exit variant became a candidate. A group stays "going flat" until every one of its products is within two lots of zero, so if one contract could not be sold the others would be flattened again as resting fills moved them (the longest such spell on the recorded days is 12 ticks). A jump order that arrives while a group is going flat is flattened with the rest instead of returning to where it stood (seen once in 8 bot-day runs). After a followed player's position has gone home, the lapsed side's exit can send it flat as well, crossing the spread twice (Day 37's basket: once with `OUT` 1/8, twice with `CLOCK` 100); on Day 38 a player set the basket's side for 2,863 ticks, so this matters for that replay. And an exit is judged only when the confidence is read, so a clock exit can be up to 3 ticks late, with the knife-edge at exactly the threshold that the review of sections 12–14 recorded.

### 22 result, part 3: Day 38. The replay matches the real day; the best exit would have added about 7 thousand; nothing passed

Day 38's four files reached the workspace on December 8 at 2:20 PM Eastern, after the reading rule above was written and after the review (they are kept out of the repository). Tables: [`exits-live-day38.csv`](results/exits-live-day38.csv) and the Day 38 columns of [`exits-live-summary.csv`](results/exits-live-summary.csv). Variant file unchanged at d2a2f23.

**X3, is the replay fit to judge the day: met.** The entry replayed on its own Day 38 arrivals makes 46,528 on all products against the real 45,324, a difference of 1,204.

| The entry on Day 38 | Local replay | Read from the real fills (section 21) |
|---|---:|---:|
| Positions while a side was set | +115,310 | +113,833 |
| Positions while none was set | −37,182 | −36,474 |
| Spread paid on takes | −55,085 | −56,517 |
| Resting fills, at the fill | +23,689 | +24,301 |
| Lots taken | 16,374 | 16,461 |
| B45 and B47 fills heard | 137 | 137 |

**The split of the 37 thousand, by the rule written before the files were opened.**

| Positions while no side was set | Day 38 | Day 37 | Bot-day mean | Bot-day range |
|---|---:|---:|---:|---:|
| The position left behind, first three half-lives after the lapse | −10,400 | +3,836 | +7,583 | −8,730 to +32,286 |
| The position left behind, after that | −25,745 | −9,296 | −12,670 | −37,114 to +280 |
| Lots that arrived on our resting quotes | −10,668 | −3,904 | −159 | −1,880 to +2,230 |
| Our own takes (jump orders and their return, a lot handed back at the limit, going home) | +9,631 | +1,330 | +2,866 | −1,238 to +11,792 |
| All | −37,182 | −8,034 | −2,380 | −28,714 to +19,324 |

- **By the rule the loss is the stale position's.** The position left behind after three half-lives carries 25,745 of the 37,182, or 69%, so an `OUT`-type exit is the remedy to test forward. That part is also inside what bot days show (it loses on 14 of 15, by 12.7 thousand on average and by up to 37 thousand).
- **Two other parts are outside anything a bot day showed.** In the first three half-lives after a lapse the position lost 10.4 thousand where bot days make 7.6 thousand, so on this day the bots' push did not carry on after the tally faded. And the lots that arrived on the resting quotes lost 10.7 thousand, five times the worst bot day. That part lost on Day 37 as well (−3,904 on a tenth of the fills) and grows with the time spent without a side: with the entry threshold at 1.2 and 1.9 it is −19,632 and −30,847 on Day 38 (−880 and −1,470 on bot days). No exit of the kind tested touches it.

**X4: missed.** The pick, `CLOCK` 3,000, sent no group flat on Day 38 either, so it is the entry there too (+0 against the +10,000 needed). **No variant passed, and the entry stays as it is.**

**The 27 variants on Day 38, a description of the day that suggested the idea:**

| Exit, at the entry's threshold of 0.5 | Day 38 replay | Against holding | Times sent flat | Spread paid | Bot days, against holding | Day 37, against holding |
|---|---:|---:|---:|---:|---:|---:|
| None: hold (the entry) | 46,732 | | 0 | 55,085 | | |
| `OUT` 1: as the side lapses | 27,968 | −18,764 | 151 | 86,256 | −39,770 | −4,454 |
| `OUT` 1/2 | 48,252 | +1,520 | 105 | 71,672 | −16,250 | −1,738 |
| `OUT` 1/4 | 51,816 | +5,084 | 90 | 68,066 | −6,682 | +3,774 |
| `OUT` 1/8: three half-lives later | 54,088 | +7,356 | 78 | 65,827 | −4,535 | +1,914 |
| `CLOCK` 100 | 32,018 | −14,714 | 82 | 71,890 | −13,058 | −11,893 |
| `CLOCK` 300 | 39,827 | −6,905 | 32 | 61,822 | −5,316 | −12,830 |
| `CLOCK` 1,000 | 45,823 | −909 | 1 | 55,110 | −1,167 | −18,676 |
| `CLOCK` 3,000 | 46,732 | 0 | 0 | 55,085 | 0 | +184 |

A threshold of 1.2 makes 40,978 holding and at most 47,428 with an exit (`OUT` 1/8); 1.9 makes 22,440 and at most 32,844 (`OUT` 1/2).

- **On the day that lost 37 thousand while holding, the best exit adds 7 thousand.** `OUT` 1/8 turns the no-side result from −37,182 into −15,342, gives up 3,378 of the positions' gains while a side is set and pays 10,742 more spread. What is left of the no-side loss is the lots that arrived on the quotes (−10,310) and the first three half-lives.
- **Leaving at the fade, or on a short clock, loses on every kind of day:** −18,764 here, −39,770 a day on bot days.
- **`OUT` 1/8 across the three kinds of evidence:** −4,535 a day on bot days (standard error 2,721), +1,914 on Day 37, +7,356 on Day 38, which suggested it. That is not a result; it is the size of what an exit could be worth, a few thousand a day either way.

**Would handing the players' lots back be worth building? About nothing.** Measured on the entry's own replay before any such rule was written ([`exits-live-players-lots.csv`](results/exits-live-players-lots.csv), `scripts/exit_players_lots.py`): of the lots that arrived on the resting quotes while no side was set on Day 38, 3,330 came from players and 1,926 from bots. Keeping the players' lots made −8,483 and the bots' −2,186 (together the −10,668 above). Taking each of the players' lots straight back at the bots' quote would have cost its half-spread, 7,870 in all. So such a rule saves 8.5 thousand and pays 7.9 thousand. On Day 37 it is 972 saved against 788 paid, on 236 lots. It is the exits' lesson again: a remedy that works by crossing the spread gives back what it saves. Players put another 4,588 lots on the quotes while a side was set, where the follow rule already takes the position back.

**Forward check on Day 39, written on December 8 before that day runs.** It needs no submission: the replay reproduces a live day from the entry's own fills, so a variant can be scored on Day 39's files on paper. If the entry runs unchanged on December 9:

1. The entry's replay must be within 10,000 of its real total.
2. `OUT` 1/8 (the variant file as it is at d2a2f23) against the entry on that replay: support if it is ahead by 5,000 or more, against if it is behind, nothing in between. `CLOCK` 1,000 is reported beside it.
3. Two forecasts for the four-way split: the lots that arrive on the resting quotes while no side is set lose more than the worst bot day (below −1,880), and the position left behind loses after three half-lives.

Part 3 has not been reviewed by a second agent.

**Scored on Day 39 (section 30):** 1 holds (18,633 against 17,026); 2 is neither (`OUT` 1/8 ahead by 3,339, short of 5,000; `CLOCK` 1,000 +14); both forecasts in 3 hold (−11,090 and −18,373).

### 22 review

The review covers parts 1 and 2. A second Claude agent (same model, separate context) reviewed commit 1fbed90. Its verdict: no fault in the variant's logic and none in any published number it tested; faults in the text, corrected above; and the four code edges under Limits.

- **Calculated independently** (`scripts/review5/indep_exit.py`, which imports none of the author's code), from fill logs and the raw price files, for 28 runs: the entry on all 16 days; `OUT` 1/8 on days 22, 30, 33 and 37; `OUT` 1 on 22 and 30; `CLOCK` 100 on 22 and 37; `CLOCK` 1,000 and 3,000 on 37; threshold 1.2 on day 30 and with `CLOCK` 3,000 on day 22. It recomputed the total, its parts, stale exposure and exits, and, by rebuilding the tallies, the read schedule and each group's state tick by tick, predicted every take. On the 23 bot-day runs 0 of 70,922 takes were unpredicted and 4 of 1,610,000 state cells differed; the largest money difference is 110.5 (day 26, between "side set" and "no side") and 0.05 otherwise. On Day 37 the largest is 198, and 35 of 783 takes of `CLOCK` 100 moved by 4 ticks. All of it is the threshold knife-edge: with the fading sum written as the trader writes it, no cell and no take differs. Its table is [`review5.csv`](results/review5.csv).
- **Confirmed by its own count:** `CLOCK` 3,000 cannot fire on a bot day (the longest wait without a side on the entry's path is 2,394 ticks, day 30, POTATO futures); the stale-exposure measure is the pre-registered one; every figure in the tables above follows from the per-day files (`scripts/review5/check_tables.py`); the pick, step 2 and X1 are applied as written.
- **Reran with the author's code:** the entry and the switches-off variant on days 22, 25, 29, 30, 33, 36 and 37 (fill logs byte-identical); `exit_study.py` at threshold 0.5 with all nine exits on days 22, 29, 33 and 37 (36 rows equal to the published files); `exit_summary.py` (reproduces the summary file).
- **Only read:** the diff between the two trader files, the three scripts, sections 21 and 22, the git history, the status and index rows.
- **Not checked:** the other 396 of 432 per-day rows, switches-off equality on the other 9 days, anything on Day 38, official backtests, the replay's fill model and arrivals, the close-marks file, CPU.
- **Its corrections, applied above.** "Every exit that acts makes less than holding" was false for `CLOCK` 1,000 on the test days. The most a threshold of 1.2 makes with an exit on the test days is 83,871, not 80,450. The third row of the noise table was everything that arrived, not only resting-quote lots. "Not distinguishable from zero" hid the two parts of the left-behind position. "No exit made the days steadier" and "one position decides each figure" said more than the figures do. STATUS.md said a review was recorded before one was.
- **Order of events.** Commit times on December 8 (UTC): 3d279fb 18:00, d2a2f23 18:06, 8fc4344 18:16, 1fbed90 18:43. The pre-registration text is unchanged since the first, the variant since the second and part 1 since the third. Nothing in the history contradicts the account in part 1; git cannot show that days 30–36 were not run before 8fc4344.
- **One more figure from it.** After a lapse the entry's next side was the same way 1,941 times and the other way 1,437 over the 15 bot days, with a median wait of about 39 ticks. Leaving at the lapse therefore pays the spread twice more on 57% of lapses.
- **The test it proposes next** is the four-way split of Day 38's loss, written down above before the files are opened.
- The reviewer has not re-read the corrected text, the driver's added columns or the fixed summation order.

## 23. The slow exit as a candidate for Day 39 (written before the file exists)

**Asked by Marco** on December 8 at 2:36 PM Eastern, "keep going", after the recommendation at the end of section 22 to stop and keep the entry. Read as: make the slow exit a real candidate for the December 9 run, with the exchange's own backtests, and do not submit it. Author from this section on: Claude (Opus 5.5), same thread; sections 1 to 22 were written by Claude (Fable 5.2).

**Candidate.** `strategies/forward-test/harvest_listen_v1_slowexit.py`: the entry (9150e94) plus section 22's `OUT` exit, switched on at 1/8, with `CLOCK` left out. It takes a group back to flat once the confidence of its lapsed side has faded below an eighth of the threshold, about three half-lives after the lapse. The review's four edges are handled like this:

- **E1, fixed.** Going flat is released product by product. A product within two lots of zero is freed and is not flattened again, and the group's exit ends when every product is freed or after `FLAT_MAX` = 50 ticks, whichever comes first.
- **E3, fixed.** When a followed player's tally fades in a group whose lapsed side is due to exit, the position goes to zero in one step, instead of going home and then flat.
- **E2, kept and written down.** A jump order that arrives while a group is going flat is taken back to flat with the rest, since flat is where that group was going.
- **E4, kept.** An exit is judged only when the confidence is read, at a trusted fill or every four ticks.

**Comparator.** The entry in the exchange's bot-only backtests: the saved per-day figures in [`jump-official.csv`](results/jump-official.csv), which average 112,154 a day on days 22–29 and 94,851 on days 30–36, and 46,573 on Day 37's book. The entry is run again in the same session on days 30–36 and on Day 38's book, for CPU and for that day's comparison.

**Days.** Bot-only backtests of days 22–36 and of Day 37's and Day 38's books (the exchange's replays of those days without players, so bot days too). Local replay of days 22–38 with section 22's instrument, with live arrivals on Days 37 and 38.

**Pass marks.**

- **C1, the cost on bot days.** The official mean on days 30–36 is at least 95% of the entry's, that is at least 90,108. This is X2 of section 22, unchanged. The local replay of the unfixed variant gives 94.6%, so this mark may fail.
- **C2, clean running.** No errors and no refused orders, and a mean CPU within 2 µs of the entry's in the same session.
- **C3, the fixes do only what they say.** In the local replay of days 22–38 the candidate's fills equal the section 22 variant file's at `OUT` 1/8, except on ticks where E1 or E3 act. Every difference is listed and traced.
- **Reported, not a mark.** The local replay of Days 37 and 38 against the entry. Day 38 suggested the idea, and Day 37 has 36 trusted fills.

**Decision.** If C1 to C3 pass, Claude recommends the candidate to Marco as a choice for the December 9 run, with its cost on bot days and its live-day figures. If any of them fails, the candidate still goes to Marco, described as a bet with the same numbers, and Claude's recommendation is to keep the entry. A second agent reviews the file before it is offered. Nothing is submitted without Marco's request. Section 22's forward check on Day 39 applies whichever file runs.

### 23 result: C1 missed, so the recommendation is to keep the entry; the candidate goes to Marco as a bet

Candidate at 3816618 (SHA-256 `b6ffd53e9c104274326e1aa1f1c2f129d6ff30af71dc718a4519d21a7b83196c`); the exchange's runs were checked to have been sent exactly those bytes, and the entry's rerun exactly `f5ffac6d…2e63a0`. Tables: [`slowexit-official.csv`](results/slowexit-official.csv) and [`slowexit-local.csv`](results/slowexit-local.csv).

| Exchange's bot-only backtests | Slow exit | Entry | Difference |
|---|---:|---:|---:|
| Days 22–29, a day | 106,234 | 112,154 | −5,920 (94.7%) |
| Days 30–36, a day | 87,569 | 94,851 | −7,282 (92.3%) |
| All 15 bot days, a day | | | −6,555 (standard error 1,752; ahead on 2 of 15) |
| Day 37's book without players | 51,326 | 46,573 | +4,753 |
| Day 38's book without players | 96,099 | 90,357 | +5,742 |

- **C1: missed.** 87,569 on days 30–36 against the 90,108 needed. The exchange puts the cost higher than the local replay did (6,555 a day against 4,537; the gap is within its error of 2,610).
- **C2: met.** No errors and no refused orders. Mean CPU on days 30–36 in the same session 33.6 µs against the entry's 32.5; longest call 3.5 ms. The entry's rerun differs from its saved figures by +17 to +29 a day, with every product's result and every fill count unchanged: a change in how the exchange values something outside the traded products, not in trading.
- **C3: met.** With `OUT` = 0 the candidate's fills equal the entry's on days 22–38. Against the section 22 variant at `OUT` 1/8 they differ on two days only: day 31 at two ticks (E1, and the next side selling 10 lots instead of 7; −33) and Day 38 at seven ticks (E3 sending the basket to zero two ticks sooner; −6).
- **Live days, reported.** Local replay with live arrivals: +1,914 on Day 37 and +7,350 on Day 38. The bot-only books of the same two days: +4,753 and +5,742. All four are gains, and Day 38 suggested the idea. Earlier research found that prices on days with players revert more than on bot days (1,000-tick variance ratio for BROCCOLI 0.38 on player days against 0.56, CARROT 0.53 against 0.88; [mechanism note](../mechanism-anomalies/README.md)), which is the condition under which an exit should help. That is a reason to expect a gain with players, not a measurement of one.

**Where the live-day gain comes from.** The review (below) found that on days with players the exit judges the confidence including followed players' tallies, so a player's opposite fills can set off an exit the bots' own confidence does not call for (16 of 77 exits on Day 38, all in the basket). Split by product, candidate minus entry:

| | Day 37 | Day 38 |
|---|---:|---:|
| Basket | +6,654 | −6,874 |
| POTATO spot | −4,065 | +7,593 |
| CARROT futures | −322 | +5,478 |
| CARROT spot | −1,822 | +1,253 |
| BROCCOLI spot | +1,980 | +190 |
| Other futures | −511 | −290 |
| All | +1,914 | +7,350 |

So Day 38's gain is not in the player-set exits: the basket lost there. A copy whose exits ignore the players' tallies (a description, not a candidate) makes +1,412 on Day 37 and +11,754 on Day 38 over the entry, the difference being all basket. Changing the candidate that way now would be choosing on Day 38, so it is not done; on bot days, which have no players, the two are the same.

**Decision, by the rule written before the test.** C1 failed, so Claude's recommendation is to keep the entry for December 9. The candidate goes to Marco as a bet: it costs about 6.6 thousand a day when no players are present and has gained on both live-day books so far (by 1.9 to 7.4 thousand). Nothing has been submitted. **Marco chose to keep the entry** for December 9 on the decision card (December 8, 5:55 PM Eastern); the slow exit stays a research file and is scored against the entry on Day 39's files.

### 23 review

A second Claude agent (same model, separate context) reviewed commit 040594a. Verdict: no blocking fault. E1 and E3 do what is claimed, and with `OUT` = 0 the candidate sends exactly the entry's orders (fill logs byte-identical on days 22, 31, 37 and 38; 300 made-up sequences, 60,000 ticks).

- **Checked independently:** all the official arithmetic; a made-up-market harness with five scenarios and 300 random sequences (2,978 exits, 226 E3 firings, 203 jump re-aims) with no refused order, no stale entry in the flat list, no take that added to a position or crossed zero.
- **Reran:** the candidate and the variant on days 22–38 (all 34 totals equal); the entry against the candidate switched off on four days.
- **Findings, none blocking.** F1, above: on live days some exits are set off by followed players' tallies. F2: a player taking over a group mid-exit abandons the exit for good (once on Day 38, 10 lots, no harm). F3: E3's route to zero lacks E1's product-by-product release (no effect on days 22–38; it fired once, in the basket). F4: freeing waits for the next confidence read, so 57 lots over days 22–38 were traded back in contracts that had already stood within two lots of zero, and a jump during an exit puts freed contracts back on the flat list. F5: after `FLAT_MAX` gives up, stuck lots are held for the day (it never fired on days 22–38). F6: the C3 trace's tick counts (corrected above). F7: the strategy index lacked a row (added) and the official table did not record the bytes that ran (recorded above). F8: a harmless one-tick error in `self.t` on a mid-day re-plan.
- **Only read:** sections 22 and 23, the official tables, the git history. **Not checked:** the exchange's runs themselves, `OUT` = 0 equality on the other 13 days, the replay's fill model, the money effect of F1 (measured afterwards by the author, above).
- **Its proposed test** was the split of the live-day gain by what set off each exit, done above.

## 24. The spread bill: what it buys, and which side changes do not pay for it

**Asked** by Marco's "keep going" of December 8, read with the coordinator as: after the slow exit, go after the spread bill. Author: Claude (Opus 5.5). **Status:** a description of the entry on the design days 22–29, made to find a rule worth testing. None was found, so nothing was registered or tested on days 30–36. Days 37 and 38 are described at the end and were not used to choose anything. Reviewed by a second agent (below). Script [`spread_bill.py`](scripts/spread_bill.py), tables [`spread-lag.csv`](results/spread-lag.csv), [`spread-episodes.csv`](results/spread-episodes.csv) and [`spread-resting.csv`](results/spread-resting.csv).

**The bill.** On days 22–29 the entry's positions earn 122.7 thousand a day before costs, measured as position times the next tick's change in mid. Taking the bots' quotes costs 49.1 thousand a day. Two ways to pay less were looked at: build positions with resting quotes instead of taking, or skip the side changes that do not earn back their spread.

**Building positions with today's resting quotes would be far too slow.** Our one-lot resting quotes are filled about 0.07 times a tick on each side in each crop, 0.05 in the basket and 0.015 in each future ([`spread-resting.csv`](results/spread-resting.csv)). At that rate a full CARROT position of 78 lots would take about 1,100 ticks to build. The value of a position fades much faster than that. With the entry's whole position path delayed by L ticks, and no spread charged at all:

| Delay (ticks) | 0 | 1 | 5 | 10 | 20 | 50 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Position P&L a day, days 22–29 | 122,748 | 112,820 | 111,074 | 108,803 | 102,254 | 87,355 | 59,935 |
| Share of no delay | 100% | 92% | 90% | 89% | 83% | 71% | 49% |

The first tick is worth 9.9 thousand a day, almost all of it the jump rule (BROCCOLI futures fall from 12.7 to 5.1 thousand). After that a delay of 50 ticks costs 25 thousand and one of 100 costs 53 thousand, more than the whole bill. This bounds the idea rather than testing it: the delay moves exits as well as entries, and a larger resting order nearer the mid would fill faster than a one-lot quote, earn half a spread instead of paying one, and be filled more often by whoever knows the price is moving against it. The test that would settle it is a replay that rests at the touch only when a position grows.

**Of the side changes a rule could see coming, only two small groups lose.** A position episode runs from one change of side (the aim turns from long to short or back) to the next. Short episodes lose: those of 200 ticks or less, 27 a day, cost 7.1 thousand a day net of spread. But an episode's length is only known when it ends. Sorted by what is known when it starts:

| Known at the start (days 22–29, a day) | Episodes | Position P&L | Spread | Net |
|---|---:|---:|---:|---:|
| Up to 100 ticks since the last change | 10 | 7,707 | −3,926 | +3,782 |
| 100 to 200 ticks since | 15 | 9,591 | −5,961 | +3,630 |
| 200 to 500 ticks since | 33 | 32,118 | −14,691 | +17,427 |
| Spot and basket, only B45 heard in the 4 ticks before | 28 | 29,558 | −11,880 | +17,678 |
| … only B16 | 30 | 20,329 | −12,243 | +8,086 |
| … only B04 | 6 | 3,288 | −2,298 | +990 |
| … only B29 | 4 | 2,062 | −1,430 | +632 |
| … two or more trusted bots heard | 3 | 678 | −998 | **−320** |
| Futures at confidence 0.5 to 0.6 | 0.6 | 516 | −746 | **−230** |
| Spot at confidence 0.5 to 0.6 | 9.9 | 5,520 | −3,764 | +1,756 |

"Heard" means a trusted bot's fill on our resting quote in ticks start−4 to start−1 (a fill is first seen the tick after it happens); confidence bands include their lower edge. The two losing groups cost 0.55 thousand a day together, and the weakest positive ones (B04 or B29 alone) net 1.6 thousand, so skipping them could save little. The build's own check (section 18) found the trader with B45 and B16 alone below the four voices in the exchange's backtests, and a higher bar for every change was measured in section 22 (threshold 1.2: 86% of the entry on days 22–29, 100.6% on 30–36). These are ten slices on three facts, on the design days only.

**Reading.** On bot days the spread bill is mostly the price of the signal: the money is made by being in position early, and of the slices looked at, none that a rule could see beforehand loses more than a few hundred a day. No rule is proposed from this.

**Days 37 and 38, described.** Spread paid 10.4 and 55.1 thousand. On both days a delay of 5 to 10 ticks *raised* the position P&L (Day 37 from 13.0 to 15.9 thousand at 10 ticks; Day 38 from 78.1 to 82.8 thousand), where on the design days the same delay lowers it (from 112.8 to 108.8 thousand after the first tick, −3.5%). One reading fits the mechanism note: on live days players take the bots' quotes after short dips and the price moves with their taking for 5 to 20 ticks ([section 18 there](../mechanism-anomalies/README.md#18-day-38-the-checks-registered-for-it)), so a side change of ours that follows them takes after the move has started. Two days, and the gain is a few thousand. **Registered for Day 39, nothing refitted:** the same delay table from the replay of the entry; the 10-tick delay at least matches no delay. If that holds on a third live day, a "wait before taking" rule is worth designing on bot days, where it costs about 3.5%. **Day 39 (section 30): it did not hold.** The 10-tick delay made 38,580 against 57,397 with no delay; no such rule will be designed.

**Review.** A second Claude agent (same model, separate context) on 1a16b0f. Reran `spread_bill.py` (identical rows) and rebuilt the delay figures for days 22 and 25 from the replay's fill log and the raw prices with its own code: equal at every delay checked, no off-by-one. Corrections it asked for, applied above: the "heard" window was one tick late (ticks start−3 to start; moving it brought out the "two or more" group's loss); a futures group loses 230 a day, so "no side change loses" was too strong; the resting fill rates were in no table (now `spread-resting.csv`); the delay bound's assumptions; the bin edges. Its scripts are in [`scripts/review7/`](scripts/review7/) (they read the data from fixed scratch paths).

## 25. A temperature lean on stale positions, sized before building: not built

**Why.** The mechanism note's section 17 found that spot CARROT drifts with the level of temperature, and its section 18 found that this held on Day 38 (correlation 0.38, beyond all 16 other days' temperature paths). Section 22 found that positions held long after the trusted bots fall silent lose (12.7 thousand a day on bot days, 25.7 thousand on Day 38). The idea: once a lapsed side's confidence has faded below an eighth of the threshold (section 23's exit condition), point the stale position the way the temperature drift says instead of leaving it or flattening it. Author: Claude (Opus 5.5). Following section 22's lesson, it was sized from the existing replay before anything was written down as a test or built.

**Sizing, design days 22–29 only** ([`lean_size.py`](scripts/lean_size.py), [`lean-size.csv`](results/lean-size.csv)). Paper position paths on the entry's own sides and confidence, with section 17's frozen fit and registered thresholds, instant moves and half the bots' spread paid a lot. Only the difference between the two paths is read.

| A day, days 22–29 | CARROT | POTATO | BROCCOLI | Basket |
|---|---:|---:|---:|---:|
| Lean minus entry | +1,336 | −343 | −784 | −1,176 |
| Days ahead | 5 of 8 | 4 of 8 | 3 of 8 | 2 of 8 |

CARROT's gain comes mostly from day 23, the hottest day (+9,672). Pointing the lean at every tick with no side set, not only the stale ones (`--every`), loses in all four products (−3.7 to −6.8 thousand a day). **Not built:** about a thousand a day in one product, carried by one day, is less than a candidate needs, and every turn of a 78-lot position pays about 220 in spread against a forecast that explains a few percent of the move. Days 30–36 were not read for this.

## 26. Players who never pause: windowed episodes on the scorecard (the test, written before any run)

**Why.** Section 21 found a flaw in the entry's player scorecard: an episode closes only at a pause of one horizon (100 ticks in crops and the basket, 500 in futures), so a player who trades with our quotes all day has one endless episode and can never reach the ten episodes needed to be followed. On Day 38 that kept out Thomas (1,760 futures fills) and Attis (536). The mechanism note's section 19 shows both were ahead 3 to 4 a lot 500 ticks after trading with us. Marco asked on December 8 at 9:27 PM ET whether more edges can be found; this is the first lead on the list. Author: Claude (Fable 5.2). **Written before the variant was run on any day.**

**Hypothesis.** If an episode is counted as one horizon from its first fill, whatever the pauses, the players who lead prices qualify during the day, and following them adds to the day's result after the spread.

**Variant.** [`harvest_listen_v1_cont.py`](../../../strategies/forward-test/harvest_listen_v1_cont.py): the entry (revision 9150e94) plus the `WINDOW` switch. No constant is new or changed: the horizons, the ten-episode minimum, the five episodes today, the entry and exit scores and the weight of a followed fill are the entry's. `PFLIP = -1` counts a followed player's fills the wrong way and is the control. With `WINDOW = 0` the file takes the entry's code path.

**Comparator and days.** The entry in the local replay with live arrivals ([`replay_named.py`](scripts/replay_named.py)) on Days 37 and 38. On bot days there are no players, so the variant must send the entry's orders; that is checked on days 22–36 by comparing fill logs, and is a check of the code, not evidence. There is no bot-day design block for this question because bots are not scored, so the only evidence is the two live days, read once each.

**Runs.**

- **T1.** `WINDOW = 1` with the entry's seeds (the Day 37 basket episodes of Thomas, Susie and Attis), Day 37 and Day 38.
- **T2.** Day 38 with seeds carried from Day 37: every scorecard at the end of T1's Day 37 run (episodes counted, their sum and sum of squares, fills scored) becomes that player's seed for Day 38. This is how the file would be prepared for a next day.
- **Control.** T2 with `PFLIP = -1`.

**Pass rule.** The variant becomes a candidate to put in front of Marco only if all four hold: (1) fill logs equal the entry's on days 22–36; (2) T2 is ahead of the entry on Day 38 by at least 5,000; (3) the control is behind T2; (4) T1 on Day 37 is not behind the entry by more than 2,000. Otherwise it is recorded as failed and left. Also reported whatever the outcome: who qualified, in which family and at what tick, and the result of the stretches a player led (moves and spread).

**Limits known beforehand.** One day is out of sample for T2. Day 37's named fills come from flow v5's quotes, which were larger and placed differently from this trader's. Section 19's sizing is not encouraging: after a player's fill the mid moves 2 to 6 its way over 500 ticks, and following costs about 2.4 to 2.9 a lot in spread each way.

**Result: failed. Following the players the right way costs more spread than the moves pay; the entry stays.** One run of each, [`cont_test.py`](scripts/cont_test.py), tables [`cont-runs.csv`](results/cont-runs.csv), [`cont-followed.csv`](results/cont-followed.csv), seeds [`cont-seeds.json`](results/cont-seeds.json).

| Run | Day | Total | Spot | Basket | Futures | Lots taken |
|---|---:|---:|---:|---:|---:|---:|
| Entry | 37 | 5,572 | −3,508 | −3,110 | 12,190 | 2,915 |
| T1 | 37 | 5,572 | −3,508 | −3,110 | 12,190 | 2,915 |
| Entry | 38 | 46,732 | −10,293 | 25,970 | 31,056 | 16,374 |
| T1 | 38 | 25,726 | −25,426 | 22,357 | 28,796 | 45,159 |
| T2 | 38 | **22,118** | −24,566 | 17,554 | 29,131 | 45,553 |
| Control | 38 | −129,497 | −91,450 | −36,012 | −2,036 | 38,522 |

Against the pass rule: (1) fill logs equal the entry's on all 15 bot days: holds. (2) T2 ahead of the entry on Day 38 by 5,000: **fails**, it is 24,614 behind. (3) The control behind T2: holds, by 151,615. (4) T1 on Day 37 within 2,000 of the entry: holds, it is equal (on Day 37 only the three seeded basket players qualified, and the stretches they led took the same orders). Rule 2 decides: not a candidate.

The switch did what it was written for. In T2 on Day 38 the players followed were Attis, Susie and Thomas in the basket from ticks 705 to 1,039, Frank, Susie and Thomas in the crops from ticks 2,175 to 2,801, Thomas in futures from tick 6,189, Attis in the crops from 9,645 and Susie in futures from 9,800. The stretches a player led made +41,609 in price moves and paid 106,131 in spread on 35,711 lots taken; the entry took 16,374 lots all day. The control shows the direction is information: followed the wrong way its led stretches (not the same ticks: 24,846 group-ticks against 20,947) made −76,981 in moves. So these players do lead the price, but by less than this follower pays to act on it: two fifths of the spread in the stretch table (which values the whole position of a led group, not only what the player added), about three quarters by the totals (direction worth about 76 thousand, following about 96 thousand). The reviewer's paper check, one lot behind each player fill entered on the next tick at the bots' quote: crops lead 2.3 a lot for 2.7 to get in, the basket 7.2 for 6.6, futures 5.8 for 3.5 in and 3.0 out. This matches the mechanism note's section 19: they pay 1 to 2 a lot to get in and are ahead 2 to 4 after 500 ticks, and a follower pays a whole spread one tick later for what is left.

**Limits.** One live day decides it, and T2's seeds come from flow v5's quotes on Day 37. The weight of a followed fill and the horizons were the entry's and were not tuned; a slower follow (a higher bar, or only the futures) was not tried, because choosing it now would be choosing on Day 38. Futures were followed only from tick 6,189 (Thomas) and 9,800 (Susie), so the futures half of the hypothesis was barely tested; a one-way follow in futures is +2.3 a lot at the mid on Day 38 and 0.0 on Day 37 on the reviewer's paper check. T2's seeds count Day 37's basket twice for Thomas, Susie and Attis (the file's seeds are already Day 37's basket episodes); with the Day 37 run started from empty seeds T2 is 21,401 and the control −128,047, so rule 2 fails either way. **Review.** A second Claude agent (same model, separate context) on 28b76bf. Independent: it rebuilt every player's windowed episodes from the fill log and the raw price file with none of the trader's code, and every card on T1, T2 and the control equals its rebuild (no outcome read twice, no episode folded twice, `PFLIP` changes only the sign of a followed player's adds); with `WINDOW = 0` the fill logs equal the entry's on Days 37 and 38. Rerun: `cont_test.py` both ways, tables identical apart from the CPU column. Its reading: the failure is economics, not a bug; T2's gap to the entry sits where the paper check predicts (crops −14,273, basket −8,416, futures −1,925). Its corrections are applied above. Scripts in [`scripts/review8/`](scripts/review8/) (`b_*`). **Question for the next reviewer:** on Day 39's files, is the paper follow negative at the mid in crops and positive in futures, as on Day 38?

## 27. Cheap ticks for our takes: sized on design days, with the test written before days 30–36 are read

**Why.** The mechanism note's section 1 found that the bots redraw the width of their quotes from a flat range every tick, so the cost of crossing changes from tick to tick for no reason, and left it unmeasured whether a taker can wait for a narrow tick. Section 24 found the entry pays 49.1 thousand a day in spread and that nothing in the choice of side changes cuts it. This asks whether the *tick* of each take can. Third lead on the list after Marco's question of December 8, 9:27 PM ET. Author: Claude (Fable 5.2).

**Sizing, design days 22–29 only** ([`patient_size.py`](scripts/patient_size.py), [`patient-size.csv`](results/patient-size.csv)). The entry is replayed with the jump rule off (a jump take cannot wait) and its takes become a queue of lots. A patient trader fills the queue from the bots' best quote, up to the size shown there, only on a tick whose cost (the quote against the mean of the four prices of the bots' two layers) is at or below a quantile of that group's cost, or once the oldest lot has waited N ticks; a take the other way cancels lots still queued. The saving is the entry's price minus the patient price, so the drift while waiting is counted.

| Saving a day, 14,685 lots (days ahead of 8) | Cost at or below the 10% point | 20% | 35% | the median |
|---|---:|---:|---:|---:|
| Wait up to 1 tick | −326 (3) | +38 (3) | +364 (7) | +615 (7) |
| 3 ticks | −446 (3) | +421 (5) | +1,153 (6) | +1,562 (8) |
| 5 ticks | −481 (5) | +704 (6) | +1,668 (7) | **+2,300 (8)** |
| 10 ticks | −999 (3) | +1,011 (6) | +2,531 (7) | +3,482 (7) |
| 20 ticks | −3,188 (1) | +868 (5) | +3,544 (8) | +4,396 (7) |

Being choosy loses: waiting for the cheapest tenth of ticks gives back more in drift than it saves. Skipping only the dearer half of ticks saves 0.6 to 4.4 thousand a day, 1 to 9% of the spread bill. A first version that ignored the size shown and kept the jump takes gave −6.0 to +4.8 thousand and lost 2 to 5.6 thousand in BROCCOLI futures alone, where a jump take that waits one tick misses the jump (that version was not kept and cannot be reproduced from the repository). The queue here includes the roughly 1,490 lots a day handed back at the full limit, which the trader below never delays; without them the reviewer's sizing gives +1,806 and +1,989 on the two blocks.

**Choice, made on these days.** Wait up to 5 ticks for a cost at or below the group's median: +2,300 a day, ahead on 8 of 8 days, worst day +492, lots wait 2.8 ticks on average. The larger cells wait longer, and what a later fill does to hearing and to the trader's own later decisions is not in this sizing, so of the two cells of five ticks or fewer that are ahead on every design day (3 ticks +1,562, 5 ticks +2,300) the larger is taken. Second arm, reported alongside: wait up to 20 ticks for a cost at or below the 35% point (+3,544, 8 of 8, worst day +24). Thresholds frozen from days 22–29 (median: CARROT 2.75, POTATO 2.25, BROCCOLI 3.25, basket 6.0, futures 3.0, 2.5, 3.25).

**Test, written before days 30–36 are read.** The same sizing on days 30–36 with the frozen thresholds (`--days 30-36 --cut-days 22-29`). The first arm passes if it saves at least 1,000 a day and is ahead on at least 5 of 7 days. Only if it passes is the rule built into a copy of the entry and replayed, which is the real test because the sizing does not model hearing. Day 37 is then sized once as a description (Day 38's book is not in the cache this script reads).

**Result of the sizing on days 30–36, one run with the frozen thresholds** ([`patient-size-test.csv`](results/patient-size-test.csv)): the first arm saves +2,465 a day and is ahead on 7 of 7 days (worst day +1,290), so it passes. The second arm saves +5,137 a day, ahead on 6 of 7 (worst −229). The pattern of the whole table repeats: the cheapest tenth loses, the median wins, longer waits win more.

**The trader, and its test written before it is run.** [`harvest_listen_v1_patient.py`](../../../strategies/forward-test/harvest_listen_v1_patient.py) is the entry plus a rule close to the first arm: any take the listening rule asks for from a position inside the limits (a build, a top-up, or going home after a player or a jump) waits while the tick is dearer than its group's frozen median cost, for up to 5 ticks from the first tick of the run wanting it; after that every tick of the run takes. A tick with one level on a side takes at once. Jump takes and any take from the full limit never wait. Unlike the sizing, the clock is per run, not per lot. With `PATIENT = 0` it takes the entry's code path. Comparator the entry in the local replay, days 22–36 and Days 37 and 38 with live arrivals. **Pass rule:** fill logs equal the entry's on days 22–36 with `PATIENT = 0`; ahead of the entry on days 30–36 by at least 1,000 a day and on at least 5 of 7 days; and not behind the entry on Days 37 and 38 taken together. Days 22–29 are reported as the design block. If it passes it is a candidate for the exchange's own backtests, which need Marco's signed-in page; a submission needs his request.

**Result of the replay: it passes, by a small margin that one day carries** ([`patient-replay.csv`](results/patient-replay.csv); `replay_named.py` on days 22–38 for both files).

| A day | Entry | Patient takes | Difference | Days ahead |
|---|---:|---:|---:|---:|
| Days 22–29 (design) | 97,663 | 99,761 | +2,098 | 6 of 8 |
| Days 30–36 (test) | 84,091 | 85,508 | **+1,417** | 6 of 7 |
| Day 37 | 5,572 | 7,026 | +1,454 | |
| Day 38 | 46,732 | 51,020 | +4,288 | |

Against the pass rule: fill logs with `PATIENT = 0` equal the entry's on all 17 days; days 30–36 are ahead by 1,417 a day on 6 of 7 days (the rule asked 1,000 and 5); Days 37 and 38 are both ahead. Over the 15 bot days the gain is +1,780 a day (standard error 674, ahead on 12, median +1,473), about 2% of the day's result, 91% of the paper sizing on the design days and 57% on the test days: spot +1,059, basket +263, futures +458. The worst day is day 31 (−3,284) and the best day 27 (+6,998), so single days swing by more than the mean; in the test block day 34 is +6,846 of the block's +9,920 and the other six days average +512. The rule takes about 2% fewer lots (15,419 against 15,673 a day), hears the trusted bots as often (206 against 206 fills a day) and is filled on as many resting lots on bot days (9,355 against 9,352; 13,650 against 13,850 on Day 38, where the arrivals are the live entry's own fills). No local CPU difference could be measured (27.7 against 27.1 microseconds on day 30 in three alternating runs by the reviewer). Day 37 sized on paper, as promised above: +1,146 on 2,915 lots (the reviewer's run of the script).

**Where the gain comes from (the reviewer's decomposition, 15 bot days, from the two fill logs and the cached books).** On the 13,062 lots a day that both files take, the candidate pays 0.16 less a lot: +2,100 a day, positive on 15 of 15 days. It gives back 1,110 a day in drift while waiting (mean wait 1.8 ticks). Another +1,050 a day comes from 238 lots a day it never takes, because a resting fill during the wait made the take unnecessary; that is not a cheap-tick effect and the sizing had not shown it. Those mechanical parts together are +2,040 a day (standard error 436, positive on 13 of 15 days). The rest, −325 a day with a standard error of 635, is position differences apart from the wait, and it decides the single days. Controls the reviewer ran, none of them a proposal: every take waiting 2 ticks whatever the cost makes −818 a day against the entry, 5 ticks −31, and the rule inverted (wait while cheap) −2,160, so it is the choice of tick that pays, not the delay.

**The exchange's own backtests** ([`patient-official.csv`](results/patient-official.csv); queued from Marco's signed-in page on December 8, about 10:20 PM ET; the page rebuilt the file from the saved entry and checked its SHA-256, `9cc00d6b…9416d1`, before sending; nothing was saved as a draft or submitted). Seventeen runs, no error line, CPU 30 to 38 microseconds a call against the entry's 32.5 to 34.8.

| A day, the exchange's bot-only backtests | Entry | Patient takes | Difference | Days ahead |
|---|---:|---:|---:|---:|
| Days 22–29 | 112,154 | 112,958 | +804 | 3 of 8 |
| Days 30–36 | 94,875 | 96,875 | **+2,000** | 6 of 7 |
| Day 37's book, no players | 46,573 | 49,124 | +2,551 | |
| Day 38's book, no players | 90,357 | 89,128 | −1,229 | |

Over the 15 bot days it is +1,362 a day (standard error 813, ahead on 9). The official numbers agree with the replay in size and are no firmer: about one to two thousand a day.

**What this is and is not.** A small mechanical saving on the spread bill, not a forecast. The part that is steady is the price: 0.16 a lot less on the lots both files take, every day. The day-to-day result is decided by position differences many times larger than the saving, so the test block alone is 1.3 standard errors from zero in the replay (sign-flip p 0.16 one-sided; all 15 bot days p 0.008) and 2.5 in the exchange's backtests. Days 30–36 have been the test block for several earlier sections, so they are not fresh. **Not submitted; the entry is unchanged.**

**Review.** A second Claude agent (same model, separate context) on 848e1ac. Read and tested: the diff (two constants, two attributes and one block in `_act`; no look-ahead); its own re-implementation of the rule agreed with the candidate on every tick of the 17 real day-runs and 27 perturbed ones (dropped levels, one-sided and crossed books, positions at the limit), with no limit breach and no crossing of our own quotes; the longest wait is 5 ticks. Rerun: the three replays (every column equal, fills with the rule off byte-equal to the entry's) and both sizing tables. Independent: the sizing queue (equal to the decimal), the thresholds (its medians equal `CUT`), the decomposition and controls above, and that no candidate fill is one the entry's fill model would not give. Behaviours it noted that are now in the description: going-home takes wait too; after 5 ticks the run takes on every tick; a missing book restarts the clock (never happens on these days). No choice visibly made after the test data. Not checked: the exchange's backtests, whether the bots refill the tick after a take, Days 37 and 38 decomposed, the second arm as a trader. Its corrections are applied above; scripts in [`scripts/review9/`](scripts/review9/), summary in [`review9.csv`](results/review9.csv). **Question for the next reviewer:** on Day 39's files, is the candidate's price on the lots both files take again about 0.16 a lot better, and do cheaper price, drift and lots not taken sum to a gain?

## 28. Front quotes and options: closed on evidence already in hand

**Front quotes** (a second one-lot quote nearer the mid, proposed in section 17 for live days and never tested). The reason for it was that players quoting tighter might take the trusted bots' fills away from us. Day 38 says they do not: the one-lot quotes one tick inside the bots heard the trusted bots 371 times (section 21), more than on a bot day. What a tighter quote would add is fills from players, and the mechanism note's section 19 measures those: when Attis, Susie, Thomas and Frank hit our quotes on Day 38 they were ahead 0.9 to 3.9 a lot after 500 ticks, and across all players' quotes in the crops the inner two thirds of the spread lost on both live days. Bot days cannot test it either (section 17: tighter quotes hear no more B45). Not built.

**Options.** We quote none since Day 38. The same section 19 table sizes what is there: takers of the bots' option quotes were ahead +24 and +21 thousand after 500 ticks on the two live days, all players together, and quotes in the innermost third of the option spread kept +15 and +11 thousand, again all players together, while the outer third, where our Day 37 quotes sat, lost 8 and 11 thousand. Our share of either pool would be a few thousand a day at best, against the 21.6 thousand the option quotes lost on Day 37 to one player. Not built.

## 29. Day 39, the second live day of listen v1 with the jump rule: +17,026, fifth of eight

**Kind of work:** a description of one live day, read at the scheduled check-in half an hour after the run. It is not a test and nothing is fitted to it. Author: Claude (Fable 5.2), December 9, 2026. Entry: `harvest_listen_v1_jump.py`, revision 9150e94, unchanged: before reading the result, the exchange's account record was checked and the saved draft still has SHA-256 `f5ffac6d…2e63a0` (20,285 bytes) with the submission record of December 7, 10:59:05 PM. Marco did not answer the card that offered the patient-takes copy (section 27) before the run, so nothing was submitted and the card was withdrawn afterwards. Data: Day 39's own fills and books, read inside the signed-in exchange page with [`scripts/day39_page.js`](scripts/day39_page.js); the files were not in the workspace when this section was written; they came in later the same afternoon with Marco's permission, and **the registered checks are scored in [section 30](#30-day-39-traced-back-and-futures-that-defer-to-the-spot-side-the-test-written-before-the-trader-is-run)**. Not reviewed by a second agent.

### Result

The exchange's result is **+17,026.40, fifth of the eight entrants**, on 31,851 lots, with no errors and no rejected orders. The others: Susie +138,142, Attis +115,798, Frank +76,506, Thomas +52,841, Arien +11,811, Jerry +2,301, Buju −50,687 ([`results/day39-leaderboard.csv`](results/day39-leaderboard.csv)). Over all counted days Marco is sixth of thirteen at +51,118. The next run is Day 40 on Monday, December 14, at noon Eastern.

| Product group | Day 39, live | Day 38, live | Same file, bot days 22–36, mean a day |
|---|---|---|---|
| Basket | +23,677 | +22,899 | +24,817 |
| CARROT spot | +9,353 | +6,044 | +8,184 |
| BROCCOLI futures | +6,626 | +6,031 | +13,645 |
| BROCCOLI spot | +1,672 | −1,757 | +4,597 |
| CARROT futures | −3,265 | +28,619 | +23,680 |
| POTATO spot | −6,285 | −13,515 | +13,705 |
| POTATO futures | −14,814 | −2,986 | +15,445 |

By symbol: [`results/day39-official-by-product.csv`](results/day39-official-by-product.csv). The basket and CARROT spot are again at their bot-day level. The day was lost in the futures: all five POTATO futures lost between 2.2 and 3.7 thousand each, held short at the close, and CARROT futures went from +28.6 thousand on Day 38 to −3.3 thousand.

### The parts, at last midpoints

Marked at each product's last midpoint the day comes to +15,007 (the exchange marks futures at its own fair value, which accounts for most of the 2 thousand difference). [`results/day39-by-family.csv`](results/day39-by-family.csv):

| Part | Day 39 | Day 38 | Bot days 22–29, a day |
|---|---|---|---|
| Positions (what is left after the two lines below) | +54.8k | +77.4k | +122.7k |
| Spread paid on lots we took | −60.8k on 18,748 lots | −56.5k on 16,461 | −49.1k |
| Edge at the fill on lots that came to our resting quotes | +20.9k on 13,103 lots | +24.3k | about +20k |

The spread bill and the resting income are where they were. What fell is what the positions earned: +35.6 thousand in the basket, +14.3 in CARROT spot, +10.5 in BROCCOLI futures, +4.5 and +4.3 in BROCCOLI and POTATO spot, and **−12.1 thousand in POTATO futures and −2.2 in CARROT futures**. Section 30 splits it with the replay: the positions earned +71.0 thousand in the crops and basket while a side was set, a bot day's worth, and −2.2 thousand in the futures.

### What the quotes heard

- **Trusted bots: 362 fills** on our quotes (B45 68, B16 86, B04 94, B29 58, B47 56), against 371 on Day 38. In the spot products and the basket they led again: after a B45 fill CARROT had moved its way by 13.4 at 500 ticks (right 93% of 15), BROCCOLI by 8.6, the basket by 24.5; B16 the basket by 49 (92% of 13). POTATO was again the exception for B45 (−2.5 at 500 on 22 fills; Day 38 −5.7), though B16 and B04 led there by 2 to 5 ([`results/day39-leads.csv`](results/day39-leads.csv)).
- **B47 did not lead the futures today.** After its 56 fills on our futures quotes the price had moved its way by −0.8 (CARROT), −4.4 (POTATO) and −0.3 (BROCCOLI) at 500 ticks, right 40 to 50% of the time. On Day 38 its CARROT futures fills led by 31.8 at 1,000 ticks. The futures groups listen to B47 alone, and they are where the day's loss is. This is one day and 14 to 22 fills a crop; on bot days the futures groups earn 13 to 24 thousand a day a crop from it (the table above). At its own horizon of 1,000 ticks it was no better in two crops: CARROT futures −1.1 (right on 5 of 15 fills), POTATO futures −4.4 (7 of 13), BROCCOLI futures +11.9 (13 of 22). Both CARROT and POTATO fell about 10% over the day (CARROT 1,035 to 931, POTATO 654 to 582, in steps), and nine of B47's fourteen POTATO futures fills were buys. So on this day B47 was wrong in POTATO and CARROT futures, not merely cut short.
- **Players took 7,447 lots from the one-lot quotes** (Attis 2,592, Frank 1,931, Susie 1,760, Thomas 776, Buju 318): +8.9 thousand at the fill, **−18.5 thousand 500 ticks later**. Day 38: 8,220 lots, +11.8 and −23.2 thousand. The bots' 5,656 lots: +12.0 thousand at the fill, +0.7 thousand at 500. Per lot at 500 ticks, from our side: Susie −4.5, Thomas −4.6, Attis −1.7, Frank −1.7 ([`results/day39-by-counterparty.csv`](results/day39-by-counterparty.csv)). Same picture as on both earlier live days: the players' lots on our quotes are the part that loses.
- **Our takes met bots almost every time** (18,408 of 18,748 lots from the book makers B02, B03, B09 and B11); among players it was mostly Buju (230 lots) and Arien (34) who rested where we took.

### The jump rule

BROCCOLI jumped eight times (−23.5, −38, +38, +27.5, −21.5, −30, −19.5, +32.5). B33 traded on our BROCCOLI quote two ticks before four of them, and **the rule fired on those four and was right four times**: 163, 129, 129 and 58 lots, ahead by 5,147, 2,742, 3,079 and 1,454 at the next midpoint, **about +12.4 thousand** in all ([`results/day39-jumps.csv`](results/day39-jumps.csv)). Of the other four jumps, B33 reached our BROCCOLI quote only one tick ahead for two (too late to act) and traded only on our basket quote before two (not a trigger). B33 made four more basket fills with no jump after them and no BROCCOLI fill without one, so the rule had no false alarm. Day 38: two firings, both right, +2.2 thousand. Section 20's caution that the rule might rarely fire with players present has not held on either day.

### The exchange's board "without" three players

The account record now carries a second board, labelled as the standings **without Attis, Susie and Kevin** over the nine live days of the three rounds (1–3, 19–21, 37–39). On it Marco has **+140,507** against the actual +51,118, fourth of ten behind Frank (+494,335 against an actual +241,132), Thomas (+270,575 against +187,642) and Derrick. The record does not say how it is computed. If it is a rerun of those days without the three (which is what totals that differ per player suggest), then on Days 37 to 39 their presence cost this account about 89 thousand, 30 thousand a day, and Frank about 250 thousand. That is the exchange's own estimate of a quantity sections 21 and 24 could only describe.

### What this day does not change

One live day at +17 thousand after one at +45 thousand, with the same file. Nothing here was predicted beforehand except by the registered checks, which wait for the files. Section 30 answers both questions it raised. While B47's side was set the futures made −2.2 thousand, against a bot-day mean of +51 thousand (median +37 thousand); B47 was wrong in POTATO futures (−8.0 thousand) and on the ticks when the spot side disagreed, and most of the futures' −14 thousand in the replay is spread. Both the slow exit and the patient-takes copy were ahead of the entry again.

## 30. Day 39 traced back, and futures that defer to the spot side (the test, written before the trader is run)

**Kind of work:** Marco asked, after Day 39, to "back track gains and losses and see if we can find edges we previously missed". Author: Claude (Fable 5.2), December 9, 2026. The account of the day comes first; then two ideas that the account suggested, each sized on design days only with its test written here before its trader was run on any day (commits 296f61f and 02819c5). Day 39's four files came into the workspace at 1:24 PM Eastern with Marco's permission (SHA-256 in `/mnt/project-files/day39/SHA256SUMS.txt`, kept out of the repository).

**The idea, and where it came from.** On Day 39 the futures lost in three long stretches where B47 had them long while the same crop's spot side, set by the other trusted bots, was short (section 29). The entry sets a crop's spot side and its futures side from different voices and never compares them. Day 39 suggested the idea, so Day 39 can only describe it.

**Sizing on design days 22–29** ([`scripts/conflict_size.py`](scripts/conflict_size.py), the entry's replay with a probe that changes nothing; `results/conflict-design.csv`). What each futures group's position made, a day, split by the state of the same crop's spot side:

| Futures side | Spot side agrees | Spot side not set | Spot side set against | Days negative when against |
|---|---|---|---|---|
| set | +30,250 | +25,231 | +230 | 6 of 8 |
| lapsed (position held) | +6,182 | −1,110 | −5,939 | 7 of 8 |

The futures earn their money when the spot side agrees or is silent. When the spot side is set against them they earn nothing while their own side is set and lose about 5.9 thousand a day once it has lapsed. The spot side is not hurt the other way round: spot positions set against the futures side still made +13,354 a day (0 of 8 days negative). So when the two disagree, the spot voices are the ones to believe. This is position money only; acting on it costs spread.

**The trader.** [`harvest_listen_v1_agree.py`](../../../strategies/forward-test/harvest_listen_v1_agree.py) is the entry with one switch, `AGREE`; `AGREE = 0` sends the entry's orders. When a crop's spot side is set against its futures (the futures' side, or the sign of their net position when that side has lapsed): `AGREE = 1` stops the futures building or topping up that way and keeps the position; `AGREE = 2` takes the futures flat. Groups a followed player leads are left alone.

**The test, written before any run of this file.** Comparator: the entry (9150e94) in the same local replay, with the same arrivals.
1. `AGREE = 0` must give the entry's fills exactly on days 22–29.
2. Design days 22–29 choose between `AGREE = 1` and `AGREE = 2`: the one with the larger mean gain over the entry. If neither gains 1,000 a day, the idea stops there and days 30–36 are not read for it.
3. Test days 30–36, the chosen value only: **pass** if it is ahead of the entry by at least 1,000 a day on average and on at least 5 of the 7 days.
4. Days 37 and 38 are reported as live checks; Day 39, which suggested the idea, is reported and cannot count.
5. If it passes, the exchange's own bot-only backtests of days 22–36 are run from the signed-in page, and a second agent reviews the same commit. Nothing is submitted without Marco's request.

**Second idea, written before its file is run: futures that also hear the spot voices.** The same table says the futures earn when the spot side agrees, and the mechanism note's oracle study found that one B45 fill on a crop predicts that crop's futures too (+4.4 near, +4.1 far at 200 ticks, section 5). [`harvest_listen_v1_spotfut.py`](../../../strategies/forward-test/harvest_listen_v1_spotfut.py) adds one constant, `SPOT_W`: a crop's futures confidence becomes B47's tally plus `SPOT_W` times that crop's spot confidence. `SPOT_W = 0` is the entry. The test has the same shape as the first: `SPOT_W = 0` gives the entry's fills on days 22–29; design days 22–29 choose between 0.5 and 1.0 (the larger mean gain over the entry; below 1,000 a day the idea stops); test days 30–36 **pass** at 1,000 a day or more on average and ahead on at least 5 of 7; Days 37 and 38 reported, Day 39 reported and not counted.

**Result of the first idea: failed.** `AGREE = 0` gave the entry's fills exactly on days 22–29. Design days: `AGREE = 1` +1,809 a day (5 of 8), `AGREE = 2` −24,239 a day (going flat pays the spread back and more), so `AGREE = 1` was chosen. **Test days 30–36: −327 a day, ahead on 4 of 7 (SE 1,488). Fails.** The reviewer found that in conflict the jump rule's BROCCOLI futures lots are kept instead of handed back (the group reads as having no side, so `_jump` treats it as player-led and `_sides` then releases it); with that one interaction removed the arm makes +343 a day on 30–36, ahead on 5 of 7, still short of 1,000 a day, so the verdict stands, but the "4 of 7" depends on it. Live days: Day 37 equal to the entry, Day 38 −5,228, Day 39 +161. Not stopping new futures building against the spot side does nothing for a futures position that was built before the spot side turned, and Day 39's losing longs were of that kind.

**Result of the second idea: failed.** `SPOT_W = 0` gave the entry's fills exactly on days 22–29. Design days: 0.5 +4,820 a day (4 of 8, SE 3,994), 1.0 −4,865, so 0.5 was chosen. **Test days 30–36: +3,400 a day but ahead on only 4 of 7 (SE 3,518; +696 without day 33). Fails the rule.** Live days: Day 37 +88, Day 38 −5,640, Day 39 −3,106. Table: [`results/spot-futures-arms.csv`](results/spot-futures-arms.csv).

**What stands.** The disagreement repeats where the futures' own side has lapsed: positions held against the spot side lost 5,939 a day on design days (7 of 8 negative) and 5,463 on test days 30–36 (5 of 7). While the futures' side is still set the evidence is mixed: +230 a day on design days, −3,866 on test days (4 of 7), and on Day 39 the futures made −18,148 while set against the spot side ([`results/conflict-test.csv`](results/conflict-test.csv), [`results/conflict-day39.csv`](results/conflict-day39.csv)). Two simple rules could not turn it into money after the spread. A rule that lowers the futures' size while the two disagree, or one that exits only positions built before the spot side turned, has not been tried; either would need a new test written first.

### The account of Day 39, part by part

[`scripts/backtrack.py`](scripts/backtrack.py) runs the entry in the local replay with a probe that changes nothing and keeps section 22's split per product group, for days 22–39 ([`results/backtrack-groups.csv`](results/backtrack-groups.csv)), and lists every stretch from a side being set to the next one on the live days ([`results/backtrack-stretches.csv`](results/backtrack-stretches.csv)). The replay puts Day 39 at 18,633 against the real 17,026.

| Part, thousands | Day 39 | Day 38 | Bot days 22–36, mean | Day 39 against a bot day |
|---|---|---|---|---|
| Positions while a side is set: crops and basket | +71.0 | +67.8 | +70.4 | +0.6 |
| Positions while a side is set: futures | −2.2 | +47.5 | +51.0 | **−53.2** |
| Position left behind after a lapse, first three half-lives | +10.9 | −10.4 | +7.6 | +3.4 |
| Position left behind, after that | −18.4 | −25.7 | −12.7 | −5.7 |
| Lots that came to the resting quotes while no side was set | −11.1 | −10.7 | −0.2 | −10.9 |
| Our own takes while no side was set (mostly the jump rule) | +7.1 | +9.6 | +2.9 | +4.2 |
| Spread paid on takes | −59.2 | −55.1 | −49.6 | −9.6 (basket −7.5) |
| Edge at the fill, bots on our quotes | +11.7 | +12.1 | +20.1 | −8.4 |
| Edge at the fill, players on our quotes | +8.8 | +11.6 | 0 | +8.8 |
| Futures close marks | 0 | 0 | +2.0 | −2.0 |
| **Total** | **+18.6** | **+46.7** | **+91.3** | **−72.7** |

Read: in the crops and the basket the signal earned what it earns on a bot day. Against the bot-day mean, almost three quarters of the gap is the futures' positions while a side was set; that mean is lifted by day 23 (+165 thousand), and against the median bot day (+37 thousand) the share is about two thirds. While set, the futures as a whole made about nothing; the loss was POTATO (−8.0 thousand) and the ticks when the spot side disagreed (−18.1 thousand). The rest is what players cost on every live day: the bots that used to fill our resting quotes are replaced by players whose lots lose after the fill (−18.5 thousand at 500 ticks, section 29), the lots that arrive while no side is set lose 11 thousand, and the basket pays 7.5 thousand more spread than on a bot day (3,000 lots taken against 1,719).

The futures' three worst stretches: POTATO futures long from tick 1,574 to 3,572 while their price fell from 619 to 580 (−9.0 thousand), CARROT futures long from 227 to 2,964 while it fell from 973 to 926 (−8.3 thousand), POTATO futures long from 6,852 to 8,168, 571 to 543 (−5.3 thousand). The best stretch of the day was also in the futures: BROCCOLI futures short from 508 to 3,920 (+7.7 thousand).

### The checks registered for Day 39, scored

| Where | Check written before the day | Day 39 | Verdict |
|---|---|---|---|
| Section 22 | The entry's replay within 10,000 of the real total | 18,633 against 17,026 | holds |
| Section 22 | `OUT` 1/8 ahead by 5,000 or more = support; behind = against | +3,339 (21,972) | neither; `CLOCK` 1,000 +14 |
| Section 22 | Lots on the resting quotes while no side is set below −1,880 | −11,090 | holds |
| Section 22 | Position left behind loses after three half-lives | −18,373 | holds |
| Section 23 | The slow-exit file against the entry (no rule; reported) | +3,501 (22,134) | ahead on all three live days (+1,914, +7,350, +3,501); −6,555 a day on bot days |
| Section 24 | A 10-tick delay at least matches no delay | 38,580 against 57,397 | **fails**: the gain from waiting seen on Days 37 and 38 did not come back |
| Section 27 | Price on the lots both files take again about 0.16 a lot better | 0.163 on 13,268 lots (+2,160) | holds; the copy +1,451 (20,084); ahead on all three live days (+1,454, +4,288, +1,451) |
| Mechanism 19 | Takers at the bots' quotes ahead after 500 ticks in all four families | crops +2.19 a lot, basket +8.68; futures −0.18, options −2.26 | **fails** in futures and options |
| Mechanism 19 | Resting side inside the spread below +70 thousand at 500 ticks and at the close | −4.5 and −144.8 thousand | holds |
| Mechanism 19 | Who fills our takes among players | Buju 230 of 300 lots (Arien 34, Attis 18) | same as Day 38 |
| Mechanism 19 | Only-print share of crop fills, players against bots | Attis 45%, Frank 43%, Susie 30%; bots 15% | same as Day 38 |

Tables: [`results/exits-live-day39.csv`](results/exits-live-day39.csv), [`results/spread-lag-day39.csv`](results/spread-lag-day39.csv), [`results/patient-day39-decompose.csv`](results/patient-day39-decompose.csv), and the mechanism note's `results/makers-takers-*-day39.csv`.

**Review of section 30.** A second Claude agent (same model, separate context) on 9d875bf, scripts in [`scripts/review10/`](scripts/review10/). Rerun with the same code, byte for byte or to 0.1: the entry, `AGREE = 1` and `SPOT_W = 0.5` on days 30–39 (the arms table), both switches at zero equal to the entry's fills on days 22–29, `backtrack.py` on Day 39 (its parts add up), the patient-takes decomposition, the delay table, the conflict table on days 30–36, and all six maker and taker tables. Independent, from the raw files with its own code: Day 39's spread (−60,767 on 18,748 lots), resting edge (+20,941.5 on 13,103; bots +12,038.5, other names +8,903), other names' lots −18,527.5 at 500 ticks, the day at last midpoints +15,007, and the futures' money while a side was set rebuilt from the real fills (−2,446.5 against the replay's −2,192.5; against the spot side −18,181.5). It confirmed the tests were committed before the results. Not rerun: the `OUT` 1/8 and slow-exit figures. Corrections applied above: the jump interaction in `AGREE = 1`; the bot-day median beside the mean; "set against the spot side" is mixed evidence, the lapsed case is not; section 29's closing sentence. A further point on the delay check: 12.0 of its 18.8 thousand shortfall is BROCCOLI futures, where the jump rule fired four times; in CARROT and POTATO a 10-tick delay was about neutral. The verdict follows the registered rule either way.

### What this means for the next run (Day 40, Monday, December 14)

No new edge passed. Two files have now been ahead of the entry on all three live days: the patient-takes copy (section 27), which also passed its bot-day test and the exchange's backtests (+1,362 a day over 15 bot days), and the slow exit (section 23), which costs 6.6 thousand a day when no players are present. The patient-takes copy remains the one candidate with a passed test. Nothing has been submitted.

## Handoff

- **Author:** Claude (Fable 5.2), thread "Rebuild strategy from first principles". **Review:** a second Claude agent (same model, separate context) made an independent calculation of section 5 from the raw files, reran the author's code, and spot-checked `results/horizons.csv` for B45 and B47; it read, and did not recalculate, sections 2, 4, 6 and 7. Its findings are in section 5 and `results/review.csv`. Its proposed next test: official backtests of days 29 and 33 with the rule logged on paper inside the engine and one real order for the displayed size, compared with `follow.py` on that run's own fill export.
- **Review of sections 12–14:** a second Claude agent (same model, separate context) on 87b5d27. Independent calculation: R0, W1, W3, W4, X1 and X2 at one look-ahead on all 15 days (largest difference 0.5 once the fading sum is written the same way), the Day 37 leads, episode counts and exact sign-flip *p* values of the four seeded families, and its own placebo for W1. Rerun: all 12 result tables of those sections, byte for byte. Read only: W2, G1, S1, S2, C1, the agreement table and section 12. Not checked: sections 11 and 15, the bootstrap intervals, the price cache against the raw files. No look-ahead found; an exit never adds to a position. Its corrections are marked in sections 12–14; its scripts are in `scripts/review2/` and its table is `results/review2.csv`. One knife-edge it found: a single fill puts a tally at exactly the threshold one half-life later, and whether that tick counts as beyond it depends on floating-point rounding; with a strict threshold rule v0 moves by +55 and −11 a day. One fault it found in `luck37.py`'s first table (a one-cluster sign flip reported 0.0 instead of 0.5) is fixed. **Sections 11, 15, 16 and 17 have not been reviewed by a second agent.**
- **Day 39 traced back and the futures tests (section 30):** author Claude (Fable 5.2); reviewer a second Claude agent on 9d875bf (`scripts/review10/`). Entry 9150e94; arms `harvest_listen_v1_agree.py` and `harvest_listen_v1_spotfut.py` as committed in 296f61f and 02819c5, with their tests. Days: design 22–29, test 30–36, live 37–39 (Day 39's files with `HARVEST_DAY39`, out of the repository). Commands, from this folder: `python3 -I scripts/replay_named.py ../../../strategies/forward-test/harvest_listen_v1_agree.py --days 22-29 --set AGREE=1 --out A.csv` (and `AGREE=0`, `AGREE=2`; `--days 30-36` and `37-39` for `AGREE=1`), the same for `harvest_listen_v1_spotfut.py` with `SPOT_W=0.5` and `1.0`, the entry with `harvest_listen_v1_jump.py`; `results/spot-futures-arms.csv` is the `total` column of those outputs side by side. `python3 scripts/backtrack.py --days 22-39 --out DIR`; `python3 scripts/conflict_size.py --days 22-29` (and `30-36`, `39`); `python3 scripts/exit_study.py --days 39`; `python3 -I scripts/spread_bill.py --days 39`; `python3 -I scripts/review9/decompose.py ENTRY_FILLS PATIENT_FILLS --days 39`. Limitations: one live day; the local replay is not the exchange's engine. **Question for a reviewer:** does a futures size that halves while the spot side disagrees (not tried) keep the position money without the spread bill?
- **Day 39 live result (section 29):** author Claude (Fable 5.2); no second-agent review. Entry 9150e94, verified unchanged in the exchange's account record before the result was read. Data: Day 39's fills and books read in the signed-in exchange page, not saved. Command: in that page, `await read39(39)` from `scripts/day39_page.js`, which returns the strings behind `results/day39-by-counterparty.csv`, `day39-by-family.csv`, `day39-jumps.csv` and `day39-leads.csv`; `day39-official-by-product.csv` and `day39-leaderboard.csv` are the exchange's own figures. Limitation: no port of the listening state, so no split of the positions' result by side set and held; the registered Day 39 checks are not scored until the files are in the workspace. **Question for a reviewer:** B47 did not lead POTATO or CARROT futures on Day 39 at 500 or 1,000 ticks while both crops fell about 10%; on bot days, does B47's lead also fail on the days with the largest one-way move, or is this particular to a day with players?
- **Day 38 live result (section 21):** author Claude (Fable 5.2); no second-agent review. Entry 9150e94. Data: Day 38's files read in the signed-in exchange page, not saved and not in the repository. Command: in that page, the functions of `scripts/day38_page.js` in order (`await load38(38); replay38(); tables38(); jumps38();`), which reproduce `results/day38-by-counterparty.csv`, `day38-by-group.csv`, `day38-leads.csv`, `day38-scorecard.csv` and `day38-jumps.csv`; `day38-official-by-product.csv` and `day38-leaderboard.csv` are the exchange's own figures. Limitations in the section. Question for a reviewer: does the JavaScript port of the listening state in `replay38` match `harvest_listen_v1_jump.py` line for line, in particular the order of fading and adding, and the `led` and "return home" cases?
- **Slow exit candidate (section 23):** author Claude (Opus 5.5). Candidate `harvest_listen_v1_slowexit.py` at 3816618, comparator the entry at 9150e94. Days: bot-only 22–36 locally and in the exchange's backtests, Days 37 and 38 locally with live arrivals and in the exchange's bot-only backtests of their books. Commands: `python3 -I scripts/replay_named.py ../../../strategies/forward-test/harvest_listen_v1_slowexit.py --days 22-38 [--set "OUT=0"] --fills DIR`; the official runs were queued from the signed-in exchange page and cannot be repeated from the repository. Reviewer: a second Claude agent on 040594a, scripts in `scripts/review6/`. **Question for the next reviewer:** on Day 39's files, does the slow exit beat the entry, and is the gain in exits the bots' own confidence called for?
- **Temperature lean (section 25):** author Claude (Opus 5.5). Sizing only: `python3 -I scripts/lean_size.py --days 22-29` writes `results/lean-size.csv`. Not built, not reviewed.
- **Spread bill (section 24):** author Claude (Opus 5.5). Entry 9150e94 in the local replay with live arrivals on Days 37 and 38. Days: 22–29 (design, the only block used for the reading), 37 and 38 (described). Command: `python3 -I scripts/spread_bill.py --days 22-29,37,38` writes `results/spread-lag.csv`, `results/spread-episodes.csv` and `results/spread-resting.csv`. No rule was proposed, so days 30–36 were not read. Reviewed by a second agent (end of section 24). **Question for the next reviewer:** does the 10-tick delay beat no delay again on Day 39's replay, and is the gain on live days in the first ticks after our own side changes or spread over the day?
- **Exit study (section 22):** author Claude (Fable 5.2). Variant file `harvest_listen_v1_exit.py` at d2a2f23, comparator the entry at 9150e94. Days: bot-only 22–29 (design) and 30–36 (test), Days 37 and 38 locally (Day 38's four files in `HARVEST_DAY38`, kept out of the repository); no official backtests (exchange tab unreachable). Commands, with `HARVEST_NPZ` and `HARVEST_FILLS` set as below: `python3 scripts/exit_study.py --days 22-29 --out DESIGN.csv`, the same with `--days 30-36`, `--days 37` and `--days 38`, then `python3 scripts/exit_summary.py DESIGN.csv TEST.csv DAY37.csv DAY38.csv`; `python3 scripts/replay_named.py ../../../strategies/forward-test/harvest_listen_v1_exit.py --days 22-37 --fills DIR` against the same for the entry shows equal fill logs with the switches off. Limitations in the section. **Review:** a second Claude agent (same model, separate context) on 1fbed90, with what it calculated independently, reran, only read and did not check listed under "22 review"; its scripts are in `scripts/review5/` and its table is `results/review5.csv`. It has not re-read the corrected text, and part 3 (Day 38) is unreviewed. **Question for the next reviewer:** does the probe's four-way split on Day 38 (−10,400, −25,745, −10,668, +9,631) reproduce from that day's fill log and price file without the probe, and how many of the lots behind the −10,668 came from players and how many from bots?
- **Jump rule (sections 19–20):** author Claude (Fable 5.2); reviewer a second Claude agent (same model, separate context) on 9150e94, with what it tested itself, recalculated and reran listed in section 20; its scripts are `scripts/review4/jump_tests.py` and `indep_jump.py`. Days: bot-only 22–36 locally and officially, Day 37's bot-only backtest officially, Day 37 locally. Commands: `python3 scripts/jumps_b33.py`; `python3 scripts/replay_named.py ../../../strategies/forward-test/harvest_listen_v1_jump.py --days 22-36 [--set "JUMP_LEVELS=1"] [--set "JUMP_BOT=None"] --fills DIR`, then `python3 scripts/jump_check.py DIR`; `python3 scripts/jump_official.py` for the pass rule from the exchange's figures. The official runs need the signed-in exchange page and cannot be repeated from the repository. **Question for the next reviewer:** on Day 38's fills, how many of that day's BROCCOLI jumps did B33 announce on our quote two ticks before, and whose quotes did it trade on the other times?
- **Build (section 18):** author Claude (Fable 5.2); reviewer a second Claude agent (same model, separate context) on f28f519, with what it recalculated, reran and only read listed in that section; fixed file 0b0028f, not re-read by the reviewer. Days: bot-only 22–36 locally and officially, Day 37 locally. Commands, with `HARVEST_NPZ` and `HARVEST_FILLS` set as below: `python3 scripts/replay_named.py ../../../strategies/forward-test/harvest_listen_v1.py --days 22-36 [--set "FLIP=-1"] [--out FILE.csv]`, `--days 37` for the live day; the reviewer's checks are `scripts/review3/fuzz.py`, `indep.py`, `paperrule.py`, `zed.py` and `led.py`. Official backtests need the signed-in exchange page and are not reproducible from the repository; their per-day results are in `results/listen-v1-official.csv`. **Question for the next reviewer:** on Day 38's files, how many of the trusted bots' trades would a one-lot quote one tick inside the best quote have received, against the number flow v5's quotes did receive?
- **Revision:** 32f4096 on `claude/project-thread-dzxxwn` (reviewed); the review record was added in the following commit.
- **Days:** bot-only 22–36 (round 3 zip in the private release); player days 1–3 and 19–21 (earlier-rounds zip); Day 37 (four files, kept out of the repository).
- **Commands:** `python3 scripts/build_cache.py OUT ROUND3_DIR FILLS_DIR [DAY37_DIR] [EARLIER_DIR]`, then with `HARVEST_NPZ=OUT` and `HARVEST_FILLS=FILLS_DIR`: `fair_now.py`, `oracles.py`, `tape_size.py`, `follow.py`, `day37.py`, `reliability.py`, `scorecard.py`, `players37.py`, `players37.py short`, `weights.py`, `luck37.py`, `exits.py`, `sides.py`, `ears_limit.py`, `ears_limit.py refill`, `repeats.py`, `sentinels.py`, `figures.py`. `FILLS_DIR` holds the fill exports of the saved official backtests (release assets of the basket-flow, edge-study, issue 6 and day-37-validation runs).
- **Question for the reviewer:** does `follow.py` use anything a trader could not know at the tick it acts (the fill at tick *t* is first acted on at *t*+1 against that tick's quotes), and do the per-day totals in `results/follow-per-day.csv` reproduce from the fill exports?
