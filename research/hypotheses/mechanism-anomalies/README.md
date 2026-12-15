# Mechanism anomalies: where the market departs from a naive model, and why

**Author:** Claude (lead agent), December 6–7. **Asked by Marco:** stop following flow as a pattern; think about how the market is built, plot distributions that are not simply normal or uniform, and work back from each oddity to its cause. **Status:** flow v5, the tripwire (section 6), passed its test and was submitted as the Day 37 entry at Marco's request on December 7 at 11:44 AM ET. **Day 37 live result (section 7): −11,232.** The basket made +8,715; the option quotes, unchanged since flow v1, lost 21,552, nearly all of it to one player. Flow v4 (section 5) gained about 4.7 thousand a day over flow v1 but missed its pass rule by one day. **Day 38 (section 18):** every check registered in sections 14, 16 and 17 was run once on Day 38's files; takes at the bots' quotes after dips paid again, futures takers followed the temperature forecast more than on Day 37, a take's size does not push the price at one tick (open beyond that), and spot CARROT's drift with temperature held on a fresh day. **Makers and takers (section 19):** on both live days the other entrants' money is in orders that cross to the bots' quotes (+260 to +492 thousand at the close); the resting side inside the spread kept −60 to +67 thousand, and when Attis and Susie hit our quotes they paid 0.9 to 1.6 a lot and were ahead 2.1 to 4.6 after 500 ticks. Reviewed.

**Days.** Discovery on bot days 22–29. Check on bot days 30–36, with the rule written down in section 4 before those days were read. The six player days were not used anywhere in this topic.

## Method

For each thing the exchange shows a trader, write down what the simplest model would give, plot what is actually there, and name the mechanism that would produce the difference. Then ask whether that mechanism leaves money for somebody who knows about it.

| What we see | Simplest model | What is there | Mechanism | Money in it? |
|---|---|---|---|---|
| Quote widths and sizes | One fixed width, or a bell shape | Flat ranges with half-weight ends, two layers | Two market-maker bots redraw width and size from a flat range every tick | No, but it says how to read fair value |
| One-tick price changes | Normal steps | Normal for CARROT and POTATO; BROCCOLI has about 7 jumps a day of 14 to 44 | A separate jump process inside the BROCCOLI price | Small: a sixth of each jump fades |
| Who trades with us | All takers alike | Every fill names the bot. Four big bots know nothing; five small ones trade ahead of moves | The simulation has noise traders and informed traders | Yes on paper: following them in the basket made about 9 thousand a day on days 22–29 and again on days 30–36 |

[Figures with expectations, alternatives and tests](../../plots/mechanism-anomalies/README.md)

## 1. Quotes and sizes come from flat ranges

On every tick each spot book holds exactly two bid levels and two ask levels. The bid-to-ask width of the inner pair is spread evenly over a short range, with the two end values half as common as the rest: 9 to 15 for the basket, 4 to 7 for CARROT, 3 to 6 for POTATO, 5 to 8 for BROCCOLI. The outer pair does the same over 21 to 29, 10 to 15, 8 to 12 and 11 to 17. Sizes are flat too: 3 to 8 and 8 to 19 lots for the basket, 6 to 18 and 15 to 36 for CARROT, 8 to 20 and 19 to 41 for POTATO, 4 to 12 and 10 to 26 for BROCCOLI. Days 30–36 give the same ranges. [Table](results/quote-structure.csv)

**Cause.** A flat histogram whose end bars are half height is what a number drawn evenly from a continuous range looks like after rounding to whole ticks. Two bots (the fills name them: B02 inside and B09 outside for the basket) each draw a width and a size afresh and place the quote around their own view of fair value. Nothing about the width or the size responds to recent trading.

**What it is worth.** Nothing directly: a flat draw carries no forecast. It confirms that the centre of each layer is that bot's view of fair value plus noise, which is why the mean of the two layers' midpoints is the best read of fair value (already used since flow v1). It also means the cost of crossing the spread changes from tick to tick by up to 3 for the basket for no reason, so a taker that is not in a race can wait for a narrow tick. That is not measured here.

Trade sizes on the tape are a staircase rather than one smooth curve: each taker bot has its own size range, and the tape is their mixture. [Table](results/tape-sizes.csv)

## 2. BROCCOLI jumps

CARROT and POTATO one-tick changes sit on a normal curve (excess kurtosis 0.1 to 0.2). BROCCOLI does not (486): it has 59 changes larger than 10 on days 22–29 and 52 on days 30–36, about 7.4 a day. They are 14 to 44 in size (mean 25 and 28), up and down equally often, and the wait between them is exponential with a mean near 1,200 ticks, which is what a process with no memory gives. Weather, pest alerts and the price path before a jump do not predict the time or the direction. The basket, BROCCOLI futures and BROCCOLI options all move in the same tick, so there is no slower contract to trade against. [Jumps](results/jumps.csv) · [linked contracts](results/jump-linked.csv)

**Cause.** A jump term added to BROCCOLI's hidden price. One bot, B33, trades only at those ticks and takes whatever stale quote is left: its trades are followed by 21 to 25 of price move within 5 ticks.

**What it is worth.** Part of each jump fades. The share of the jump still there is 0.87 and 0.86 after 50 ticks, 0.85 and 0.79 after 100 and 0.81 and 0.66 after 200 (days 22–29 and days 30–36, standard error 0.03 to 0.09). On a 25-point jump that is 3 to 8 points against a BROCCOLI spread of 5 to 8, seven times a day, with a limit of 40: a few hundred a day at best. The other side is a cost we already pay: B33 takes about 60 lots a day from our quotes at the jump tick, roughly 1.2 thousand a day, and a quote cannot dodge a jump it cannot see coming. [Fade](results/jump-decay.csv)

## 3. Every fill names the bot on the other side

The tape shows no names. Our own fills do: in the backtest's fill list and, while the trader runs, in `own_trades`, where the other side is a short code such as `B45`. Twelve official backtests of flow v2 showed 24 codes with fixed jobs:

| Job | Bots |
|---|---|
| Basket market makers | B02 (inner quote), B09 (outer quote) |
| Big spot takers | B07, B13, B21, B38 |
| Small spot takers | B04, B16, B29, B45 |
| BROCCOLI and basket, at jump ticks only | B33 |
| One-sided spot | B76 (only buys from us), B78 (only sells to us) |
| CARROT spot and CARROT options | B26 |
| Futures | B66, B67 (most of the volume), B19, B47, B75, B71 (only sells), B73 (only buys) |
| Options | B61 (most of the volume), B52, B57 |

A probe trader (flow v2's file with the basket quoted as in flow v1, and a logger added) recorded, for every fill on days 22–29, the bot and where the fair value went afterwards. "Move" below is the change in fair value in the direction the bot traded, per lot. [All rows](results/bot-markouts.csv) · [probe](scripts/probes/bot_markouts.py)

- **The four big takers know nothing.** They are 85% of the spot lots that take our quotes (91% in the basket), and the price moves slightly against them: −0.3 to −1.5 after 100 ticks, product by product. This is the crowd that pays our spread on bot days.
- **B45 is informed everywhere.** Crops +2.0 to +2.7 after 100 ticks (positive on 8 of 8 days) and still growing at 500 (+4.4 to +7.0); basket +10.0 after 100 and +24.7 after 500.
- **B29 is informed in the basket.** +8.7 after 20 ticks, +10.3 after 100, +21 after 500.
- **B47 is informed in futures.** +2.0 after 100, +6.9 after 500, positive on 8 of 8 days.
- **B16 and B04 are informed for a short while.** B16 crops +2.6 to +3.6 after 100 (8 of 8 days), B04 +1.6 to +1.9; both fade by 500.

**Cause.** This is the textbook way to build a simulated market: market makers, a crowd of noise traders and a few informed traders who can see where the hidden price is going. The earlier finding that "the bots' takers are uninformed" was the average over a crowd that is nine parts noise. The informed bots' advantage keeps growing for hundreds of ticks, which a stale quote cannot explain (the quote noise is only 1 to 3 wide), so they appear to know the direction of the hidden price, not only its current level.

**Why this is a mechanism and not a pattern.** The label is given by the exchange, not fitted. The test in section 4 uses a placebo: the same rule fed with the names of three noise bots.

## 4. Does following the informed bots pay after the spread?

### Days 22–29: per lot

A second probe marked each fill as if we had traded the same way one tick later at the bots' best quote, and measured the result 500 and 2,000 ticks on. This is after paying the spread. [All rows](results/bot-follow.csv) · [probe](scripts/probes/bot_follow.py)

| Bot and product | Fills | Lots | After 500 ticks | After 2,000 ticks | Days positive (500 / 2,000) |
|---|---|---|---|---|---|
| B45 basket | 116 | 423 | +18.7 | +22.0 | 5 / 5 of 8 |
| B29 basket | 113 | 320 | +14.3 | +23.3 | 6 / 5 |
| B45 POTATO | 136 | 915 | +4.4 | +11.0 | 6 / 6 |
| B45 CARROT | 204 | 1,363 | +3.5 | +2.3 | 6 / 4 |
| B45 BROCCOLI | 238 | 1,088 | +1.2 | +1.4 | 5 / 4 |
| B47 futures | 477 | 3,028 | +4.1 | +9.1 | 6 / 7 |
| B16, all four spot | 728 | 3,625 | −2.2 to +2.0 | −2.3 to +13.2 | mixed |
| B04, all four spot | 744 | 3,104 | −2.1 to −1.6 | −2.1 to +1.6 | mixed |
| Big takers (B07, B13), basket | 4,372 | 13,549 | −7.3 to −8.8 | −7.5 to −11.7 | 0 / 1 |

B45's crop trades also lead the basket: 1,000 ticks after a B45 fill in POTATO the basket had moved +52.7 per lot in the same direction, and +14.4 after one in CARROT.

### Days 22–29: as a rule

A third probe paper-traded a simple rule inside the official backtest: keep a running count of the informed bots' fills against us (+1 for each buy, −1 for each sell, fading with a half-life), and hold the full position in that direction once the count passes a threshold, entering at the bots' best quote. Six settings and one placebo were run together. P&L is per day, mean of 8 days with one standard error, and the number of positive days. [All rows](results/bot-paper.csv) · [probe](scripts/probes/bot_paper.py)

| Half-life, threshold | Basket | CARROT | POTATO | BROCCOLI |
|---|---|---|---|---|
| 150, 0.5 | +4,410 ± 3,387 (6/8) | −1,395 (2/8) | +2,788 (5/8) | −2,190 (2/8) |
| 150, 1.5 | +6,998 ± 2,842 (7/8) | +2,655 (6/8) | +3,812 (6/8) | −495 (4/8) |
| 500, 0.5 | +5,835 ± 2,831 (6/8) | +1,155 (4/8) | +6,750 (7/8) | −1,670 (3/8) |
| **500, 1.5** | **+8,265 ± 3,769 (6/8)** | **+2,785 (6/8)** | **+4,138 (7/8)** | +5 (4/8) |
| 1,500, 0.5 | +7,020 ± 2,720 (7/8) | +2,075 (6/8) | +5,400 (7/8) | +380 (3/8) |
| 1,500, 1.5 | +7,710 ± 3,228 (6/8) | +3,765 (6/8) | +3,975 (6/8) | +625 (5/8) |
| Placebo (B21, B38, B67), 500, 0.5 | −20,198 ± 1,812 (0/8) | −16,065 (0/8) | −16,875 (1/8) | −5,320 (0/8) |

The basket is positive under all six settings and the placebo loses the spread on every day, so the names carry the information, not the rule. The futures versions (far contracts of each crop following that crop's informed fills) are in the table file: positive on average for CARROT and BROCCOLI under most settings but with standard errors as large as the means.

For scale: resting basket quotes earn about 10,500 a day on bot days (flow v1), and flow v2's basket leg earns 847. The rule's 8 thousand a day is paper money on the days it was found on.

### The check, written before days 30–36 were read

- Informed set fixed: B04, B16, B29, B45 and B47. Placebo set fixed: B21, B38, B67.
- Rule fixed: half-life 500 ticks, threshold 1.5.
- **Pass:** basket paper P&L above zero on average and on at least 5 of the 7 days, with the placebo below zero.
- Reported without counting toward the pass: CARROT and POTATO under the same rule, the other five settings, the futures versions, and the per-lot table for B45, B29 and B47.

### Result on days 30–36: the check passes

Nothing was changed between the two blocks: same probe files, same names, same rule.

| Days 30–36, per day | Basket | CARROT | POTATO | BROCCOLI |
|---|---|---|---|---|
| **Rule (500, 1.5)** | **+9,223 ± 4,946 (5/7)** | +5,051 ± 2,326 (6/7) | −64 ± 3,208 (2/7) | +411 (4/7) |
| Other five settings, range | +6,956 to +11,130 (4 to 6 of 7) | +4,137 to +6,560 | −5,379 to +950 | +251 to +2,571 |
| Placebo | −19,376 ± 3,409 (0/7) | −9,383 (1/7) | −18,707 (0/7) | −9,417 (0/7) |

- **Basket: pass.** +9,223 a day against +8,265 on the days the rule was chosen on, positive on 5 of 7 days, placebo negative on all 7. By day: +6,990; −3,615; +14,265; +33,705; −5,790; +11,415; +7,590. Over all 15 days the rule averages +8,712 a day with a standard error of 2,949, positive on 11 days.
- **CARROT holds, POTATO does not.** CARROT +5,051 a day (6 of 7); POTATO, which looked best on days 22–29, is at zero. Treat the crops as unproven.
- **Futures.** CARROT's far futures following CARROT's informed fills made +11,184 ± 4,094 (5 of 7) after +5,739 ± 6,232; the other two crops are near zero in both blocks.
- **Per lot, the same bots again.** Copying B45 in the basket one tick later made +31.8 per lot after 500 ticks and +32.3 after 2,000 (99 fills; +18.7 and +22.0 before). B29 basket +4.4 and +28.7 (+14.3 and +23.3 before). B47 futures +4.2 and +9.0, almost exactly the first block's +4.1 and +9.1. B45 CARROT +4.3 and +5.9, POTATO +3.5 and +1.2. B16 and B04, weak before, were positive in the basket this time (+13.0 and +9.7; +7.5 and +12.6). The big takers stayed at −5.7 to −8.4.

**Reading.** The names are a real signal on bot days: it was found on one block, written down, and held on the next with a placebo that failed both times. Its size is modest. About 9 thousand a day in the basket on paper is the same order as what resting basket quotes earn on bot days (10,500 for flow v1), and the two compete for the same 30-lot limit. It is not yet a trader, and it has not been seen on a day with players.

**Next step.** A trader that keeps flow v1's resting quotes (they are the ears, and they earn the big takers' spread) and leans its basket position the way the informed bots last traded: section 5. It can only be tested on the exchange, because the price files carry no names. Then Day 37's live fills show whether the same codes trade on a live day.

## 5. A trader that sends the orders: flow v4

Written before any run of it.

**Hypothesis.** Flow v1's resting basket quotes earn the big takers' spread (about 10,500 a day officially) and are also how we hear the informed bots. If the basket's inventory target follows the informed bots instead of sitting at zero, the same quotes should keep most of that income and add part of the 9 thousand a day the paper rule made.

**Trader.** Flow v1 with one change, in the basket only. The count of informed fills is the paper rule's (B04, B16, B29, B45, B47 on the four spot products; half-life 500 ticks; threshold 1.5; the direction is kept until the count passes the threshold the other way). The basket is quoted as in flow v1 around a target of +30 or −30 instead of zero. Crops, futures and options are flow v1's, order for order.

**Two arms.**
- **Lean:** only the quotes move; the position gets to the target through fills from the big takers.
- **Chase:** on a change of direction the trader first takes the bots' best basket quote, up to the size shown, until it is within 4 lots of the target, then quotes as in the lean arm. This is the closer copy of the paper rule.

**Comparator.** Flow v1's official backtest of the same day. Flow v2's is shown beside it.

**Days and choice.** Official backtests only, because the price files carry no names. Both arms on days 22–29; the arm with the higher mean total is chosen. Its result on days 30–36 is the test; the other arm's is reported as not chosen.

**Pass.** On days 30–36 the chosen arm's total is above flow v1's on average and on at least 5 of the 7 days.

**What a pass would and would not mean.** It would show a bot-day gain over flow v1. It cannot be scored on the player days, since their files have no names, so it says nothing yet about a live day. It is not a submission candidate unless Marco asks, and the live entry stays flow v2.

### Days 22–29: both arms ahead of flow v1; chase chosen

Official backtests, total P&L per day. Arm files: lean SHA-256 `bfe98f30…e589b1` ([`harvest_flow_v4.py`](../../../strategies/mixed/harvest_flow_v4.py)), chase `1133afef…384af6` (the same file with `CHASE = True`). No errors or rejected orders in any run. On the day checked by product (day 23) crops, futures and options match flow v1 to the unit, so the difference is the basket. [Table](results/flow-v4-official.csv)

| Day | Flow v1 | Flow v2 | Flow v4, lean | Flow v4, chase |
|---|---:|---:|---:|---:|
| 22 | 93,142 | 91,125 | 95,002 | 100,593 |
| 23 | 162,221 | 156,615 | 179,872 | 184,033 |
| 24 | 98,550 | 91,383 | 94,565 | 98,172 |
| 25 | 108,405 | 88,230 | 112,297 | 116,217 |
| 26 | 112,242 | 100,492 | 109,863 | 101,975 |
| 27 | 112,152 | 95,443 | 121,113 | 118,599 |
| 28 | 119,214 | 102,276 | 125,167 | 121,670 |
| 29 | 101,942 | 94,339 | 103,674 | 105,495 |
| Against flow v1, per day | | | **+4,211 ± 2,422** (6 of 8 up) | **+4,861 ± 3,187** (6 of 8 up) |
| Basket leg, per day | 9,659 | | 13,883 | 14,534 |

- Both arms are ahead of flow v1 on the block the names were chosen on, by 4 to 5 thousand a day, about two standard errors for the lean arm and less for the chase arm. That is about half of the paper rule's 8 thousand, as expected for a trader that has to share the position limit with its own quotes.
- **Arm chosen on days 22–29: chase**, by 650 a day, which is within noise. Fixed at 10:58 AM ET on December 7, once its day 28 rerun came back and before any day 30–36 result was read.

### Days 30–36, the test: the gain repeats on average but the pass rule is missed by one day

| Day | Flow v1 | Flow v2 | Flow v4, chase | Against flow v1 | Basket leg (flow v1) |
|---|---:|---:|---:|---:|---:|
| 30 | 111,455 | 102,406 | 107,133 | −4,322 | 10,426 (14,760) |
| 31 | 81,373 | 63,077 | 77,884 | −3,489 | 11,130 (14,613) |
| 32 | 94,732 | 85,558 | 105,690 | +10,957 | 15,914 (4,909) |
| 33 | 71,738 | 65,453 | 95,452 | +23,713 | 35,253 (11,510) |
| 34 | 95,932 | 75,788 | 88,739 | −7,193 | 3,687 (10,892) |
| 35 | 104,651 | 85,299 | 109,149 | +4,498 | 16,549 (12,038) |
| 36 | 104,225 | 91,124 | 111,262 | +7,037 | 18,562 (11,501) |
| Per day | 94,872 | 81,244 | 99,330 | **+4,457 ± 4,070** | 15,932 (11,460) |

- **Pass rule: not met.** The chosen arm is above flow v1 on average, by +4,457 a day, but on 4 of the 7 days where 5 were required.
- **The size repeats.** +4,861 a day on days 22–29 and +4,457 on days 30–36. Over all 15 days it is +4,673 a day with a standard error of 2,455, ahead on 10 of 15 days, and 1,642,062 in total against flow v1's 1,571,975. The gain comes on a few large days (23 and 33, the same two days that carried the paper rule) and the losing days cost 0.4 to 10 thousand.
- **Against flow v2, the live entry,** it is +16,897 a day and ahead on 15 of 15 bot days. Most of that is flow v1's quoting income, which flow v2 gives up on purpose because resting basket quotes lost on the player days.
- No errors or rejected orders. Crops, futures and options match flow v1.

**Decision.** Flow v4 is recorded as **mixed**: a real average gain over flow v1 in both blocks that did not meet the day-count rule written beforehand. It is not a candidate to replace the live entry on this evidence. Its basket leg rests quotes all day, which is the behaviour that lost on the six player days, and it cannot be scored on those days because their files carry no names. The untested design that would fit a live day better is flow v2 with the informed count deciding the direction of its basket takes.

**Lean arm on days 30–36 (not chosen).** +1,998 a day against flow v1 (standard error 4,951), ahead on 4 of 7 days: −8,077; +4,590; +8,035; +24,317; −17,451; −659; +3,232. It would not have passed either.

## 6. The tripwire: flow v2 that listens (flow v5)

Marco's idea, December 7, written down before any run. Flow v4 kept flow v1's full basket quotes, which is the behaviour that lost on the player days. The tripwire keeps flow v2, the live entry, and adds only enough quoting to hear the informed bots.

**Trader.** [`harvest_flow_v5.py`](../../../strategies/forward-test/harvest_flow_v5.py), flow v2 with three changes in the basket and none elsewhere:
- One lot rests on each side of the basket, 4.5 from fair value (flow v1's basket distance, where the probes heard the bots). The quotes are there to detect, not to earn.
- The count of informed fills is the one from section 4 (B04, B16, B29, B45, B47 against our four spot quotes; half-life 500 ticks; threshold 1.5).
- Takes aim at 29 baskets instead of 30, so both one-lot quotes always fit, and start only when the position is 4 or more lots from where it should be, so a single tripwire fill is not chased.

**Primary arm, fixed in advance: "first".** While the count is beyond the threshold, it sets the direction of the basket takes. Otherwise flow v2's own rule applies (the flow score at 1.5). On a day with no informed fills it is flow v2 plus two one-lot quotes. SHA-256 `5d2a67f1…b8fc7f`.

**Diagnostic arm: "names".** Only the count moves the basket; the flow score is ignored. It shows what the names earn by themselves as real orders. SHA-256 `72213efb…9ac30c` (the same file with `FOLLOW = "names"`).

**Comparator.** Flow v2's official backtest of the same day; flow v1 and flow v4 shown beside it.

**Test.** Days 30–36 for the primary arm. Days 22–29 are reported but are the days the names were picked on. **Pass:** above flow v2 on average and on at least 5 of the 7 test days.

**Player days.** Their files carry no names, so there the primary arm is flow v2 plus the tripwire quotes. One local replay of the six player days, conservative fills, prices those quotes: **pass** if it stays within 1,000 a day of flow v2's 18,076.

**Not tuned.** Lot size, distance, threshold, half-life, hold and refill are set once from the earlier sections. Nothing is searched.

### Result: passes both rules; submitted for Day 37 at Marco's request

**Official backtests, primary arm, per day** ([table](results/flow-v5-official.csv)):

| Block | Flow v5 | Flow v2 | Flow v1 | Flow v5 minus flow v2 | Days ahead of flow v2 |
|---|---:|---:|---:|---:|---:|
| Days 30–36, the test | 94,306 | 81,244 | 94,872 | **+13,062 ± 3,233** | **7 of 7** |
| Days 22–29 (names picked here) | 109,279 | 102,488 | 113,483 | +6,791 ± 2,446 | 6 of 8 |
| All 15 days | 102,292 | 92,574 | 104,798 | +9,718 ± 2,094 | 13 of 15 |

By day on the test block: +3,385; +9,600; +16,413; +23,323; +14,618; +22,352; +1,745. 15-day total 1,534,376 against 1,388,610 (flow v2) and 1,571,975 (flow v1). The basket leg is 9,971 a day against flow v2's 847. No tick errors and no rejected orders on any of the 15 days; the longest tick took 4.2 ms. Exchange CPU averages 0.149 ms on the 107-product days and 0.103 ms on the 65-product days, about 8 to 10% above flow v2.

**Player days, local replay, conservative fills** ([table](results/flow-v5-replays.csv)): 17,194 a day against flow v2's 18,076, a cost of 882, inside the 1,000 limit; positive on 6 of 6 days (2,434; 18,818; 16,832; 10,262; 19,808; 35,008). Under the other two fill assumptions it is 1,398 and 2,156 a day behind flow v2.

**What the gain is made of.** Not only the names. Three things changed against flow v2: the informed count sets the direction part of the time; the two one-lot quotes earn a little from the big takers; and the 4-lot refill rule makes the trader take about 2,300 baskets a day instead of 3,300 to 4,300. In the local replay of the bot days, where no names exist, the trader is already 1,073 and 2,879 a day ahead of flow v2, so roughly a fifth of the official gain needs no names. The names-only arm is the cleaner read of the names and is still running.

**Second-agent review** (same model, a separate agent, commit `c871119`, before submission): no blocking bug. It read the diff against flow v2, fuzzed the basket code 400 thousand times in both settings with no limit breach, and ran one replay. Notes: (1) the take no longer checks for a zero quantity, which matters only if the exchange ever showed a zero-size best level; (2) in the primary arm there is no hysteresis, so when the count fades through 1.5 while the flow score points the other way the basket flips 58 lots, which takes 8 to 20 ticks sent alone, the same mechanism as flow v2's flips; (3) B47 trades only futures, so it never enters a count taken over the four spot products; (4) the count is not reset on a day change, which does not arise in a one-day run.

**Decision.** Marco chose to submit it ("let's use v5 I'll take the risk", December 7, 11:44 AM ET) and it is the Day 37 entry. See the [submission ledger](../../../submissions/README.md).

**Still open.**
- Whether the bot codes appear, and lead prices, on a live day with players. Answered in part by Day 37 (section 7): the codes appear and B45's basket fills led by about 24 a lot at 500 ticks, on 14 lots.
- The informed list is fixed from days 22–29. Marco's requirement for the next version: keep score of every counterparty as the day goes, by where the price moves after its fills, and follow whoever is currently informed.
- The names-only arm on all 15 days; five days are back (91,806; 172,121; 101,340; 109,876; 91,248 on days 22–26, with one 1-second tick on day 23 that the exchange timed out).

## 7. Day 37, the first live day: −11,232, lost in the options

**Source.** The exchange's Day 37 record for our entry (flow v5, run December 7 at noon ET) and the day's files (`own.csv`, our 4,512 fills with the counterparty named; `prices.csv`), read in the signed-in browser at 12:15 PM ET. Nothing was changed or submitted. No expectation for the option legs had been written down beforehand; the expectations on record were for the basket (the player-day replay, about 15 thousand a day) and for whether the bot codes would appear.

**Official result by leg.** Zero errors, zero rejected orders.

| Leg | Profit | Lots |
|---|---|---|
| Basket | +8,715 | 3,798 |
| Crops | −286 | 2,851 |
| Futures | +1,863 | 4,216 |
| BROCCOLI options | −18,996 | 2,325 |
| CARROT options | −4,871 | 3,786 |
| POTATO options | +2,315 | 2,535 |
| **Total** | **−11,232** | 19,511 |

Day 37 for the others who entered: Attis +175,734, Susie +168,650, Frank +51,751, Thomas +7,785, Jerry −30, Arien −461. We were last of seven.

**By counterparty.** Each fill valued at the product's closing mid price ([table](results/day37-by-counterparty.csv)). This sums to −8,870; the official figure marks at fair value and includes storage and interest, so the two differ by 2.4 thousand.

| Counterparty | Lots | Our profit at the close | After 500 ticks |
|---|---|---|---|
| Susie | 2,547 | −21,518 | −9,617 |
| Attis | 1,855 | −6,427 | −3,380 |
| Thomas | 423 | +2,330 | −3,883 |
| Frank, Arien | 296 | +422 | +425 |
| All 24 bots | 14,390 | +16,324 | |

**What lost the money.** Susie bought BROCCOLI calls from our quotes and sold us BROCCOLI puts, ten lots at a time on several strikes in the same tick (for example tick 4485: calls at 2125, 2375, 2500 and 2625 bought, puts at 2250 and 2500 sold). A bought call and a sold put together are a long position in the crop. Over the day we sold her 190 calls net and bought 85 puts net and finished short 151 calls and long 72 puts against 12 futures; BROCCOLI went from about 2,400 to 2,475. Loss to her: 15,685 on the calls and 4,857 on the puts, of which 7,169 was already there 500 ticks after her trades. In CARROT calls she traded both ways with good timing (−4,600 for us over 761 lots): at the 1000 strike she bought 100 from us at an average of 137 and sold us 100 at an average of 154, and across strikes she finished 157 calls long from us at prices below the close. Call prices at the 1000 strike and above ended the day higher than they began (150.5 to 158.5 at 1000) although the crop itself fell from 1,114 to 1,055; why was not examined. Attis took 1,099 lots of POTATO futures (−2,250) and 50 lots of BROCCOLI options (−2,363).

**Cause.** The option quotes are flow v1's, unchanged in flow v2 and flow v5: ten lots a side on every option, up to 50 lots per option, no hedge, and no change in price or size as the position grows. Against the options bot B61, which trades both ways at random, this earned 9,707 today. Against a player with a view on the crop it is the cheapest way in the market to build a position, and we hold the other side to the close. The tripwire change did not touch this code.

**The basket and the tripwire.** Not the leak. Takes: 3,231 lots, 19,227 paid in spread; the position earned 25,325 from price moves; the one-lot quotes earned 2,641 at the fill on 567 lots. Rebuilding the informed count from the fills: it was beyond 1.5 on 2,614 ticks (26%), the basket position agreed with it on 99% of those, and the position earned 2,428 on those ticks against 22,897 on the others, where the flow score decided. So on this day the flow score carried the basket and the names added little.

**Did the bots show up?** Yes, all of the informed list: B45 27 fills (14 in the basket), B29 13 (7), B04 24 (14), B16 17 (9), B47 14 (futures). B45's 14 basket lots moved 24 a lot in its favour after 500 ticks, the bot-day figure, on a very small sample; B29's seven moved 8. Players also hit the one-lot quotes: Thomas 61 lots that led by 17 a lot at 500 ticks, Attis 80 lots (2 a lot), Susie 73 lots (she lost 12 a lot). A fixed list of bot codes ignores all three.

**What it does not show.** One day. The counterparty split uses closing mids, not the exchange's marks. Whether Susie knew where BROCCOLI was going or pushed it there cannot be told from our fills: the public tape carries no names. Flow v2 would have had the same option quotes; whether it would have lost the same amount was not run.

**Next (owner Claude).** An options guard as a separate file, written down before testing: limit each crop's net option position to what its futures can offset, and stop quoting the side one counterparty keeps taking. Test on Day 37's files and the earlier player days, with the bot days as the cost check. Then the counterparty score Marco asked for, which now has to include players. Flow v5 stays the entry for the Tuesday, December 8 noon run unless Marco asks for a change.

## 8. Options guard (flow v6): a cap on each crop's option exposure

**Author:** Claude (lead agent), December 7, after the Day 37 result. **Status:** rules written before the bot-day runs; not submitted.

**Hypothesis.** Flow v1's option quotes look at one option at a time. A player who wants a position in a crop can take ten lots on every strike and leave us with the opposite position in the whole crop (section 7). Capping the crop's total exposure removes most of that loss and costs little on bot-only days, where the options bot trades both ways and the total rarely gets large.

**Trader.** [`harvest_flow_v6.py`](../../../strategies/forward-test/harvest_flow_v6.py): flow v5 plus one number per crop, the exposure: futures position plus each option position times its delta (how much the option moves when the crop moves by one, read from the option prices as the fall in the call price from one strike to the next divided by the strike gap; a put's delta is the call's minus one). While the exposure is at or beyond the cap, the option quotes that would push it further are not sent. The cap is `OPT_CAP` times one futures contract's limit (15 BROCCOLI, 30 CARROT, 40 POTATO). With `OPT_CAP = 0` the file sends flow v5's orders: checked on day 36, identical fills.

**Arms.** `OPT_CAP` 1, 2 and 4. Comparator: flow v5 (cap off).

**Choice, on bot days 22–29, local replay.** The tightest cap whose eight-day total is at least 97% of flow v5's. Bot days measure the cost only; they contain no player who loads us up.

**Check, on bot days 30–36.** The chosen arm keeps at least 95% of flow v5's total, in the local replay and again in official backtests.

**Player days (test only, no setting is taken from them).** (a) Day 37: replay our actual fills in order and drop each option fill the guard would not have quoted, everything else unchanged. This is an estimate: later fills would have differed. It was computed for all caps before the cap was chosen (option legs at closing mids: −18,726 with no cap; −10,748, −7,302 and −6,161 with caps 4, 2 and 1), so the reader should know the choice rule above does not use it. Pass: the chosen arm recovers at least half of the loss. (b) Days 19–21, the earlier player days that had options: the chosen arm's replay total is not more than 1,000 a day below flow v5's.

**Review (second agent, the same model run as a separate agent, at commit 91ea7bf; reran the code and wrote its own probes).** One real bug: the trader read each option's delta from a ladder of strikes kept per crop, and on days 22–32 two expiries are listed per crop, so the strikes of the two series were interleaved and one option's delta was read from the other series' prices (exposure wrong by 14 to 33 on average on day 30, against caps of 30 to 80). It never raised an error and does not arise on days 33–36 or on a 65-symbol day such as Day 37. Fixed: one ladder per crop and expiry, and a strike that is not a number is skipped. The first set of replays (days 22–29: 95.5%, 99.0% and 100.5% of flow v5 for caps 1, 2 and 4) was made with the bug and is replaced by the table below; the rule was not changed. Checked and found right: the sign of the exposure for bought and sold futures, calls and puts; that the cap removes exactly the quotes that add to the exposure (no option fill on a removed side in any replay); `OPT_CAP = 0` gives flow v5's fills; no exception in 30 fuzzed scenarios; running time within noise of flow v5. Review notes that stand as limits of the design: the cap stops adding and does not bound, because every strike still offers 10 lots on the tick that crosses it (day 20: BROCCOLI moved 65 in one tick against a cap of 30); futures are counted in the exposure and not restrained by it; all expiries count as one risk.

**Results (fixed trader, SHA-256 `06f33b2a…17ae1`).** Share of flow v5's total, local replay ([table](results/flow-v6-replays.csv)):

| Cap | Days 22–29 (choice) | Days 30–36 (check) |
|---|---|---|
| 1 | 94.5% | 99.7% |
| **2** | **97.7%** | **99.3%** |
| 4 | 100.1% | 99.1% |

The rule picks the cap of 2, as before the fix. Official backtests of that arm ([table](results/flow-v6-official.csv)): 857,151 against flow v5's 874,234 on days 22–29 (98.0%) and 657,356 against 660,142 on days 30–36 (99.6%, the check passes); over the 15 days 1,514,507 against 1,534,376, ahead on 6 days, 1,325 a day lower. No rejected orders. One tick on day 36 was reported as taking 1,034 ms against the 400 ms limit and its orders were dropped; the trader averages 0.10–0.16 ms a tick with a largest ordinary tick of 4.4 ms, and a second run of the same day had no error (94,487 against 94,351), so this reads as a stall on the exchange's side. Flow v5's 15 official runs had no such tick; one run of its names-only arm had one.

**Player days.** (a) Day 37's fills with the guard applied: option legs −7,302 against −18,726, 61% of the loss recovered; passes. This estimate was made in the browser before the bug was found; Day 37 lists one expiry per crop, so the bug does not touch it. (b) Days 19–21: 616 a day below flow v5 when only prints inside the bots' quotes fill us, the assumption used for every earlier player-day figure; passes. The rule did not name the fill assumption, and under the two looser ones the guard is 3,079 and 3,598 a day below, most of it on day 21, so this pass is weaker than it reads.

**Verdict.** Passes the rules as written. It is insurance with a measured premium: about 1,300 a day on bot days, and on Day 37's fills about 11 thousand saved. It does not remove the problem: one player still takes 15 to 23 thousand from the option quotes under any cap. Not submitted; replacing the live entry is Marco's decision. A true replay of Day 37 waits for the day's tape in the container (the prices file is there).

## 9. What the winners did on Day 37

**Author:** Claude (lead agent), December 7. **Asked by Marco:** Susie and Attis seem to bet with a pattern in mind; find it. **Status:** research; one explanation measured, several ruled out, nothing built on it yet. Rules of evidence as before: anything fitted is fitted on bot days 22–29 and checked on 30–36; player days and Day 37 are test only. [Figure](../../plots/mechanism-anomalies/README.md#5-what-did-the-winners-do-on-the-first-live-day)

![Day 37 by entrant, where the volume traded, our share, Susie's timing, the morning reopening at the mark, and reversal by kind of day](../../plots/mechanism-anomalies/live-day.png)

**Where their money came from.** Day 37's results sum to +392 thousand over the seven entrants ([table](results/day37-entrants.csv)), so the bots lost about that much. The six others made 403 thousand, 11 thousand of it ours. For scale, the same bots pay our entries 90–110 thousand a day when we are alone with them. Most of what the winners earn is therefore the bots' money that we only collect when nobody else is there, not a bet against us.

**How little of the day we saw.** Sorting the public tape by price against the bots' recorded quotes ([table](results/day37-volume.csv)):

| | Lots traded | At the bots' quotes | 2 or more ticks inside | Ours | A bot day's total |
|---|---|---|---|---|---|
| Crops | 18–27 thousand each | 23–50% | 20–57% | 2–6% | 6–7 thousand |
| Futures | 25–42 thousand a crop | 46–66% | 16–23% | 2–10% | 9–10 thousand |
| Options | 9–20 thousand a crop | 16–28% | 34–46% | 13–27% | 8–12 thousand |
| Basket | 20 thousand | 63% | 29% | 19% | 5 thousand |

Two things stand out. Every one of our option fills was one tick inside the bots, while a third to a half of option volume traded two ticks inside: someone quotes closer to the middle and is served before us. And in CARROT and BROCCOLI futures 21–28 thousand lots traded at the bots' own quotes, two to three times a bot day's entire futures volume: players were taking the bots' futures quotes in size, which only pays for someone with a better fair value than the bots' quote.

**How Susie timed her trades with us.** Her 78 option trades with us (31 in BROCCOLI, 47 in CARROT) sit at turns ([table](results/day37-susie-event-study.csv)). Signed in her direction and weighted by lots, the price the options follow (the forward read from call and put prices) was 18 higher 500 ticks before a BROCCOLI trade, 7 higher 50 ticks before, and 20–25 higher 500–600 ticks after. In CARROT it was 11 higher 1,000 ticks before and 9–12 higher 500–800 ticks after. She buys after a fall and sells after a rise, on several strikes at once, because options allow 50 lots each where a future allows 15 to 40.

**Explanations tested for the timing.**

| Explanation | Evidence | Verdict |
|---|---|---|
| Weather | On bot days the forward moves with temperature in the same window: 2.1–2.7 per degree in CARROT, 1.1–1.2 in POTATO, 2.0–2.5 in BROCCOLI (windows of 100 to 2,000 ticks). Temperature's distance from its own average does not forecast the forward: correlations within ±0.05 on days 22–29 and of the other sign on days 30–36. No other weather series or the maker inventory series shows anything. | Explains moves as they happen; no forecast. *Superseded by [section 16](#16-the-futures-follow-the-temperature-reading-about-10-ticks-late): a lead of 5 to 10 ticks.* |
| Jumps in the forward | One-tick changes have fat tails (excess kurtosis 45–137; the crops' own prices have none in CARROT and POTATO). 44–73 jumps a day beyond 6 on days 22–29, shared across the three crops. The move over the next 300 ticks is −1.5 to −2.4 with a standard error of 0.8–2.0. | No fade, no follow-through |
| Options against the matching future | The gap was inside ±1.8 at every one of her trades. | No arbitrage |
| Prices snap back after a move | BROCCOLI's 1,000-tick moves are 56% of what a walk with no memory gives on bot days (range 22–96%), 38% on the six earlier player days (26–49%), 35% on Day 37. CARROT: 88% on bot days (36–174%), 53% on player days (32–71%), 66% on Day 37; rank test of player against bot days p = 0.055. POTATO and the basket: no clear difference ([by day](results/reversal-by-day.csv)). | Real in BROCCOLI on every kind of day; suggestive for CARROT on player days only |

**Does fading pay?** One rule, settings from bot days: price against its 200-tick average, enter at one standard deviation (measured on days 22–29), leave when the price is back at the average, take the bots' quote for what it shows. BROCCOLI: −7,375 a day on days 22–29, −6,799 on days 30–36, −4,213 and −5,158 on the two blocks of player days. The opposite rule loses 9,603, 9,575, 12,250 and 13,456. The direction is right and the size is not: 2,500 lots a day at a half-spread of about 2.5 costs more than the reversal returns. It paid for Susie because she got in through quotes inside the spread (ours, at 1.5 to 2.5 from the middle), in size, and held for 500 ticks or more.

**The marks.** Positions are paid at the exchange's fair value at the close, not at the last price. On Day 37 our futures were marked 49 below to 21 above their closing prices; BROCCOLI and CARROT options were marked 8 to 30 above theirs, calls and puts alike, which is a higher volatility in the mark than in the market; POTATO options 12 below at low strikes and 16 above at high ones. On bot days the far futures reopen the next morning at the previous close's mark: correlation 0.998 over 42 crop-days, largest miss 5.8 ([table](results/mark-reopen.csv)). So each day starts at fair value and the market is up to 85 from it by the close (standard deviation 26.9). The size of that gap at the close is not explained by the day's price move (correlation 0.24), the weather (|r| up to 0.53 over 15 days, not checked on other days) or the maker inventory series.

**What this adds up to.** (1) We are a small part of a live day: the winners collect the bots' flow ahead of us and take the bots' futures quotes besides. (2) The one thing we can see a winner doing to us is fading BROCCOLI and CARROT moves through our option quotes. (3) We did not find a forecast she could have used beyond that: weather, jumps and parity do not provide one.

**Candidate signals, in the order they will be tested.**
1. Stop being the cheap way in: the options guard (section 8), and after it the same quotes shown only on the side that fades the last move in BROCCOLI, so the options bot's two-way flow builds the position Susie wanted.
2. Quote where the volume is: two ticks inside in options, with the guard on. Needs the Day 37 files in the container to replay; the bot days cannot show who is served first.
3. Take the bots' futures quotes when one far contract strays from the others. The mark pays long-cheap against short-rich inside a crop's far curve as an arbitrage ([futures study](../derivatives/futures-curve/README.md)); on Day 37 single contracts were 20 to 40 from their neighbours where bot days show 7.

**Limits.** One live day. Susie's and Attis's trades are seen only where they hit our quotes; the tape has no names, so what they did against the bots is inferred from volume. The Day 37 tables were computed in the browser and the day's files are not yet in the container. Not reviewed by a second agent.

**Reproduce.** Bot-day and earlier player-day tables: [`scripts/live/`](scripts/live) with `HARVEST_DATA` set (`forward.py` first; `temperature.py`, `forward_jumps.py`, `reversal.py`, `fade_rule.py`, `marks_reopen.py`, `tape_volume.py`).

## 10. Do our own option fills lose when they stand against a fade?

**Author:** Claude (lead agent), December 7. **Status:** measured; null on bot days by the rule written beforehand; no trader built.

**Why.** Section 9 leaves one usable pattern: a winner bought our calls after falls and sold them after rises, and BROCCOLI moves do partly reverse. A taker cannot use that (the spread is too wide), but we are the one resting the quotes. If the option fills we take against the fade are the ones that lose, the fix costs nothing to enter: after a fall, stop offering calls and bidding puts; after a rise, the reverse. The guard's switch already does exactly this for the exposure cap.

**Measurement.** Flow v6 (cap 2, SHA-256 `06f33b2a…`), local replay, every option fill. The signal is the crop's own price minus its 200-tick average, with the one-standard-deviation threshold the fade rule used (measured on days 22–29 by `scripts/live/fade_rule.py`). A fill that makes us short the crop (sold a call, bought a put) while the price is a threshold below its average, or long while above, stands **against** the fade; the mirror image is **with** it; the rest are neutral. Outcome: the option's own mid price 500 ticks later against its mid at the fill, signed by our side, per lot (300 and 1,000 ticks are reported, 500 decides).

**Prediction.** BROCCOLI: against-fade fills end 1 to 3 a lot below with-fade fills at 500 ticks. CARROT and POTATO: no difference on bot days, where their prices show little reversal.

**Decision rule.** Build the fading-side quotes only if, in BROCCOLI on days 22–29, the against-minus-with gap is negative on at least 6 of 8 days and its mean is at least two standard errors below zero across days, and the sign holds on days 30–36. Otherwise this is recorded as a null and nothing is built. Player days 19–21 and Day 37's fills are reported and decide nothing.

**Result: a null on bot days; nothing is built.** Thresholds from days 22–29: 5.74 (BROCCOLI), 5.01 (CARROT), 5.40 (POTATO). About 600 BROCCOLI option lots a day fall in each of the two classes ([table](results/fade-fills.csv)).

| BROCCOLI, 500 ticks after the fill, per lot | Against the fade | With the fade | Gap by day: mean ± standard error | Days negative |
|---|---|---|---|---|
| Days 22–29 (decides) | +1.42 | −2.20 | +2.92 ± 2.95 | 4 of 8 |
| Days 30–36 | −3.17 | +2.54 | −3.92 ± 3.41 | 4 of 7 |
| Player days 19–21 (reported only) | −3.00 | +1.60 | −5.59 ± 2.79 | 3 of 3 |

The rule asked for a negative gap on 6 of 8 days and two standard errors; days 22–29 give the wrong sign. The prediction was wrong on bot days: with the options bot as the only counterparty, which side of a fade a fill lands on says nothing about what it earns, and the sign flips between the two blocks. CARROT and POTATO show no gap either (+2.85 ± 3.06 and +0.29 ± 0.57 on days 22–29). The three player days do show the predicted sign, about 500 lots a day ending 4.6 a lot worse when they stand against the fade, which is what Susie's trades on Day 37 look like from our side. That is three test days and cannot be the reason to build; it is the thing to check first on Day 37's own fills when they are in the container. The edge and fill counts are the same in every class (2.8 a lot on bot days), so the loss, where there is one, comes after the fill and not from the price we quoted.

**Reproduce.** Replay flow v6 on each day with `replay.py … --fills` into one folder as `fills_v6_<day>_<us|inside>.csv`, then `python3 scripts/live/fade_fills.py FOLDER OUT.csv`.

**Day 37's own fills (added later on December 7; reported only, the rule above was already decided).** The same classification on the option fills we really got on Day 37, with the thresholds from days 22–29 ([table](results/fade-fills-day37.csv)). BROCCOLI, price move after the fill at 500 ticks, a lot: against the fade −8.88 (514 lots), with it −1.65 (130 lots), neither −4.10 (1,635 lots). The sign is the predicted one, as on days 19–21. But splitting by who took the other side shows what carries it: fills against **players** lost 13.05 a lot when they stood against a fade and 14.33 when they stood on neither side (276 and 421 lots; players never filled us on the with-fade side), while fills against **bots** moved −3.59, −1.65 and −0.43 in the three classes. CARROT is the same in smaller numbers (players −4.53 and −6.35; bots −1.55 and +0.11). So on the live day the loss follows the counterparty, not the side of the fade, which is the case for scoring counterparties as they trade rather than quoting by price state. Fills made in the first 200 ticks are left out, as in the bot-day version. Not reviewed.

## 11. Does a tighter quote win more of the bots' flow?

**Author:** Claude (lead agent), December 7. **Asked by Marco:** "a tighter quote would give us more bot trading, right? Because how the people generate a profit is by picking up the bot faster than us." **Status:** measured; tighter quotes fill more and earn less; not built.

**Mechanism.** Orders live for one tick. A bot that takes sends its order to the best price in the book; at one price the bots' own quotes are filled first, then players in order of the CPU time their code used that tick. So against other players the quote one tick closer to the middle takes the whole of a bot's order before the next price sees any of it, and at the same price the faster program does. What a tighter quote gives up is one tick of edge on every lot, and it sits closer to our own error in fair value and to anyone who knows more than we do.

**Arms.** Flow v6 with one change each. Options: quotes allowed 1 (flow v6), 2 or 3 ticks inside the bots' quote. Crops: quotes at 2.0 (flow v6), 1.5 or 1.0 from our center. Local replay on bot days 22–36 and on the player days (options existed on days 19–21; crops on days 1–3 and 19–21), under the three fill assumptions of the replay.

**Predictions.** Bot days: no rival is inside the bots, so the same lots arrive at a worse price: about one tick on some 20 thousand option lots a day for the 2-tick arm. Player days: a quarter to a half of the volume printed two or more ticks inside the bots, ahead of our quotes, so the tighter arms fill more lots; whether that pays depends on who wins ties.

**Readout.** Lots filled, edge per lot at the fill, and the leg's P&L, per day. "Tighter helps" means the tighter arm's leg beats the 1-tick arm on every player day it can be scored on (3 of 3 for options, at least 5 of 6 for crops) when we lose every tie at our price, the assumption that does not flatter a tighter quote. Bot days cannot show competition and decide nothing here, and no setting is chosen by this section: the player days have been looked at many times, so a setting taken from them would have its first clean test on a live day.

**Result: tighter quotes fill more lots and earn less. Not built.** The four Day 37 files reached the container during this section (Marco approved the download), so Day 37 is scored too ([replays](results/tighter-quotes-replays.csv) · [Day 37](results/day37-replays.csv)).

| Option leg, per day | 1 tick inside (flow v6) | 2 ticks | 3 ticks |
|---|---|---|---|
| Bot days 22–36 | 42,972 | 31,687 | 24,227 |
| Days 19–21, we lose ties | −3,562 | −7,542 | −11,055 |
| Days 19–21, we win ties, nothing at the bots' quotes | +3,066 | +535 | −4,578 |
| Day 37, we lose ties | −3,774 | −11,845 | −14,485 |
| Day 37, we win ties, nothing at the bots' quotes | −5,862 | +1,743 | −1,107 |

Bot days behave as predicted: the same 46.6 thousand lots at one tick less. On days 19–21 the 2-tick arm fills more (17.6 against 12.7 thousand lots a day over all products, averaged over the six player days) and is worse on all three days under all three fill assumptions. On Day 37 it is better only if we win every tie at the new price. By the readout written beforehand, tighter option quotes do not help. Crops: quoting at 1.5 or 1.0 from the center instead of 2.0 costs 3,350 and 9,048 a day on bot days, beats flow v6 on 3 of 6 earlier player days when we lose ties (5 were required), and is worse on Day 37 under two of three assumptions for 1.5 and all three for 1.0.

**Why.** What a resting quote keeps depends on who hits it ([by level and counterparty](results/day37-maker-by-level.csv)). On Day 37 our option quotes one tick inside kept +0.55 a lot after 500 ticks on the 6,915 lots that bots sent and lost 6.92 a lot on the 1,609 lots that players sent. A tighter quote invites more of both and keeps one tick less from each. Over the whole tape the resting side one tick inside lost about 1 a lot in crops, futures and options alike.

**The Day 37 replay as a check on flow v6.** Flow v5 in this replay, under the assumption closest to what happened (lots within about 20% of the real ones in crops, futures and options): option leg −17,596 against −18,726 real. Flow v6: −5,862. Whole day, flow v6 against flow v5: +7,998 against −3,736; under the other two assumptions +5,058 against −5,886 and +7,179 against −15,022. The replay cannot use counterparty names, so its basket leg is flow v2's rule with the one-lot quotes (+14.4 thousand against +8.7 thousand real).

## 12. Where Day 37's money was made: taking the bots' quotes after a dip

**Author:** Claude (lead agent), December 7. **Status:** a description of one live day against three bot days; no rule fitted, nothing built. [Figure](../../plots/mechanism-anomalies/README.md#6-who-earned-on-day-37-takers-or-resting-quotes)

![Price path around orders that take the bots' quotes, the taker's result by horizon, and the option leg at one, two and three ticks inside](../../plots/mechanism-anomalies/takers.png)

Every print on the public tape was placed against the bots' recorded quotes, and the order that crossed (the taker) was followed forward ([by level](results/takers-by-level.csv) · [path](results/taker-path.csv)).

| Orders that took the bots' quotes | Lots | Paid to cross, a lot | Result after 500 ticks, a lot | Total after 500 ticks | Bot days 34–36: result a lot, total a day |
|---|---|---|---|---|---|
| Basket | 11,505 | 5.75 | +8.49 | +97,648 | −2.85, −12,751 |
| Crops | 23,594 | 2.31 | +3.44 | +81,272 | −2.03, −37,019 |
| Futures | 59,262 | 2.74 | +2.56 | +151,466 | −2.92, −74,988 |
| Options | 10,349 | 3.00 | +2.35 | +24,328 | −2.75, −73,812 |

- **On bot days a taker pays the spread and never gets it back**, at any horizon from 1 tick to the close: about 199 thousand a day, which is what resting quotes collect and what our bot-day backtests measure.
- **On Day 37 the same kind of order is ahead after 100 ticks and by 2.4 to 8.5 a lot after 500**: 355 thousand in total, 260 thousand at closing prices. The six other entrants made 403 thousand. Their money was made by taking, in every product group, with futures the largest.
- **The takes come right after a short dip.** For a buy, the price was 3.4 to 4.7 higher 100 ticks earlier in crops, futures and options (8.8 in the basket), with most of the fall inside the last 20 ticks in futures and options, and it is 3.5 to 4.8 higher again 100 ticks later (12.3 in the basket). Nothing like this surrounds a take on bot days.
- **They come in bursts and across a whole crop.** In the 20 ticks either side of a take the same product sees another 44 to 47 lots the same way in the basket and crops. In futures the five contracts of a crop trade in near-equal amounts, and the sibling contracts and the crop itself dipped and recovered with the contract taken (CARROT: contract −3.7, siblings −2.7, crop −1.3 over 100 ticks before; +3.5, +3.2, +2.0 after).
- **Resting quotes inside the spread earned little or lost.** One tick inside: −1.0 to −1.5 a lot after 500 ticks. Two ticks inside: +0.9 in options, +2.3 in futures, −1.1 in crops.

**What is not known.** What causes the dips, and how the takers time them. The simple fade rule of section 9 (price a standard deviation from its 200-tick average) loses on Day 37 as on every other day: −4,107 in BROCCOLI, −23,939 in CARROT, −27,752 in POTATO, −17,136 in the basket. So the winners act on something sharper: the dips are 20 ticks long and the rule's average is 200. The order flow just before a take is on the take's own side, so other takers are not pushing the price down; the fall is in the bots' quotes. Whether the recovery would happen without the takers (they forecast it) or happens because of them (the bots' quotes follow the buying) cannot be told from one day of an anonymous tape.

**Limits.** One live day. The taker's side is inferred from the price's distance to the two quotes. Results are against mid prices, not the exchange's closing marks. Not reviewed by a second agent.

**Next.** A dip rule whose threshold is set from bot days alone (a 20-tick move so large it almost never happens there), frozen, then scored once on the six earlier player days and on Day 37.

**Reproduce.** `scripts/live/takers.py LIVE_DIR results/`, `scripts/live/maker_by_level.py`, `scripts/live/day37_replay.py`; the Day 37 files are not in the repository.

## 13. A dip rule with its trigger from bot days

**Author:** Claude (lead agent), December 7. **Status:** fails its pass rule; not built. Rule, days and pass criterion were written before any run (commit b1cf988).

**Where the idea comes from.** Section 12, which is Day 37. So Day 37 is in-sample for this rule and proves nothing about it. The six earlier player days (1–3 and 19–21) have not been looked at for this pattern and are the test. Bot days set the trigger and nothing else.

**Rule, per product.** Signal: the mid price now minus the mid 20 ticks ago. Trigger: the size that the absolute 20-tick change exceeds on 1% of ticks on bot days 22–29 (one number per product). When the price has fallen by the trigger or more, buy to the position limit by taking the bots' best offer, as much as it shows each tick; when it has risen by as much, sell to the limit the same way. Hold until the opposite trigger, or go flat 500 ticks after the last trigger by taking. The 20 and the 500 are read off Day 37's picture (the dip lasts about 20 ticks, the takers' result peaks near 500) and are not tuned further.

**Products.** Basket, CARROT, POTATO, BROCCOLI on every day; they are the only products that exist on all six test days. Futures and options are reported on Day 37 only, as description.

**Fill assumptions.** On time; one tick late; five ticks late. The late versions matter because on player days a take usually empties the bots' best level, so a slower entrant pays the next price.

**Pass.** On the six test days, on time: the four products together positive on at least 4 of 6 days and positive on average, and still positive on average one tick late. Bot days 22–36 are reported as the cost on a day without the pattern; the prediction there is a loss of about the spread on a few hundred lots. Sensitivity (reported, not chosen from): triggers at the 2.5% and 0.5% levels.

**Result: the rule fails.** Triggers from days 22–29 (the 20-tick change exceeded on 1% of ticks): BROCCOLI 21.5, CARROT 8.0, POTATO 8.5, basket 36.0 ([table](results/dip-rule.csv)).

| Days | Four products, a day, on time | One tick late | Days positive | Lots a day |
|---|---|---|---|---|
| Bot days 22–29 (trigger set here) | −31,334 | −31,649 | 0 of 8 | 8,211 |
| Bot days 30–36 | −29,787 | −30,077 | 0 of 7 | 8,623 |
| **Player days 1–3, 19–21 (the test)** | **−21,886** | **−22,361** | **0 of 6** | 8,504 |
| Day 37 (in-sample for the idea) | −29,292 | −29,498 | 0 of 1 | 9,091 |

- **Test days, one by one:** −26,107, −44,419, −18,546, −17,829, −13,790, −10,624. The pass rule asked for 4 of 6 positive.
- **By product on the test days, a day:** BROCCOLI +1,465, CARROT −10,777, POTATO −10,287, basket −2,287. BROCCOLI is the one product where a fall is followed by a rise on every kind of day (section 9), and even there the rule earns little more than nothing.
- **Sensitivity, as registered.** A trigger hit on 2.5% of ticks: −37,198 a day on the test days. On 0.5%: −8,912 a day, 0 of 6 positive; Day 37 −16,204. Rarer triggers lose less only because they trade less.
- **The rule does not find the winners' dips even on the day it was drawn from.** Day 37 loses as much as a bot day.

**Why it fails.** The triggers are two to four times the size of the dips the winners bought (3 to 5 in crops, 9 to 10 in the basket, section 12). A move that large is a jump, and jumps do not come back (section 9: fat tails, no fade). The winners' dips are ordinary in size: a 4-point fall in CARROT happens thousands of times a day, and on bot days it is followed by nothing. As a further check, described after the result and not part of the registered test, the correlation between the last 20 or 100 ticks' change and the next 100 or 500 was computed by kind of day: CARROT −0.00 to +0.05 on Day 37 against +0.01 to +0.07 on bot days and −0.03 to −0.10 on player days 1–3 and 19–21; POTATO about zero everywhere; BROCCOLI −0.04 to −0.13 on every kind of day; basket positive everywhere. So price history at these scales does not tell a live day's turning points from any other tick. Whatever the winners time on, it is not the size of the move over the last 20 to 100 ticks. Moves of one to three ticks were not part of this rule; section 14 looks at them.

**What stands.** Section 12's description: on Day 37, orders that took the bots' quotes were ahead by 2.4 to 8.5 a lot after 500 ticks, and they sat at the low point of a short dip. What is rejected is the reading that the dip itself is the signal.

**Limits.** Fills assume the bots' displayed size at the best quote on each tick. One rule, one registered setting; the two sensitivity settings point the same way. Not reviewed by a second agent.

**Reproduce.** `HARVEST_DATA=DATA_DIR scripts/live/dip_rule.py results/dip-rule.csv LIVE_DIR`.

## 14. Does following the takers work on Day 37, and does it carry to futures?

**Author:** Claude (lead agent), December 7. **Status:** part A earns on paper on a day the rule had never seen (no pass rule had been written for it); part B fails its rule; part C is a description of one live day, made after A and B. Reviewed by a second agent, whose corrections are folded in below. Nothing built. [Figure](../../plots/mechanism-anomalies/README.md#7-do-the-bots-prices-follow-the-takers)

![Price path of a crop's futures around the first tick of a burst of takes, what follows what in 20-tick windows on Day 37 against bot days, and the follower's paper result in the basket and in futures](../../plots/mechanism-anomalies/flow-response.png)

**Why.** Sections 12 and 13 leave one reading standing: the winners' takes are not timed on price, and on earlier player days the one thing that forecast the basket was the direction of recent taking itself ([player-day winners](../player-day-winners/README.md)). If the bots' quotes follow whoever is taking, the first takes of a burst mark the turn and a follower a few ticks behind still earns.

**Part A: the frozen basket follower on Day 37.** The [follower simulation](../player-day-winners/scripts/follower_sim.py) is unchanged from revision 38dc2e5: hold ±30 baskets when the basket's slow flow score is beyond ±2.0, taking the bots' best quote, at most its displayed size a tick. The 2.0 was picked on days 1–3 and held on days 19–21. Day 37 is a day it has never seen. The tape is used twice: as published, and with our own takes removed (flow v5's basket takes follow the same score). No pass rule was written for this part.

**Part B: the same rule on futures, written before running.** No earlier player day has futures, so Day 37 is the first and only look and Day 38 will be the test. Nothing is tuned: the score recipe, the 2.0 and the hold-to-limit rule are the basket's. Two arms, per contract with limits 30, 40 and 15 (CARROT, POTATO, BROCCOLI):
- **Own flow:** each contract follows its own slow flow score.
- **Crop flow:** every contract of a crop follows the score of the crop's pooled futures flow (the recipe of [futures_flow.py](../order-flow/scripts/futures_flow.py), slow speed), because section 12 found the takers trade all five contracts together.

Readout: total after spread on time, 1, 3 and 5 ticks late, and when losing every same-tick race; the score flipped as a placebo; bot days 22–36 as the cost on a day without players. It counts as worth building only if it is positive on Day 37 on time and 3 ticks late in at least two of the three crops, the flipped score loses, and bot days cost less than a quarter of the Day 37 gain. One day cannot confirm it.

**Result A: the basket follower earns on paper again.** Day 37, on paper ([table](results/follow-futures.csv), rows for the basket): **+23,662** with our own takes removed from the tape, +18,614 with the tape as published. One tick late +23,022, three +20,262, five +17,628, twenty +6,988; losing every same-tick race +16,092; the score flipped −65,938. Days 1–3 gave +16.2 thousand a day and days 19–21 +16.3 thousand with the same rule. Removing our takes raised the figure, so leaving them in did not flatter it; the prices still carry whatever our takes did to them. On the published tape, losing every same-tick race gives +8,622, which is about what flow v5's real basket leg made on Day 37 (+8.7 thousand): the live trader keeps under half of the on-time paper figure, and the race is the likely reason.

**Result B: the futures follower fails its rule.** Day 37, all contracts of a crop together, our takes removed:

| Crop | Own flow: on time | 3 ticks late | Flipped | Crop flow: on time | 3 ticks late | Same rule on a bot day (own flow) |
|---|---|---|---|---|---|---|
| CARROT | +13,882 | +7,106 | −76,691 | +6,217 | −4,760 | −14,190 |
| POTATO | −6,806 | −10,206 | −43,531 | −8,974 | −11,253 | −13,733 |
| BROCCOLI | +816 | −3,822 | −27,370 | +8,978 | +4,252 | −9,249 |

One crop of three is positive on time and three ticks late in each arm, where the rule asked for two, and a bot day costs more than Day 37 pays. **The direction is right and the spread eats it:** half the gap between the rule and its flipped copy is what the direction earned before costs, 45 thousand in CARROT, 18 in POTATO and 14 in BROCCOLI, against 31, 25 and 13 thousand paid to cross on about 24 thousand lots. The basket earns 45 thousand the same way and pays 21.

**Part C: what moves the futures price on a live day.** Described after A and B; not a registered test ([regressions](results/flow-response.csv) · [bursts](results/burst-path.csv)).

- **The observations file publishes the makers' inventory.** On bot days the change in `oi_<contract>` equals minus the signed lots printed two ticks earlier (correlation −1.00). So lots taken from the makers, by side and contract, can be read exactly, two ticks late.
- **On Day 37 the next price change goes with the last window's taking and not with the last window's price change.** The next window's price change of a crop's futures was regressed on the last window's price change and the last window's taking together (everything standardised):

| Window | Next price change on past taking, Day 37 (bot days: mean, largest of 45 crop-days) | Next price change on past price change, Day 37 | Next taking on past price change, Day 37 (bot days: range) |
|---|---|---|---|
| 5 ticks | +0.19 to +0.25 (0.00, +0.04) | −0.07 to −0.01 | −0.07 to −0.18 (−0.03 to +0.03) |
| 20 ticks | +0.14 to +0.21 (−0.01, +0.07) | −0.05 to +0.02 | −0.17 to −0.24 (−0.10 to +0.06) |
| 100 ticks | +0.18 to +0.28 (0.00, +0.19) | +0.04 to +0.13 | −0.18 to −0.37 (−0.23 to +0.20) |

- **A trader sees the taking one to two ticks late.** With the past window ending two ticks earlier (the reviewer's own calculation from the tape) the first column reads +0.13 to +0.19 at 5 ticks and +0.11 to +0.19 at 20: smaller, still far outside bot days. At 100 ticks POTATO's +0.18 is inside the bot-day range.
- **In lots, as a straight-line fit:** each lot taken across a crop's futures goes with 0.014 to 0.027 points on the crop's average futures price over the next window. On bot days the 5-tick figure averages 0.000, with single crop-days between −0.014 and +0.026, as wide as Day 37's own figures: the per-lot fit is noisy when little is taken, and the standardised columns are the firmer comparison. **But the move is not in proportion to the lots.** In 20-tick windows the next move in the direction of the last window's net taking was, for 1–9, 10–19, 20–39, 40–79 and 80 or more lots: CARROT +0.65, +0.74, +0.99, +1.42, +2.10; POTATO +0.57, −0.04, +0.96, +1.04, +1.26; BROCCOLI +0.27, +1.24, +1.58, +1.46, +1.76. Ten times the lots goes with two to three times the move, and a handful of lots already goes with half a point.
- **The takers trade against the last move.** A fall is followed by net buying from the makers, on every crop and at every window. That is the V of section 12 seen from the other side.
- **Bursts.** A tick with 20 or more lots taken one way in a crop's futures, with no other such tick that way in the 20 ticks before, happened 143 times in CARROT, 116 in BROCCOLI and 34 in POTATO on Day 37 and once or twice a day on bot days. The price was 2.2 to 4.2 higher 100 ticks before, 0.3 to 0.7 higher one tick after, 3.1 to 3.9 higher 100 ticks after and 4.5 to 5.9 higher 500 ticks after; another 24 to 37 lots follow the same way in the next five ticks. A taker on the burst tick is ahead by 1.8 to 2.7 a lot after the spread at 500 ticks; a follower one tick later by 1.4 to 2.0, and between −0.7 and +0.4 at 100 ticks. Most of these ticks are not the first taking that way: smaller same-way takes came in the 20 ticks before in 71 to 86% of them (reviewer's count), and with a strict reading there are 20, 23 and 10 bursts, too few to carry a number.
- **After the burst tick the takers add little.** Net same-way lots from the burst tick to 500 ticks later: 33 in CARROT, 58 in POTATO, 19 in BROCCOLI, of which 27 to 30 are on the burst tick itself. And the price 500 ticks after is about where it was 200 ticks before (3.7 to 5.4 above the low before, 4.5 to 5.9 after).
- **Short sharp moves do not come back by themselves.** The largest 2% of one-tick and three-tick moves of a crop's futures (2.5 to 4.6 points on Day 37) are followed by −0.9 to +0.1 over 100 ticks on Day 37 and −0.4 to +0.5 on bot days 33–36. Split by what the takers did in the next five ticks on Day 37: where they faded the move it came back by 2.0 in CARROT and BROCCOLI (−1.4 in POTATO); where they went with it, it ran on by 1.5 to 4.9; where they did little, −1.2 to +0.6. This split uses taking that happens after the move, so it describes and does not forecast.

**Reading, corrected after review.** The first draft of this section said the takers make the recovery they are paid by: the bots' prices follow their taking, so buying a dip in size ends it. The review showed the numbers do not carry that. A burst is about 30 lots net with little added afterwards; at the fitted 0.014 to 0.027 a lot that is under one point, against a rise of 4.5 to 5.9; and the rise only returns the price to where it stood 200 ticks earlier. What the data do show:

1. The price moves in the direction of recent taking, on Day 37 and not on bot days, with or without large size.
2. The takers act against the last move.
3. A fall is not followed by a rise unless takers buy it (section 13 and the short-move check above).

Two readings fit all three. **They know which dips are passing.** Something we have not found marks a dip as temporary; the takers buy those and their taking is the footprint, which is why even a few lots point the right way. **The bots answer to who is trading, not how much.** The site says the bots react to who is trading; if a player's take of any size makes the bots re-centre their quotes, the move would go with the taking without scaling with it. The data lean away from a simple per-lot push and cannot choose between these two.

**What is not shown.** Which reading holds. Whether our own takes would be followed the same way: no replay and no official backtest can show that, because both replay recorded prices. And whether any of this repeats on a second live day.

**What it means for a trader.** Following the taking earned on paper in the basket on a seventh player day and is already live in flow v5, where it keeps about what the paper rule keeps when it loses every race. In futures a follower at this speed does not clear the spread. Buying dips without knowing which ones the takers buy loses (section 13). Nothing here is ready to build.

**Review.** Second agent (same model, separate agent, December 7) on commit 56a89c5, by independent calculation from the raw files unless noted. Reproduced: the inventory reading of the `oi_` columns on days 23, 30, 36 and 37 (exact on bot days, −0.98 to −0.99 on Day 37); the regression coefficients from the tape instead of the inventory series, including with the past window ending one and two ticks earlier; the burst counts and paths; the basket follower's figures; the dip rule's trigger, six test days and Day 37; every table number against its CSV. No look-ahead found in the dip rule or the follower. Corrections it asked for, all made above: the causal reading; "first taker"; the burst definition's wording; "nothing else" and "zero to the third decimal"; the claim in section 13 about the size of the recent move; "confirmed" for one paper day. Two notes left as they are: the published-tape basket figure (+18,614) comes from a second run of `follow_futures.py` with the published tape and is not a row of the CSV; the futures follower includes the contract expiring that day (POTATO_F37, +2,543) and the regressions leave it out.

**Next test, written before Day 38's files exist.** The reviewer's: about 80% of Day 37's futures takes clear exactly the size the bots displayed, and the bots draw that size at random each tick (4 to 37 lots). Among those takes, regress the signed move over the next 1 to 5 ticks on the displayed size, holding the number of contracts taken on that tick fixed. A per-lot push predicts about +0.015 a lot; knowing-which-dips and who-not-how-much both predict zero. The reviewer's first look on Day 37 gave +0.006, +0.011 and −0.011 a lot with a standard error near 0.01, which settles nothing. Pool Day 37 and Day 38; read it once. Alongside it, the three coefficients of the table above on Day 38 with nothing refitted.

**Limits.** One live day. Standardised coefficients share the same 10,000 ticks across windows and the three crops are not independent days. Bot days offer one or two bursts a day to compare with. The basket figure is a paper rule that fills the bots' displayed size; the live trader got under half.

**Reproduce.** `scripts/live/follow_futures.py LIVE_DIR TAPE_37.csv CACHE_DIR results/follow-futures.csv` and `scripts/live/flow_response.py LIVE_DIR TAPE_37.csv CACHE_DIR results/`, with `TAPE_37.csv` the Day 37 tape without our own takes (written by `day37_replay.py`); figure by `scripts/figures.py`.

## 15. What does a trader see at the tick the winners take?

**Author:** Claude (lead agent), December 7, evening. **Status:** signals, comparison and pass rule written before any run. Marco's ask: "Can we not find more edges? Because I'm very sure there are. Look at Attis and Susie."

**Why this design.** Sections 12 to 14 left two readings: the takers know which dips are passing, or the bots re-centre when a player takes. The first is a claim about something visible at the tick of the take. All entrants act on the same snapshot each tick, so whatever the takers react to is in the book and the observations at that tick or earlier. This section lists what could be there, from how the market is built, and asks of each: does it tell which way the takers take on Day 37, and does it do so only when players are present?

**What can and cannot be tested before Day 38's files.** Marco's rule is that player days are for testing, not fitting. Three cases:

- *Signals about the bots' own quotes* (a quote out of line with its outer layer, with its sibling contracts, with the crop, with the options). If the bots misprice, they do so on bot days too. Scales are set on days 22–29, the forecast is checked on days 30–36, and Day 37 and days 1–3 and 19–21 are tests.
- *Signals about what the takers do* (which of the above they react to). Bot days have no takers of this kind, so this can only be read off a player day. Day 37 is used to describe, with every signal and scale fixed beforehand and nothing fitted, and bot days 30–36 are the control: a signal counts only if its link to taking on Day 37 lies outside what the bot takers show on every one of those seven days.
- *Anything that needs the bots to answer a player's take* (the second reading) cannot be fitted or tested on bot days at all, and Day 37 alone cannot separate it from the first reading. That waits for Day 38's files and the size test written in section 14.

For futures there is no earlier player day, so a futures signal found here has Day 38 as its first clean test. For crops and the basket, days 1–3 and 19–21 are a test today.

**Signals, per futures contract at tick t, from the bots' book at t and earlier.** Signs are not presumed; each is reported as measured.

| Family | Signal | Mechanism it stands for |
|---|---|---|
| Last move | mid now minus mid 1, 5 and 20 ticks ago; ask's own 1-tick move; bid's own 1-tick move | A quote redrawn lower offers a cheap ask for one tick |
| Distance from recent price | mid minus its average over about 20 and about 200 ticks | A dip relative to a smoother fair value |
| Outer layer | midpoint of the second level minus midpoint of the first | The outer bot's quotes sit on the true centre and the inner bot's wander |
| Siblings | contract's mid minus the mean of the crop's other futures, less its own slow average | One contract out of line with the crop's shared level |
| Crop | crop's futures average minus the crop's spot mid, less its slow average | Futures as a whole out of line with spot |
| Spot leads | spot's 5-tick move minus the futures average's 5-tick move | Futures quotes that have not yet caught up with spot |
| Options | forward implied by calls minus puts across strikes of the matching expiry, minus the future, less its slow average (CARROT day 45, POTATO day 49) | Options and futures of one expiry disagree |
| Other crops | the other two crops' futures 5-tick moves, in their own units | A common move not yet in this crop |
| Makers' inventory | the published inventory of the contract minus its slow average; its change over 20 ticks | The makers lean their quotes to shed inventory |
| Book | size at the best bid minus size at the best ask over their sum, levels 1 and 2 | Displayed interest |
| Weather | 1-tick change in temperature, sunshine, rainfall, humidity, wind, soil moisture | News the bots' quotes take in late |

**Measure.** For each signal and crop: its correlation with the signed lots taken from the makers on that tick (buys minus sells, from the tape with our own takes removed), on Day 37 and on each of bot days 30–36. Signals are in units of their own standard deviation on days 22–29.

**Pass rule for "the winners react to it".** In at least two of the three crops, Day 37's correlation lies outside the range of all seven bot days, with the same sign in every crop where it does. About 25 signals are read at once, so one or two passing by chance is expected to be rare but not impossible given seven control days; a pass is a lead for Day 38, not a result.

**Second step, only for signals that pass.** Does the signal forecast the contract's own price change over the next 20, 100 and 500 ticks, on bot days 30–36 and on Day 37; and what does a taker earn after the spread when it acts on the signal's extreme 5% (cut set on days 22–29)? A signal that the winners react to and that forecasts on bot days as well is a mispricing anyone can take. One that forecasts on Day 37 only is either the bots answering the takers or something the takers add.

**Result (December 7, late evening).** [Table](results/signals.csv) · [script](scripts/live/signals.py). The pass rule turned out far too easy: 16 of the 23 signals pass it on the direction of taking. The bots' takers are random, so their seven days span about ±0.05, and on Day 37 anything tied to recent price clears that. What the screen does show is the order of the signals. The direction of Day 37's futures taking goes with the outer layer (+0.35 to +0.51), against the distance from the 20- and 200-tick average (−0.33 to −0.49: buying below the average), against the contract's gap to its sibling contracts (−0.22 to −0.42) and against the futures' gap to spot (−0.19 to −0.33). Of the six weather series only temperature shows anything (+0.08 to +0.20 on its one-tick change). On bot days the same signals forecast little: the outer layer +0.11 at 20 ticks on both blocks of days, the sibling gap −0.04 to −0.05 at every horizon, temperature's one-tick change +0.02 at 20 ticks on days 22–29 and nothing on days 30–36. The temperature line was the one that did not fit either reading from section 14, and following it gave section 16. The second step was not run for the other signals: with a rule this loose a "pass" picks nothing out.

## 16. The futures follow the temperature reading about 10 ticks late

**Author:** Claude (lead agent), December 7, late evening. **Status:** found after the section 15 screen; nothing here was written down beforehand. The weights and T0 are fitted on days 22–29 only and frozen. **The curved form was not chosen blind:** a straight-line model was fitted first and scored on days 22–37, it had the wrong sign on the cold days 31 to 33, and the curve was adopted after seeing that. So days 30–36 and Day 37 check the frozen numbers but not the choice of form; Day 38 is the first clean test of both. Reviewed by a second agent (see Review). Marco's asks: what could a short program earn 250k a day from, and "all the futures and the carrot and the underlyings have some sort of correlation … there are fundamental signals that can reliably predict where the direction goes."

**How big the prize is, and how much moves together** ([ceilings](results/ceilings.csv), [shared factor](results/shared-factor.csv), days 22–29). A trader told each product's price 200 ticks ahead, holding its limits and paying the spread, would make 272k a day (futures 159k, spot 70k, basket 43k); told 20 ticks ahead, 670k; told 1,000 ticks ahead, 136k. So 250k a day is about what knowing direction 200 ticks out is worth. For scale, the bots' takers pay about 199k a day in spread at the bots' own quotes (options 74k, futures 75k, spot 37k, basket 13k), and our best measured legs put side by side (listen v1 plus flow v1's options leg, never run as one file) come to about 138k a day. On the shared move Marco describes: within CARROT and within BROCCOLI, spot and the five far futures share one factor that carries 73 to 83% of their variance. POTATO's futures move together (0.59 to 0.81 with each other) but barely with POTATO spot (0.02 to 0.30). The basket follows its parts at 0.73 over one tick and 0.95 over 100.

**The finding.** That shared futures factor has a visible input. Each tick the observations publish a temperature reading. The futures of all three crops move with it, late, and by an amount that depends on how warm it is.

![Left: share of the futures response arriving on each tick after a reading, peaking at tick 9. Middle: futures move per degree against the half-day's temperature, rising through zero near 16 degrees. Right: on Day 37 the share of taken lots that were buys rises from 3% to 92% with the temperature forecast, against a flat 50% on bot days.](../../plots/mechanism-anomalies/temperature-futures.png)

- *The delay* ([weights](results/temperature-lag-weights.csv)). The response to one reading builds evenly over ticks 0 to 9, peaks at tick 9, and then fades by about 15% a tick. That is the shape of a 10-reading average followed by a slow catch-up, the same for the three crops and for each of a crop's far contracts (five, or four on the days one has just expired). Spot crops and the basket show no response at any lag.
- *The size and sign* ([by day](results/temperature-by-day.csv)). On the hottest day (23, average 26 degrees) one degree moved CARROT futures 10.5 points once it had arrived. On ordinary days near 19 degrees it was 2.5 to 4.2, near 16 degrees about 1, at 15.6 degrees zero, and on the cold days 31 and 33 (10 degrees) it was −6.4 and −4.9. Half-days follow the same line. POTATO moves about 0.6 as much as CARROT, BROCCOLI about 0.75. A response that is linear in temperature and changes sign near 16 degrees is what a price curved like a bowl gives: lowest at a mild temperature, higher when it is hotter or colder. The fitted model uses x = (T − T0)²/2 in place of T; the pooled fit puts T0 at 13.0 for CARROT and 13.1 for POTATO but is nearly flat up to 15.5 (R² 0.0460 against 0.0435 for CARROT), and their day-by-day line crosses zero at 15.7. BROCCOLI is less well pinned: its 11.5 is the edge of the search grid (8.4 on a wider grid) and its day-by-day line crosses zero at about 14.
- *Of the six numeric weather series, only temperature* ([all series](results/weather-series.csv)). The same 45-lag regression run day by day for sunshine, rainfall, humidity, wind and soil moisture explains nothing for any target (eight-day means within ±0.05% of variance, single days −0.22% to +0.35%, against 2.8 to 3.1% of one-tick futures variance for temperature). The weather state and pest alert columns are not in this table.
- *How much it explains.* Of the futures average's move over 50 ticks, the temperature part accounts for 29 to 32% on days 22–29, 13 to 23% on days 30–36 and 14 to 27% on Day 37; over 200 ticks 26 to 27%, 12 to 21% and 15 to 21%. CARROT and POTATO have almost the same share on every day, which is the one factor the fair-value note found between them.

**As a forecast.** Because the response is late, readings already published say where the futures go next. The forecast replaces readings not yet seen by the slow level of x.

| Forecast against the realised move of the futures average | Days 22–29 (fitted) | Days 30–36 (check) | Day 37 |
|---|---:|---:|---:|
| Correlation, next 5 ticks | 0.29 to 0.31 | 0.18 to 0.24 | 0.23 to 0.26 |
| Correlation, next 10 ticks | 0.19 to 0.20 | 0.12 to 0.15 | 0.17 |
| Correlation, next 20 ticks | 0.00 | 0.00 to 0.01 | −0.01 to 0.02 |
| Worst and best single day, 5 ticks | 0.19 to 0.48 | 0.06 to 0.35 | |
| Typical size of the 10-tick forecast (points) | 0.7 to 1.1 | 0.5 to 0.8 | 0.6 to 1.0 |
| Half the bid-to-ask width (points) | 2.6 to 3.4 | 2.6 to 3.4 | 2.6 to 3.3 |

Ranges are across the three crops. Every one of the 21 check crop-days is positive. The cold days 31 to 33 are where a straight-line model has the wrong sign (−0.29 to −0.41 for CARROT), and they are also where the curved form came from, so they are not an independent check of it. With T0 set to 15.5 for all crops the check-day figure is slightly higher (0.20 to 0.28). The lead ends inside 20 ticks. Temperature's slow level does pull back toward about 19.5 degrees over the next thousand ticks, but the futures do not move with that expected return (correlation −0.08 to +0.09 on days 22–29, a scratch calculation not kept as a table): the futures already hold what is known about where the weather is heading, and only the last 10 ticks of news are late.

**What it is worth to a taker: nothing by itself.** A paper trader takes the best displayed quote in every far contract when the 10-tick forecast is beyond a threshold and holds until the opposite signal, marked at the last mid.

| Threshold (points) | Days 22–29 | Days 30–36 | Day 37 |
|---:|---:|---:|---:|
| 2 | −24,520 (1 of 8 days up) | −25,770 (0 of 7) | −57,500 |
| 3 | −7,970 (2 of 8) | −3,866 (3 of 7) | −23,924 |
| 4 | +4,027 (4 of 8) | +412 (2 of 7) | −10,010 |
| 5 | +4,587 (5 of 8) | −378 (1 of 7) | −2,199 |

A forecast of about 1 point cannot pay for a 3-point crossing. The thresholds that look positive on the fitted days are flat on the check days.

**Who trades on it on Day 37** ([by forecast](results/temperature-takes-by-forecast.csv), [takes](results/temperature-day37-takes.csv), [named fills](results/temperature-day37-names.csv)). This is a description of one live day. Nothing was fitted to it, but it is not a test either: temperature was picked out because it went with Day 37's taking in the section 15 screen, so Day 38 is the first test of "players trade on it". The counts below cover takes that printed at or through the published best quote, 61% of Day 37's far-futures lots; the other 39% printed inside the published spread and are not classified.

- Of the lots that took a bot quote in the far futures while the forecast pointed down by more than 2 points, 3% were buys. With the forecast up by more than 2 points, 92% were buys. In between it rises in step (13%, 23%, 46%, 75%, 90%). On bot days the share is 48 to 53% in every group. Weighted by lots, the direction of taking and the forecast correlate at +0.56 to +0.60.
- Our own fills name the other side. Thomas: 330 lots in the far futures, 98.5% of them the way the forecast pointed, the forecast worth 1.57 points his way on average, and he was ahead of our price by 1.7 points after 10 ticks, 4.7 after 100 and 8.0 after 500. Attis: 523 lots, 59% with the forecast, 0.14 points his way, ahead by 0.1, 1.3 and 2.2. The bots that hit our quotes: 51.5% with the forecast.
- The money is not in the takes that follow the forecast. Takes with the forecast by more than 1.5 points (17,089 lots) were ahead by 0.4 a lot after 10 ticks and 0.7 after 500. Takes made with the forecast inside half a point (20,372 lots) were behind by 1.5 after 10 ticks and ahead by 3.4 after 500, and the 5,055 lots taken against it were ahead by 8.7 to 9.7 after 500. So Day 37 had at least two kinds of futures taker: one trading temperature for a few ticks at about break-even, and one buying falls that pay over hundreds of ticks. The second is where most of the futures takers' profit sits and is still not explained.

**What this changes in section 14** ([control](results/temperature-day37-control.csv)). Section 14 found that Day 37's futures prices move with recent taking. With the temperature forecast in the same regression, the 5-tick coefficient on taking falls from 0.19–0.24 to 0.11–0.16: about 40% of that link was takers and price both following temperature. At 20 and 100 ticks the forecast explains none of it (0.13 to 0.25 with or without). The second-agent review's point stands and is sharpened: the first few ticks after a take are partly the takers knowing something visible, and the longer link is still open between "they know" and "the bots answer them".

**It also corrects section 9**, which read weather as "explains moves as they happen; no forecast". There is a forecast of 5 to 10 ticks. It was missed because the earlier test smoothed temperature and pooled days whose responses have opposite signs.

**Where it could help, none of it built.** (1) Timing: a trader that is going to take a futures quote anyway, as listen v1 does when it follows a trusted bot, can wait a few ticks when the forecast is against it. That is worth up to the forecast, about 1 point a lot. (2) Protection: on a live day a temperature trader hits resting futures quotes that are 1 to 2 points stale; moving the quote centre by the forecast removes that. Our futures quotes lost little to it on Day 37 (Thomas's 330 lots), so this matters only for a trader that quotes size. (3) The same lag applies to options through the future's price.

**Limits.** The weights were fitted on days 22–29, and the curved form was chosen with days 30–36 in view (see Status), so those days and Day 37 confirm the numbers, not the form. The observations file is assumed to show at tick t what a trader sees at tick t; that needs one probe backtest. Thomas's use of temperature is inferred from 56 fills on our quotes and from the tape, not from his code.

**Registered for Day 38's files, nothing refitted:** the 5-tick forecast correlation per crop (expected 0.18 to 0.26); the lots-weighted correlation between take side and forecast (expected well above the ±0.08 that another day's temperature gives), with the seven buy shares alongside; that correlation with the forecast shifted by −5 to +5 ticks (expected to peak at no shift); and the section 14 coefficients with and without the forecast.

**Review.** Second agent (Claude, same model, separate agent with no access to this thread's reasoning) on commit 7c03473; an independent recalculation from the raw files with its own code, not a rerun. Every number it recomputed matches: the lag weights (largest difference 5e-6), the forecast correlations on all blocks, the per-degree responses, the paper taker, the seven buy shares and Thomas's 330 lots. No look-ahead: changing readings after a tick leaves the forecast at that tick unchanged, and readings one to six ticks ahead carry no weight, so the file does not look shifted against prices. What it added: (1) the provenance point now in Status; (2) with another day's temperature or the forecast shifted by 200 ticks, the Day 37 link between take side and forecast falls to within ±0.08, so it is not chance, and it is not momentum (0.57 alone, 0.56 with the last 5, 10 and 20-tick moves in the regression); (3) the link is uneven through the day, 0.32 to 0.41 in the first 6,000 ticks and 0.72 in the last 2,000, which hold 43% of the classified lots; (4) takers trade about 23 lots a tick when the forecast is beyond 2 points against 3.4 when it is inside half a point; (5) if the reading in fact reaches a trader one tick late, the check-day correlation falls only from 0.24 to 0.22. Not recomputed by the reviewer: the gains by forecast group, the named players' gains, the ceilings and shared-factor tables. Scripts were left in the review's scratch folder and are not in the repository.

**Run.** `python3 scripts/live/temperature_lag.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR MY_TRADES_37.csv` and `python3 scripts/live/ceilings.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR`.

## 17. Do spot crops and the basket drift with the level of temperature?

**Author:** Claude (lead agent), December 7, late evening. **Status:** hypothesis, frozen fit, days and pass rule written before any run on days 30–36 or Day 37. Section 16 (temperature and the futures) is written up after this plan but was measured before it.

**Hypothesis.** Section 16 finds that every future reprices within about 10 ticks of a temperature reading, upward when the temperature moves away from a mild level and downward when it moves toward it. A future is a price for the crop at a later date. If the futures rise on bad weather at once, the crop itself may be rising more slowly while that weather lasts. The claim: the mid price of each spot crop and of the basket drifts up while smoothed temperature is far from mild and down while it is mild, for hundreds of ticks, and a trader can see the temperature.

**What was looked at on days 22–29 before writing this (and only those days).** The forward 250-tick change of each spot mid was regressed on smoothed temperature *S* (an average of the readings that weights the latest reading 1/25.5 and fades the rest, written EMA span 50) and its square. The fitted curves bottom out near 17 to 18 degrees for CARROT, POTATO and the basket, and cross zero near 13 and 22.5: prices sank about 1.5 per 250 ticks (basket 9.7) in mild weather and rose 7 to 10 per 250 ticks (basket 42) above 25 degrees. Within single days the relation had the same sign on 21 of 24 crop-days. The futures showed no such drift (R² 0.003), and none of the other five weather series added anything. The same days gave an unstable paper result: +21.9k a day at the threshold below, between −0.8k and +8.2k at five other thresholds, and day 23, the hottest, carried most of it. That is why the check below counts days, and why a failure would not be a surprise.

**Frozen fit (days 22–29).** Predicted 250-tick change = a + b·S + c·S²:

| Product | a | b | c | Lowest at |
|---|---:|---:|---:|---:|
| CARROT | 22.5686 | −2.7309 | 0.0769 | 17.8 |
| POTATO | 18.3604 | −2.2203 | 0.0619 | 17.9 |
| BROCCOLI | −1.7961 | −0.4383 | 0.0261 | 8.4 |
| VEGGIE_BASKET | 98.0329 | −12.5943 | 0.3681 | 17.1 |

BROCCOLI's curve is poorly pinned down and is kept as fitted.

**Tests on days 30–36, nothing refitted.** Days 31 and 33 are cold days, which the fit days barely contain (20 of 320 blocks below 13 degrees), so they test the shape of the curve and not only its level.

1. *Forecast.* Correlation between the prediction and the realised 250-tick change, sampled every 50 ticks, per product and day. **Pass:** the seven-day mean is above zero in all four products, and at least three of the four products are positive on five or more of the seven days.
2. *Shape.* Mean realised change by temperature band (below 13, 13–16, 16–19, 19–22, 22–25, above 25). Reported for every band; expected sign: up below 13 and above 25 for CARROT, POTATO and the basket, down between 16 and 22.
3. *Paper rule.* For each product hold the position limit long while the prediction is above +θ and short while it is below −θ, otherwise keep the position; trade toward it by taking the best displayed quote, at most its displayed size per tick; start flat at tick 200; mark at the day's last mid. θ = 1 for the crops and 5 for the basket (the best of six tried on days 22–29). **Pass:** the four products together are positive on at least five of seven days with a positive mean, and the same rule with the prediction's sign flipped has a negative mean. A second arm with θ = 4 (basket 20) and the main arm three ticks late are reported, not part of the pass rule.

**Comparators.** Doing nothing (zero) and the flipped rule. For scale, listen v1 earns 25.7k a day in spot and 24.3k in the basket on bot days by official backtest.

**Day 37.** Scored once with the same frozen fit, tests 1 to 3, on the book as published. Its mean temperature was 18.3, a mild day, so the prediction is a steady small fall and Day 37 can say little either way. Earlier player days carry no test here until their observation files are checked for a temperature column.

**Limits known beforehand.** The paper rule cannot see its own price impact or competing takers. Windows overlap, so a day is the unit that counts. Spot and basket limits are small (80, 100, 40, 30 lots), so even a true drift of this size is worth tens of thousands a day on hot or cold days and little on mild ones.

**Run.** `python3 scripts/live/temperature_drift.py LIVE_DIR TAPE_37.csv CACHE_DIR OUT_DIR`

**Result (December 7, late evening), from the committed plan at 72f4904 with nothing changed.** [Per day](results/temperature-drift.csv) · [by band](results/temperature-drift-bands.csv) · [fit](results/temperature-drift-fit.csv)

![Left: the basket's average 250-tick change by temperature band, a bowl on both the fitted and the check days. Middle: the three crops on the check days. Right: the paper rule by day with the flipped rule as a dash, positive on four of seven check days.](../../plots/mechanism-anomalies/temperature-drift.png)

| Test on days 30–36 | CARROT | POTATO | BROCCOLI | Basket | Verdict |
|---|---:|---:|---:|---:|---|
| 1. Forecast correlation, mean (days positive of 7) | 0.22 (6) | 0.08 (5) | 0.04 (5) | 0.19 (5) | **Pass by the rule as written**; see the review below |
| 2. Mean 250-tick change below 13 degrees (488 samples, days 31 to 33 mostly) | +3.8 | +2.2 | +0.1 | +14.6 | As expected |
| 2. Between 13 and 16 degrees (274) | −0.1 | −1.7 | −2.7 | −8.2 | No sign stated |
| 2. Between 16 and 19 degrees (270) | −2.4 | −0.3 | −4.6 | −9.4 | As expected |
| 2. Between 19 and 22 degrees (202) | −1.3 | −0.1 | −1.8 | −5.6 | As expected |
| 2. Between 22 and 25 degrees (61) | +1.0 | −1.4 | +4.4 | +1.3 | No sign stated |
| 2. Above 25 degrees (41 samples, 35 of them one stretch of day 34) | +5.8 | −1.2 | +1.6 | +9.1 | Too few to count: the hot side is untested here |
| 3. Paper rule, per day | +3,079 | −702 | +1,392 | +8,165 | |

**Test 3 as a whole: missed.** The four products together made +11,934 a day on days 30–36, but on four days of seven (+38.9k and +24.2k on the cold days 31 and 33, +21.4k and +11.6k on days 34 and 36; −4.3k, −2.9k and −5.4k on days 30, 32 and 35) where the rule needed five. The flipped rule lost on all seven days (−35,404 a day), so the direction carries information: about 24k a day before costs, of which crossing the spread on some nine changes of side a day takes half. Three ticks late made no difference (+11,786). The wider-threshold arm made +7,887 a day, also on four days of seven. On the fitted days the same rule made +21,935 (seven of eight).

**Day 37, scored once.** Forecast correlation +0.17 basket, +0.16 POTATO, +0.21 BROCCOLI, −0.01 CARROT. Paper rule +17,102 (basket +14.7k, POTATO +5.1k, BROCCOLI +2.1k, CARROT −4.8k); flipped −43,992; the wide arm −4,066. One mild day, as said beforehand, shows little.

**Reading, after review.** The drift is there on days it was not fitted on for CARROT and for the basket, which is two parts CARROT; POTATO is borderline and BROCCOLI shows nothing. The cold side of the curve, which the fitted days barely contained, came out with the predicted sign for CARROT, POTATO and the basket, on the strength of three cold days (31 to 33). The hot side has no test on the check days. The picture is at least coherent: bad weather raises crop prices slowly while it lasts, and the futures take the whole expected rise at once (section 16), which is why the futures show no such drift. As a trade it is small and uneven: around 12k a day on paper, of which the two cold days 31 and 33 supply 76% (the other five days average +4.1k, three of them negative), in products where listen v1 already uses the same position limits. It did not meet the rule set for it and is not a candidate by itself. Its use would be as a lean on the direction listen v1 holds in spot and the basket when no trusted bot is speaking, and that needs its own test.

**Not supported.** The gap between a far future's close and its reopening next morning (the hidden mark of section 9) goes with how far temperature is from mild at the close at 0.63 to 0.76 over 15 days, but one day (22) carries it: without that day 0.21 to 0.34. Left as a note for the fair-value topic, not a finding.

**Registered for Day 38's files, nothing refitted:** tests 1 to 3 with the fit above, and for CARROT and the basket the share of other-day temperature paths that give a forecast correlation as high as the real one. For the next day whose average temperature is below 13 or above 25: the sign of the day's move in CARROT and the basket (up).

**Review.** Same second agent, same commit, independent recalculation. All of section 17's numbers match, the plan and script are unchanged between the plan commit and the result, and the first results table was written after the plan was committed. Its corrections, applied above: (1) the forecast test passes as written, but the evidence is CARROT (mean 0.22, beaten by fewer than 1 in 1,000 placebo draws that pair a check day's prices with another day's temperature) and the basket (0.19, the same), with POTATO at 0.08 (1 in 17) and BROCCOLI at 0.04 (1 in 4); the pass rule as a whole is met by 7.2% of placebo draws, so it was a loose rule, and single-day correlations of 0.2 mean little (a placebo day has a standard deviation of 0.15 to 0.18). (2) The paper rule's direction is real against the same placebo (placebo mean −12.5k a day; the real +11.9k is beaten by 0.17% of draws), and part of it is timing within the day (the day's own temperature shifted in time gives −4.3k). (3) Days 31 and 33 carry 76% of it. (4) The bands drop one sample where smoothed temperature dipped below zero; it changes the cold basket figure from +14.6 to +14.8.

## 18. Day 38: the checks registered for it

**Author:** Claude (Opus 5.5), thread "Rebuild strategy from first principles", December 8. Asked as part of Marco's "keep going": what do Attis and Susie do that we could copy. **Status:** every check below was written into sections 14, 16 and 17 before Day 38's files existed, and is run here once with nothing refitted. The frozen fits reproduce exactly (lag weights, T0 and the drift fit differ by 0.0 from the committed tables, and every bot-day row of `flow-response.csv` is unchanged). The repeat of section 12 was not registered and is a description. Day 38's tape is used with our own takes removed (5,201 prints, 16,461 lots, all matched) except where marked; section 14's coefficients read the makers' inventory, which includes our takes (2.4 to 3.9% of far-futures lots). Reviewed by a second agent (below).

**The day.** Attis +292.9 thousand, Susie +191.3, Frank +71.4, Thomas +67.7, us +45.3 (fifth of eight). Average temperature 20.3 degrees (21.4 in the first half, 19.4 in the second), with a stretch above 25.

**Section 12 repeated: takes at the bots' quotes after short dips paid again** ([others' takes](results/takers-by-level-day38-others.csv) · [tape as published](results/takers-by-level-day38.csv) · [path](results/taker-path-day38.csv)).

| Takes exactly at the bots' best quote, Day 38, ours removed | Lots | Paid a lot | Result after 100 ticks, a lot | After 500 | Total after 500 | Total at the close |
|---|---:|---:|---:|---:|---:|---:|
| Basket | 10,276 | 5.64 | +2.01 | +6.84 | +70,242 | +124,421 |
| Crops | 33,634 | 2.27 | +0.91 | +1.81 | +61,000 | +119,179 |
| Futures | 137,611 | 2.77 | +0.67 | +0.99 | +136,866 | +209,691 |
| Options | 9,531 | 3.25 | +0.77 | +2.17 | +20,686 | +38,840 |
| All | 191,052 | | | | **+288,794** | **+492,131** |

Counting prints through the best quote as well gives 198,262 lots, +306,358 after 500 ticks and +495,940 at the close. The tape does not name takers, so these figures mix the players' takes with the bots' own takers, which lose about 199 thousand a day at the bots' quotes on bot days, and they are measured at mids, not by the exchange (which gave the other seven entrants about 517 thousand, Buju's −104 thousand included). Read it as: taking after dips paid on Day 38 as on Day 37. Futures volume more than doubled (137.6 thousand lots against 59.3). The same V (tape as published): before a buy the price had been 3.3 to 6.2 higher 100 ticks earlier (basket 8.2) and it is 3.3 to 4.1 higher 100 ticks later (basket 7.4); 500 ticks later 3.9 to 4.9 (basket 13.0). On bot days 34–36 the same kind of take loses its spread at every horizon.

**Section 14's size test: no push by size at one tick; beyond that the test cannot tell** ([table](results/size-push.csv), [script](scripts/live/size_push.py)). Days 37 and 38 pooled, 6,114 crop-ticks on which every far-futures print took a bot quote one way and cleared exactly the size the bots displayed (12.8 lots on average). The move of the crop's futures average in the take's direction, regressed on the lots, with one intercept per day, crop and number of contracts taken:

| Ticks after | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|
| Points a lot | +0.0039 | +0.0047 | +0.0064 | +0.0041 | +0.0034 |
| Standard error | 0.0043 | 0.0060 | 0.0071 | 0.0081 | 0.0091 |

A per-lot push predicted about +0.015. At one tick that is 2.6 standard errors above what was found (2.2 with standard errors that allow for uneven noise and for nearby ticks moving together), at two ticks 1.7; at three to five ticks the test cannot tell +0.015 from zero. The review found a weakness in the design: keeping only takes that cleared exactly the displayed size keeps large displays only for takers who wanted large amounts, so within the sample the lots are not purely the bots' draw (and on 332 crop-ticks more traded at the best price than was displayed). Its alternative, all 8,050 one-way crop-ticks at the best quote with the displayed size standing in for the lots, gives +0.0061, +0.0122, +0.0147, +0.0158 and +0.0125 a lot at one to five ticks (standard errors 0.005 to 0.010), which at two to four ticks cannot be told from +0.015. So a push by size is unlikely at one tick and open beyond it. Pooling later live days in both designs would settle it.

**Section 14's three coefficients on Day 38, nothing refitted** ([table](results/flow-response-day38.csv)). Standardised, CARROT, POTATO, BROCCOLI:

| Window | Next price change on past taking (Day 37; largest bot day) | Next price change on past price change | Next taking on past price change |
|---|---|---|---|
| 5 ticks | +0.37, +0.36, +0.29 (+0.19 to +0.25; +0.04) | −0.07, −0.10, −0.01 | −0.20, −0.14, −0.20 |
| 20 ticks | +0.22, +0.18, +0.20 (+0.14 to +0.21; +0.07) | −0.02, −0.04, +0.00 | −0.23, −0.17, −0.22 |
| 100 ticks | +0.12, +0.01, +0.16 (+0.18 to +0.28; +0.19) | −0.07, −0.05, −0.10 | −0.23, −0.13, −0.11 |

All three of section 14's statements hold again at 5 and 20 ticks: the price moves with recent taking, not with its own past, and the takers trade against the last move. At 100 ticks the first coefficient is inside the bot-day range. Bursts (20 lots or more one way in a tick) were two to six times as common as on Day 37 (294, 219, 223 against 143, 34, 116), but a taker on the burst tick was no longer ahead after the spread at 500 ticks (−0.09, −0.10, +0.95 a lot, against +1.8 to +2.7 on Day 37), nor was a follower one tick late (−0.23, −0.37, +0.22) ([bursts](results/burst-path-day38.csv)).

**Section 16, the temperature checks** ([forecast and paper taker](results/temperature-by-day-day38.csv) · [takes](results/temperature-day38-takes.csv) · [buy shares](results/temperature-takes-by-forecast-day38.csv) · [shift](results/temperature-shift-day38.csv) · [names](results/temperature-day38-names.csv) · [control](results/temperature-day38-control.csv)).

- *5-tick forecast correlation* (expected 0.18 to 0.26): **0.38, 0.38, 0.33**, above the expected range. The temperature part explains 47%, 47% and 36% of the futures average's 50-tick moves (Day 37 14 to 27%).
- *Take side against the forecast, by lots* (expected well above ±0.08): **+0.75, +0.79, +0.69** (Day 37 +0.56 to +0.60). Buy shares across the seven forecast bands, from down by 2 or more to up by 2 or more: 3%, 4%, 8%, 44%, 89%, 95%, 98% (bot days 48 to 53% in every band).
- *The same with the forecast shifted* by −5 to +5 ticks (expected to peak at no shift): it peaks at no shift in all three crops and falls to +0.05 to +0.24 at five ticks either way.
- *Section 14's link with the forecast in the regression:* at 5 ticks the taking coefficient falls from 0.37, 0.36, 0.30 to 0.20, 0.19, 0.17, so about half of it is takers and price both following temperature; at 20 ticks the forecast explains none of it (0.22, 0.17, 0.20 alone; 0.23, 0.18, 0.21 with it), and at 100 ticks adding it raises the taking coefficient (0.10, 0.01, 0.11 to 0.16, 0.06, 0.14).
- *Who:* Thomas 2,212 lots on our futures quotes, 97.4% the way the forecast pointed (Day 37 98.5% of 330), ahead by 2.1, 3.0 and 3.6 after 10, 100 and 500 ticks. Attis 609 lots, 77% with it (Day 37 59%), ahead by 1.6, 2.8 and 4.3. Susie 104 lots, 62%. The bots that hit our quotes 46%.
- *Where the takers' futures money was, described:* takes with the forecast by 1.5 points or more (50,245 lots) +1.42 a lot after 500 ticks; within half a point (30,842) +1.97; against it by 0.5 to 1.5 (4,260) +5.1; with it by 0.5 to 1.5 (52,506) −0.28. On Day 37 the takes with the forecast earned +0.7 and those against it +8.7 to 9.7. The paper taker on the forecast alone made +3.6 to +10.0 thousand at thresholds 2 to 5 (Day 37 −2.2 to −57.5 thousand); at thresholds 4 and 5 only CARROT trades, 185 lots at 5.

**Section 17, the drift checks** ([per product](results/temperature-drift-day38.csv) · [bands](results/temperature-drift-bands-day38.csv) · [placebo](results/temperature-drift-placebo-day38.csv)).

| Day 38 | CARROT | POTATO | BROCCOLI | Basket |
|---|---:|---:|---:|---:|
| 1. Forecast correlation (days 30–36 mean) | **0.38** (0.22) | 0.13 (0.08) | 0.06 (0.04) | **0.27** (0.19) |
| Other days' temperature paths reaching it | 0 of 16 (largest 0.27) | | | 2 of 16 (largest 0.41) |
| 2. Mean 250-tick change above 25 degrees (23 samples) | +11.1 | +7.6 | +3.9 | +48.4 |
| 2. Between 16 and 22 degrees (109 samples) | −2.4 | −1.0 | −1.3 | −8.7 |
| 3. Paper rule | +9,267 | +4,662 | −614 | +10,722 |

- *Test 1* as registered: CARROT's correlation is beyond every other day's temperature path; the basket's is beaten by 2 of 16, so on its own day it is not distinguishable from chance.
- *Test 2:* the hot side of the curve, untested on days 30–36, came out as predicted: up above 25 degrees in CARROT, POTATO and the basket, down between 16 and 22. The 23 hot samples are overlapping 250-tick windows from about three stretches of the day, so they are few independent observations.
- *Test 3:* the four products made **+24,037** together (flipped −49,064; three ticks late +24,990; the wide arm +1,636). One day, so it counts toward the five of seven that section 17 asked for and decides nothing alone.
- The registered sign check for a day averaging below 13 or above 25 degrees does not apply (20.3).

**Reading.** Most of what was registered repeated on Day 38: takes at the bots' quotes after short dips paid, the price moved with recent taking at 5 and 20 ticks, the takers traded against the last move, and futures takers followed the temperature forecast more closely than on Day 37. What did not repeat: at 100 ticks the link with taking was inside the bot-day range, takers on burst ticks were no longer ahead after 500 ticks, the basket's drift did not clear its placebo, and the size test is a null at one tick and open beyond it. A large part of the futures taking follows the temperature forecast, and Thomas trades almost nothing else there; Attis follows it more than on Day 37. The temperature forecast itself worked better on Day 38 than on the average day of any earlier block. Whether a take moves the price by its size is open beyond one tick, so we cannot count on our own takes moving the price for us. Two things here are new evidence for a trader. First, the drift of spot CARROT with the level of temperature held on a fresh day, including its hot side (the basket's did not clear its placebo): section 17 proposed it as a lean on the direction listen v1 holds in spot and the basket when no trusted bot is speaking, which is the "stale position" that the fair-value note's section 22 found losing on Day 38. Second, the 10-tick futures forecast is what the biggest futures takers use; for us it can only time takes we were going to make anyway (worth up to about a point a lot), because it does not pay its spread by itself on bot days.

**Limits.** One live day. Section 14's futures follower (part B) had already failed on Day 37 and was not rerun. The size test pools two days and still cannot reject a push at three to five ticks. Takes are classified by price against the bots' recorded quotes; prints inside the spread are not classified. Results are against mid prices, not the exchange's marks. The placebo has 16 draws, so its smallest step is 6%.

**Reproduce.** With `HARVEST_DATA` holding the round 3 files as `raw/round_3/` and `HARVEST_LIVE_DAY=38`, run into a scratch folder: `scripts/live/temperature_lag.py LIVE_DIR TAPE_38.csv CACHE OUT MY_TRADES_38.csv`, `temperature_drift.py LIVE_DIR TAPE_38.csv CACHE OUT`, `temperature_live_checks.py LIVE_DIR TAPE_38.csv CACHE OUT`, `flow_response.py LIVE_DIR TAPE_38.csv CACHE2 OUT`, `takers.py LIVE_DIR OUT` (once with the published tape, once with `TAPE_38.csv` in its place); the Day 38 rows of each table are the `*-day38.csv` files here. `size_push.py results/size-push.csv DAY37_DIR:37 DAY38_DIR:38`. `TAPE_38.csv` is Day 38's tape without our takes, made as in `day37_replay.py`. The live-day files are not in the repository.

**Review.** A second Claude agent (same model, separate context) on 1a16b0f, from the raw files with its own code. Reproduced independently: the removal of our takes (Day 37 623 prints and 3,220 lots, Day 38 5,201 and 16,461), the size test's 6,114 crop-ticks and every slope to four decimals, the takers table (+288,793 and +492,130, rounding), the take-side correlations (0.750, 0.795, 0.689 with its own forecast code; the repository's forecast function equals its own to 1e-13, and changing readings after a tick leaves the forecast at that tick unchanged), the shift check, the 5-tick forecast correlations, and the drift correlations, placebo and bands. Reran: `flow_response.py` with its own Day 38 tape; the 135 bot-day rows are unchanged and the Day 38 rows equal the tables here. Not checked: the drift paper rule, the named players' gains. No look-ahead found. Its corrections, applied above: the size test's wording and design (its alternative design and standard errors are quoted), the classification of takes and the comparison with the entrants' P&L, the burst ratio, the 100-tick control, the paper taker's trades, the few hot samples, the reading's "every point", the basket's drift, and that section 14's coefficients include our takes. Its scripts are in [`fair-value/scripts/review7/`](../fair-value/scripts/review7/) (`a1_*` size test, `a2_*` takers, `a3_*` and `lookahead.py` temperature takes, `a4_*` drift).

**Question for the next reviewer.** Does `size_push.py` pick the right crop-ticks (every print in the crop's far futures a one-way take at the best quote, each contract cleared to exactly the displayed size), and does an independent count of those ticks on Day 38 give the same slope at one and two ticks?

## 19. Are the winners market makers? Makers and takers on Days 37 and 38

**Asked by Marco, December 8, 9:29 PM ET:** "I think what they're really doing is just market making and target the fair value correctly. But somehow we are still never able to figure out the correct fair value and make a good enough bid-ask spread to capture all the profit. Verify if this is true that Attis and Susie are primary market makers, or their trading pattern reveals some different strategy." **Author:** Claude (lead agent). A description of the two live days from the exchange's files. Nothing was fitted, nothing was built, and no live submission was made.

**The two predictions.** If the winners are market makers with a good fair value, most of their lots are fills on their own resting quotes, they earn the edge at the fill, and the resting side of trades inside the bots' spread keeps money afterwards. Section 12's reading of Day 37 predicts the opposite: the winners cross the middle of the market on most lots, they pay at the fill, and the money sits in orders that take the bots' quotes.

**What the files can show.** The tape names nobody; only our own fills name the other side. Each print is placed against the bots' best quotes at its tick. *At the bots* means the price is at or through the bots' best bid or ask: an order priced to cross the whole spread. *Inside* means the price is strictly between them: at least one side was an order priced inside the spread. The *taker* is the side that crossed the mid (bought above it or sold below it) and the *maker* is the other side. Every fill of ours is removed from the tape first, so the tables are everyone else. Section 12 kept the lots where others hit our quotes, which is why its Day 37 totals differ a little. Results are against mid prices.

**Where the other entrants' money is.**

| | Day 37 | Day 38 | Bot days 34–36, a day |
|---|---:|---:|---:|
| Lots at the bots' quotes | 104,591 | 197,325 | 81,204 |
| Spread those takers paid | 319,445 | 587,776 | 270,120 |
| Takers' result after 500 ticks, spread paid | **+388,314** | **+304,384** | −228,225 |
| Takers' result at the close | +260,358 | +491,976 | −222,915 |
| Lots inside the spread | 111,644 | 151,066 | 0 |
| Edge those makers collected at the fill | 138,725 | 208,575 | |
| Makers' result after 500 ticks | **+780** | **−59,718** | |
| Makers' result at the close | +67,030 | −54,837 | |
| What the other entrants made that day (leaderboard) | 403k | 517k | |

By family the takers at the bots' quotes were ahead after 500 ticks in every family on both days (Day 37: basket +13.2 a lot, crops +3.8, futures +2.4, options +2.4; Day 38: +6.5, +1.9, +1.0, +2.2). The makers inside the spread were ahead in the basket, futures and options on Day 37 and behind in the crops; on Day 38 they were behind in the basket, crops and futures and level in options. Split by distance from the mid (thirds of the half spread, [`makers-takers-bands.csv`](results/makers-takers-bands.csv)), no band keeps its edge in every family on both days: the innermost third of futures and options did (+0.7 to +2.1 a lot at 500 ticks), the crops lost in the inner two thirds on both days, and the outer third of futures lost 2.5 and 3.7 a lot.

On bot days nothing prints inside the spread, and the orders that take the bots' quotes are the taker bots, which lose their spread. On the live days the same kind of order makes money. The taker bots are still there on a live day and the tape cannot tell them from players, so the players' share of the takers' result is at least what the table shows if the taker bots still lose.

**By name: our own fills.** A player who trades with us either crossed the mid to do it (it paid) or earned the edge (we crossed the mid). "With a take" is the share of its lots on ticks where the rest of the tape also shows a take at the bots' quote in the same product and direction; across all ticks that happens in 5% of crop cells and 6% of futures cells on Day 38.

| Day | Player (its P&L that day) | Lots with us | It crossed the mid | It paid, a lot | Its result at 100 ticks | at 500 ticks | Mid's move its way in the 100 ticks before | With a take |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 38 | Attis (+292.9k) | 1,956 | 97% | 1.35 | +1.71 | +3.43 | −3.3 | 43% |
| 38 | Susie (+191.3k) | 1,558 | 98% | 1.45 | +1.73 | +2.41 | −2.8 | 36% |
| 38 | Thomas (+67.7k) | 2,928 | 99% | 1.92 | +2.82 | +3.87 | −5.0 | 93% |
| 38 | Frank (+71.4k) | 1,530 | 98% | 1.31 | +0.66 | +0.93 | −2.0 | 28% |
| 38 | Buju (−104.1k) | 430 | 26% | | | | | |
| 38 | Arien (−1.9k) | 97 | 40% | | | | | |
| 37 | Attis (+175.7k) | 1,855 | 92% | 0.94 | +0.85 | +2.11 | −0.2 | 21% |
| 37 | Susie (+168.6k) | 2,547 | 89% | 1.57 | +1.49 | +4.57 | −2.3 | 4% |
| 37 | Thomas | 423 | 100% | 2.33 | +4.47 | +9.18 | −2.1 | 100% |

Results are after what the player paid, for the lots where it crossed the mid. The share that crossed the mid is mostly a property of our own orders: on Day 38 bots filled 16,182 of the 16,715 lots where we crossed the mid, so a player could meet us almost only by hitting our quote (7,965 lots) and only 533 lots of our takes met a player. It says what happened when they hit our quote, not how much they rest. The two players we met mostly on the earning side are Buju (320 of 430 lots, +3.20 a lot at the fill, −3.97 after 500 ticks) and Arien (58 of 97, +2.84, −9.2), the two who lost money on Day 38. Attis earned the edge on 59 lots and Susie on 31. In crops on Day 38, Attis, Susie and Frank met our one-lot quote with no take at the bots' quote on the same tick about three times in four (with a take: 23%, 26%, 28%); in futures and the basket Attis and Susie came with a take 71 to 100% of the time (Frank: 10 basket lots, all; 26 futures lots, 27%). A named taker bot that hits our crop quote also comes without a take four times in five (19.9% with one), because quotes inside the spread fill it first, so the share without a take does not by itself show an order priced short of the bots' quote. What does set the players apart is that our lot was the only print in its product, tick and direction on 45% (Attis), 37% (Susie) and 38% (Frank) of their crop fills, against 15% for the named bots. Thomas comes with a take nearly always. Where our resting quote was filled at the bots' own price, one tick better for us than our quote (the other order was priced at the bots' quote), the lots were Thomas 621, Susie 129, Attis 105 on Day 38.

**Against our own signal (Day 38, the entry replayed).** Of the lots where they crossed the mid to trade with us:

| | We had no side | The same side as ours | Against our side |
|---|---:|---:|---:|
| Attis: lots, and its result at 500 ticks | 814, +1.86 | 633, +5.07 | 437, +3.90 |
| Susie | 752, +1.44 | 449, +4.67 | 310, +1.18 |
| Thomas | 910, +4.34 | 1,056, +8.14 | 931, −1.45 |
| Frank | 808, +1.26 | 389, −0.52 | 296, +1.93 |

**Inventory.** The files show no player's position. Against our quotes alone, on Day 38 their fills come in one-way runs: 70 to 88% of Attis's, Susie's and Frank's crop fills are on the same side as that player's previous fill in the product (pooled over the three crops 82%, 78% and 85%; the named bots on the same quotes 63%). Susie bought 177 more POTATO from our quotes than she sold to them and the running net travelled 191 lots; Attis sold 135 more than he bought (range 156); Frank sold 92 more CARROT (range 111). The limits are 100 and 80 lots each way. Thomas in futures is close to two-way (48 to 60% same side, net under 30). The exchange's inventory columns for the bot makers swing one to two times as far on the live days as on bot days ([`makers-takers-inventory.csv`](results/makers-takers-inventory.csv)) and cannot separate players from taker bots, so they add nothing by name.

**Reading.** The winners are not earning the spread. On both days the orders that crossed to the bots' quotes were ahead +388 and +304 thousand after 500 ticks and +260 and +492 thousand at the close, the same size as what the other entrants made (403 and 517 thousand). The sums are not the same thing: the tape figure includes the taker bots, leaves out the fills against us (players made 25 and 27 thousand from us at the close) and positions carried in, uses mids, and at the close is the difference of one-way totals of 1.1 to 2.5 million; the 500-tick figure is the sturdier one, with buys and sells both ahead on both days. The side that did not cross the bots' mid on everything that printed inside the spread (the tape cannot say which order rested) kept between −60 and +67 thousand of the 139 and 209 thousand it collected at the fill. By name, when Attis and Susie hit our quotes they paid 0.9 to 1.6 a lot and were ahead 2.1 to 4.6 a lot 500 ticks later; that they crossed the mid on 89 to 98% of the lots they traded with us is mostly our own order mix (above). The players we did find on the earning side lost money on those lots, which are the 320 and 58 lots our own signal chose to take; that is not evidence about resting in general. Day 38 says the same as Day 37.

What holds in Marco's idea is the fair value. They act on a price of their own that differs from the bots' mid, and they are right about it: on Day 38 the mid moved 2 to 5 against them over the 100 ticks before they traded (Day 37: Susie 2.3, Thomas 2.1, Attis 0.2) and their way afterwards. In the crops our lot was the only print in that product, tick and direction on 37 to 45% of their fills (named taker bots: 15%), so there the order was one lot or priced short of the bots' quote, which is where our one-lot quotes sit; that much looks like a quote around a different fair value. But the profit is the move that follows, not the spread: our own quotes collected 22 and 25 thousand at the fill on the two days and were 22 and 26 thousand behind after 500 ticks.

Their fair value is not our signal. On Day 38, 43, 50 and 54% of Attis's, Susie's and Frank's lots came when our signal had no side and a fifth to a quarter went against it; Attis and Susie made money in all three cases. It is only partly a moving average of the price: their side agrees with the sign of (average − mid) on 49 to 79% of lots on Day 38 across spans of 20 to 1,000 ticks (mostly 59 to 75%) and on 27 to 78% on Day 37, with Attis's futures on Day 37 at 27 to 49% (the reviewer's recomputation with no later data, `a5_runs_bands.py`). Sections 12 to 16 already found what it partly is: takes come after a short fall and before a recovery, and in futures they follow the temperature forecast.

**Other explanations, and what would tell them apart.** A quoter around a better fair value and a taker with a forecast send the same orders when their price is far from the mid, so the fills against us cannot separate them. They differ when the price is near the mid: the quoter rests on both sides there and collects from taker bots, the forecaster is absent. The resting side's result is the evidence for the second, with one caution: it is a total over all players, and a profitable quoter could be hidden behind a losing one of similar size (Buju lost 104 thousand on Day 38). Our own takes meet the bots' quotes before any player's, so our fills cannot show how much a player rests.

**Registered for Day 39's files** (one run, same script): takers at the bots' quotes ahead after 500 ticks in all four families; the resting side inside the spread below +70 thousand at 500 ticks and at the close; Attis and Susie cross the mid on at least 85% of the lots they trade with us (the review showed this one passes almost whatever they do, so two counts replace it as the test of resting and of orders priced short: of the lots where a take of ours is filled by a player, who gets them (Day 38: Buju 320 of 533, Attis and Susie 90), and the share of crop fills where ours is the only print, players against named bots (Day 38: 37 to 45% against 15%)).

**Day 39, scored** (same script, `python3 scripts/live/makers_takers.py OUT /home/user/data/raw/day39:39 --sides 39`; tables `results/makers-takers-*-day39.csv`; counts from the reviewer's `a4_alone.py` run on Day 39). Takers at the bots' quotes were ahead after 500 ticks in the crops (+2.19 a lot on 37,281 lots, +81.6 thousand) and the basket (+8.68 on 9,798, +85.0 thousand) but **not in the futures (−0.18) or the options (−2.26)**, so the first check fails in two of the four families. The resting side inside the spread kept −4.5 thousand after 500 ticks and −144.8 thousand at the close, below +70 thousand: holds. Among players, Buju filled 230 of the 300 lots of our takes that met a player (Arien 34, Attis 18), as on Day 38. Our crop lot was the only print in its cell on 45% of Attis's fills, 43% of Frank's and 30% of Susie's, against 15% for the named bots (Day 38: 45, 38, 37 and 15%). When Attis, Susie, Frank and Thomas hit our quotes they were again ahead after 500 ticks in the crops (2.1 to 4.0 a lot). The picture of section 19 holds for spot and the basket; on this day the futures takers at the bots did not win.

**Limits.** Two live days. Names only where a player met our orders, which were one-lot quotes on Day 38 and flow v5's larger quotes on Day 37. Mid prices, not the exchange's marks. Prints at the mid (10% of inside lots on Day 37 and 7% on Day 38; 15% and 11% in the crops, none in options) have no taker and are left out of the results. A print inside the spread between two players is zero-sum between them, so the makers' totals mix lots lost to other players with lots won from taker bots.

**Reproduce.** `HARVEST_DATA=<round 3 root> python3 scripts/live/makers_takers.py OUT DAY37_DIR:37 DAY38_DIR:38 --sides 38` writes the six `makers-takers-*.csv` tables here. The live-day files are not in the repository.

**Review.** A second Claude agent (same model, separate context) on 28b76bf, from the raw files with its own code. Independent calculation: the tape without our fills, all 20 rows of the tape table (largest difference 0.0005), the bands table, the by-name table on both days, the crops shares and their baseline. Rerun: the author's script, all six tables byte for byte; `makers-takers-ours.csv` was rerun only. Its answer to the question asked: the price file's quote at a tick is the book before that tick's trades (on bot days no lot at a best quote exceeds the displayed size, and the previous tick's quotes would put a quarter of bot-day lots inside the spread, where nothing can print), so the own-tick quotes are the right ones; with results measured from the previous tick's mid the totals are +390/+300 and −0.3/−59 thousand, and in no variant do the makers inside make more than +67 thousand or the takers at the bots fall behind in any family. It added that the takers' 500-tick result at the bots is positive in 42 of 65 products on Day 37 and 48 of 64 on Day 38, in 7 of 8 quarter-days, and for buys and sells separately. Its corrections, applied above: the share of prints at the mid, the comparison with the entrants' totals, that the tape cannot say which order rested, what the earning side kept, that the crossed-the-mid share is mostly our own order mix, the losing resters, the move before on Day 37, the crops paragraph (taker bots also come without a take; the only-print share is the evidence), Frank in futures, the signal shares, the moving-average sentence, the same-side shares and their baseline, and the third registered check. Not checked: what the `oi_` columns are, the leaderboard figures, the exchange's marks, the expiring futures' settlement (about 2% of lots). No look-ahead found. Its scripts are in [`fair-value/scripts/review8/`](../fair-value/scripts/review8/) (`a1_*` to `a5_*`). **Question for the next reviewer:** on Day 39's files, do the two counts above (who fills our takes, and the only-print share) come out as on Day 38?

## What this does and does not show

- The follower listens through our own fills. It only hears a bot when that bot trades with one of our resting quotes, so it needs quotes in the market to work, and it hears B45 in the basket about 15 times a day.
- The paper trade assumes the whole position is filled at the bots' best quote on the tick the count crosses. The inner basket quote shows 3 to 8 lots, so a real trader needs several ticks to reach 30. The signal lasts hundreds of ticks, so that should cost little, but it is not measured.
- The official backtest replays recorded prices. It cannot show whether other players react to the same bots, or whether the bots are there, with the same codes and jobs, on a live day. Day 37's fills (section 7) show the same codes present on a live day.
- 24 bots were scored on four product groups and several horizons on the same eight days the informed set was picked from. Days 30–36 are the only check so far, and they were scored for seven settings at once; the pass rule named one of them beforehand.
- B04 and B16 are in the set because their trades lead prices for 100 ticks, but following them does not pay for the spread. A set of B45 and B29 alone was not tested and would need fresh days.

## Reproduce

```
export HARVEST_DATA=/path/to/round3/csvs
python3 research/hypotheses/mechanism-anomalies/scripts/structure.py     # quotes, sizes, tick changes, jumps
python3 research/hypotheses/mechanism-anomalies/scripts/figures.py       # figures into research/plots/mechanism-anomalies/
```

The three probes under `scripts/probes/` are complete trader files. Run each as an official backtest on the days named above and read the result from the log lines of the last tick (the exchange keeps about 4,500 characters of log per run, so each probe prints compact rows). Bot markouts, follow results and paper trades in `results/` were typed from those logs.

**Review.** No second agent has reviewed this topic. The numbers in sections 3 and 4 come from one implementation run on the exchange; sections 1 and 2 from one script over the price files. **Question for a reviewer:** recompute B45's and B29's basket markouts from the raw fill lists of the official backtests rather than from the probe's own logger, and confirm the probe's fair value uses nothing later than the tick it is stamped with.
