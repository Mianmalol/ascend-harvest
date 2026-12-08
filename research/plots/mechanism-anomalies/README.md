# Mechanism anomalies

Four figures from the December 6–7 search for places where the market departs from the simplest model, and for the cause of each departure. Bot days 22–29 were used to look, bot days 30–36 to check; the player days were not used. [Study, tables and limits](../../hypotheses/mechanism-anomalies/README.md)

## 1. Are quote widths and sizes bell-shaped?

![Histograms for the basket and the three crops. The bid-to-ask width of the inner and of the outer quote pair is flat over a short range with half-height end bars; the lots shown per quote are flat over two ranges; lots per trade on the tape form a staircase.](quotes-and-sizes.png)

**Expected.** Written before plotting: if the bots quoted a fixed width there would be one bar; if they reacted to volatility or inventory the widths would be bell-shaped or skewed and would cluster in time. Sizes were expected to be round numbers.

**Observed · a departure.** Widths are flat over 9–15 (basket, inner pair), 4–7 (CARROT), 3–6 (POTATO) and 5–8 (BROCCOLI), with the two end values half as frequent as the middle ones; the outer pairs are flat over 21–29, 10–15, 8–12 and 11–17. Sizes are flat over two ranges per product (basket 3–8 and 8–19 lots). Trade sizes on the tape are a staircase. Days 22–29, 80 thousand ticks per product; days 30–36 give the same ranges.

**Possible explanations.** Two market-maker bots each draw a width and a size evenly from a continuous range every tick and round to whole ticks, which gives exactly the half-height ends. The staircase in trade sizes is several taker bots with different size ranges added together. An alternative, that the widths respond to something we have not plotted, would leave the histogram uneven.

**Test.** Width against the previous tick's width, and against recent trading: both should show no relation if the draw is fresh each tick. Not run.

**Reproduce.** `python3 research/hypotheses/mechanism-anomalies/scripts/structure.py`, then `figures.py` in the same folder; [table](../../hypotheses/mechanism-anomalies/results/quote-structure.csv).

## 2. Are one-tick price changes normal?

![Left: one-tick changes of CARROT and POTATO follow a normal curve while BROCCOLI has isolated changes of 14 to 44 far outside it. Right: the share of a BROCCOLI jump remaining falls to about 0.86 after 50 ticks and 0.66 to 0.81 after 200 ticks.](broccoli-jumps.png)

**Expected.** Written before plotting: close to normal for all three crops, since an [earlier figure](../spot-returns/README.md) had only shown a spike at zero from price rounding.

**Observed · a departure for BROCCOLI only.** CARROT and POTATO have excess kurtosis of 0.1–0.2. BROCCOLI has 486: 59 one-tick changes larger than 10 on days 22–29 and 52 on days 30–36, sized 14–44, up and down equally, with exponential waits averaging about 1,200 ticks. After a jump the share still in the price is 0.87 and 0.86 at 50 ticks and 0.81 and 0.66 at 200 ticks (first and second block; standard error 0.03–0.09).

**Possible explanations.** A memoryless jump term in BROCCOLI's hidden price, with a partial give-back built in. Or the give-back is the two market-maker layers overshooting and settling. Weather, pest alerts and the earlier price path do not predict the jumps.

**Test.** The fade on Day 37's jumps, about seven of them. A fade trade would earn 3–8 points seven times a day against a spread of 5–8, so it matters little either way.

**Reproduce.** As above; [jumps](../../hypotheses/mechanism-anomalies/results/jumps.csv) · [fade](../../hypotheses/mechanism-anomalies/results/jump-decay.csv).

## 3. Are all the bots that trade with us alike?

![Left: price move in the bot's direction 100 ticks after it trades with us, for eight spot bots in the three crops. The four large ones are between minus 0.4 and minus 0.6; B29, B04, B45 and B16 are between plus 1.4 and plus 2.9. Right: in the basket the same four bots' trades are followed by moves of 5 to 25 over 500 ticks, above the cost of crossing the spread for B45 and B29, while the big takers' line stays just below zero.](bots.png)

**Expected.** Written before the split: no difference. The [order-flow study](../../hypotheses/order-flow/README.md) had found the bots' takers uninformed on average, and the tape carries no names.

**Observed · a departure.** Every one of our fills names the bot on the other side. Four big takers (B07, B13, B21, B38) are 85% of the spot lots that take our quotes, and the price moves 0.4–0.6 against them within 100 ticks in the crops. Four small ones trade ahead of moves: B45 by +2.0 to +2.7 in the crops at 100 ticks (8 of 8 days) and +24.7 in the basket at 500; B29 by +21 in the basket at 500; B16 and B04 by +1.6 to +3.6 in the crops at 100, fading afterwards. A futures bot, B47, does the same (+6.9 at 500, 8 of 8 days). Official backtests of days 22–29 with flow v1's quotes.

**Possible explanations.** The simulation contains noise traders and a few informed traders who can see where the hidden price is heading. Or the small bots simply trade when the quote is stale; that would give a move no larger than the quote noise (1–3), not one that keeps growing for 500 ticks. Or it is chance: 24 bots were scored over several horizons.

**Test.** Figure 4: the same names on days 30–36, and a placebo set of names under the same rule.

**Reproduce.** Run [`bot_markouts.py`](../../hypotheses/mechanism-anomalies/scripts/probes/bot_markouts.py) as an official backtest on days 22–29 and read its last log lines; [table](../../hypotheses/mechanism-anomalies/results/bot-markouts.csv).

## 4. Does following the informed bots pay after the spread?

![Left: daily basket paper profit of holding 30 baskets the way five named bots last traded, positive on 11 of 15 bot days and averaging plus 8.3 thousand on days 22 to 29 and plus 9.2 thousand on days 30 to 36, while the same rule on three other bots' names loses 5 to 32 thousand every day. Right: per-lot result of copying single bots, similar in both blocks: B45 and B29 in the basket plus 22 to 32, B47 futures plus 9, the big takers minus 6 to minus 12.](follow-informed.png)

**Expected.** Written before days 30–36 were read, with the names (B04, B16, B29, B45, B47), the rule (half-life 500 ticks, threshold 1.5) and the placebo fixed on days 22–29: basket paper P&L above zero on average and on at least 5 of 7 days, placebo below zero. If the names were a chance pick from 24 bots, the second block should look like the placebo.

**Observed · consistent.** +9,223 a day on days 30–36 (5 of 7 days) after +8,265 on days 22–29 (6 of 8); the placebo lost 19,376 and 20,198 a day and was negative on all 15 days. Copying B45 in the basket one tick later made +22.0 per lot after 2,000 ticks in the first block and +32.3 in the second; B29 +23.3 and +28.7; B47 futures +9.1 and +9.0. CARROT under the same rule made +2,785 then +5,051 a day; POTATO +4,138 then −64.

**Possible explanations.** These bots are the simulation's informed traders and their direction is news for hundreds of ticks. Or the rule earns from something other than the names, which the placebo rules out. Or the paper trade flatters: it fills 30 baskets at the best quote in one tick and sends no orders, so it cannot lose a race or use up the position limit that quoting needs.

**Test.** A trader that sends the orders, in official backtests of days 22–36 against flow v1 and flow v2. Then Day 37's live fills: are the same codes there, and do their trades still lead the price when players are present?

**Reproduce.** Run [`bot_paper.py`](../../hypotheses/mechanism-anomalies/scripts/probes/bot_paper.py) and [`bot_follow.py`](../../hypotheses/mechanism-anomalies/scripts/probes/bot_follow.py) as official backtests on days 22–36; [paper trades](../../hypotheses/mechanism-anomalies/results/bot-paper.csv) · [per lot](../../hypotheses/mechanism-anomalies/results/bot-follow.csv).

## 5. What did the winners do on the first live day?

![Six panels. a: Day 37 profit by entrant, Attis plus 175.7 thousand, Susie plus 168.6, Frank plus 51.8, Thomas plus 7.8, Jerry and Arien about zero, Marco minus 11.2. b: for ten product groups, the share of the day's traded lots that printed at the bots' quotes and one, two or three or more ticks inside them; 46 to 66 percent of futures lots printed at the bots' quotes, and a third to a half of crop and option lots two or more ticks inside. c: our share of each group's lots, 2 to 6 percent in crops, 2 to 10 in futures, 13 to 27 in options, 19 in the basket. d: the average price path around Susie's 78 option trades with us, a V with the trade at the bottom: BROCCOLI 18 higher 500 ticks before and 20 to 25 higher 500 to 600 ticks after. e: on 42 bot crop-days the next day's opening far-futures price minus the close plotted against the closing mark minus the close; the points lie on the line of equality from minus 85 to plus 75. f: the size of 1,000-tick price moves relative to a walk with no memory, one dot per day; BROCCOLI is below 1 on every day of every kind, CARROT is spread around 1 on bot days and at 0.3 to 0.7 on player days.](live-day.png)

**Expected.** Written before the Day 37 files were read: the bot codes would appear on a live day, players would fill part of our quotes, and the entry would make about what the player-day replay showed (17 thousand, mostly in the basket). No expectation had been written for who the other side of the option quotes would be. The expectations for panels d to f are retrospective: they were formed after seeing Susie's fills.

**Observed · a departure.** The entry lost 11,232 while the six other entrants made 403 thousand between them, about 392 thousand of it from the bots. We traded 2–6% of the crop lots, 2–10% of the futures lots and 13–27% of the option lots. A third to a half of crop and option volume printed two or more ticks inside the bots' quotes, where our option quotes never sit; in futures 46–66% printed at the bots' own quotes, two to three times a bot day's whole futures volume in CARROT and BROCCOLI, so players were taking the bots' futures quotes in size. Susie's option trades with us came at turns: in BROCCOLI the price the options follow was 18 higher 500 ticks before her trade and 20–25 higher 500–600 ticks after (signed in her direction, 647 lots); in CARROT 11 higher 1,000 ticks before and 9–12 higher 500–800 after (908 lots). On bot days the far futures reopen each morning at the previous close's mark (correlation 0.998 over 42 crop-days, largest miss 5.8), so the market starts every day at fair value and is up to 85 away from it by the close.

**Possible explanations.** For d: she fades moves, and moves do partly reverse (panel f: BROCCOLI on every kind of day; CARROT on player days). Or she works orders both ways as a market maker and uses our quotes to shed what the bots gave her, which would also put her trades at turns. Or her own buying elsewhere moved the price after she traded with us; the public tape has no names, so this cannot be told apart. For b and c: the winners quote closer to the middle than we do and are served first, or they are faster at the same price; the tape cannot separate the two.

**Test.** A fade rule with settings from bot days, scored once on the player days ([section 9](../../hypotheses/mechanism-anomalies/README.md#9-what-the-winners-did-on-day-37)): as a taker paying the bots' spread it loses on every kind of day, so the reversal is real in BROCCOLI but too small to cross the bots' spread for. Next: use it to choose which side of the option quotes to show, and check quoting two ticks inside on the Day 37 files once they are in the container.

**Reproduce.** `python3 research/hypotheses/mechanism-anomalies/scripts/figures.py` draws it from [entrants](../../hypotheses/mechanism-anomalies/results/day37-entrants.csv) · [volume](../../hypotheses/mechanism-anomalies/results/day37-volume.csv) · [event study](../../hypotheses/mechanism-anomalies/results/day37-susie-event-study.csv) · [reopening](../../hypotheses/mechanism-anomalies/results/mark-reopen.csv) · [reversal by day](../../hypotheses/mechanism-anomalies/results/reversal-by-day.csv). The Day 37 tables were computed in the signed-in browser from the exchange's Day 37 files; the bot-day and earlier player-day tables come from the scripts in [`scripts/live/`](../../hypotheses/mechanism-anomalies/scripts/live).

## 6. Who earned on Day 37: takers or resting quotes?

![Three panels. a: average price from 1,000 ticks before to 1,000 ticks after an order that takes the bots' quote, relative to the price at the take and flipped for sells. On Day 37 every product group shows a sharp V with its point at the take: 4 to 6 higher on both sides in crops, futures and options, 9 to 20 in the basket. On bot days 34 to 36 the lines are flat near zero. b: the taker's result per lot after the spread at 1, 5, 20, 100 and 500 ticks and at the close. On Day 37 it starts at minus 2 to minus 5, crosses zero between 20 and 100 ticks and reaches plus 2.4 to plus 8.5 at 500 ticks; on bot days it stays at minus 2 to minus 5.5 throughout. c: the option leg per day when option quotes sit 1, 2 or 3 ticks inside the bots: 43, 32 and 24 thousand on bot days; on days 19 to 21 and on Day 37 it falls with each tick when ties are lost, and on Day 37 rises from minus 5.9 to plus 1.7 thousand at 2 ticks only if every tie is won.](takers.png)

**Expected.** Marco's reading, taken as the hypothesis: the winners reach the bots first with tighter resting quotes, so quoting closer to the middle should win more of the bots' trades and more money. The prediction written for the replay arms: more lots on player days, and whether that pays depends on who wins ties.

**Observed · a departure.** The tighter arms did fill more lots and earned less. The money on Day 37 was on the other side of the trade: orders that took the bots' quotes were ahead by 2.4 to 8.5 a lot after 500 ticks and by 355 thousand in total, where on bot days such orders lose the spread every time (199 thousand a day). The takes sit at the bottom of a V about 100 ticks wide, in whole crops at once.

**Possible explanations.** The takers forecast the recovery from something we have not found. Or the recovery is their own doing: the site says the bots react to who is trading, and if the bots' quotes follow the buying then buying a dip in size is what ends it. Or several entrants run the same dip rule and their combined buying does it. The first would pay a small follower; the second and third pay whoever is early and large.

**Test.** A dip rule with its threshold taken from bot days only, frozen, scored once on days 1–3, 19–21 and 37. If it earns on those days at small size, the dips recover without us; if it only breaks even, the recovery belongs to those who cause it.

**Reproduce.** `python3 research/hypotheses/mechanism-anomalies/scripts/figures.py` from [by level](../../hypotheses/mechanism-anomalies/results/takers-by-level.csv) · [path](../../hypotheses/mechanism-anomalies/results/taker-path.csv) · [tighter quotes](../../hypotheses/mechanism-anomalies/results/tighter-quotes-replays.csv) · [Day 37 replays](../../hypotheses/mechanism-anomalies/results/day37-replays.csv). The tables come from [`scripts/live/takers.py`](../../hypotheses/mechanism-anomalies/scripts/live/takers.py) and `day37_replay.py` with the Day 37 files, which are not in the repository.

## 7. Do the bots' prices follow the takers?

![Three panels. a: average futures price of a crop from 200 ticks before to 500 ticks after the first tick with 20 or more lots taken one way (and no other such tick that way in the 20 before) on Day 37, relative to the price at the burst and flipped for sells. All three crops show a V: 2.2 to 4.2 higher 100 ticks before, back up 3.1 to 3.9 after 100 ticks and 4.5 to 5.9 after 500. b: standardised coefficients in 20-tick windows, Day 37 as dots against the range of bot days 22 to 36 as grey bars. Next price change on past taking: plus 0.14 to plus 0.21 on Day 37, bot days within 0.11 of zero. Next price change on past price change: within 0.05 of zero on both. Next taking on past price change: minus 0.17 to minus 0.24 on Day 37, bot days between minus 0.10 and plus 0.06. c: the frozen follower's paper result on Day 37: basket plus 24 thousand on time and plus 20 three ticks late; CARROT futures plus 14 and plus 7; POTATO futures minus 7 and minus 10; BROCCOLI futures plus 1 and minus 4; the same rule on a bot day loses 9 to 14 thousand a crop.](flow-response.png)

**Expected.** Written before the runs for panel c ([section 14](../../hypotheses/mechanism-anomalies/README.md#14-does-following-the-takers-work-on-day-37-and-does-it-carry-to-futures)): the basket follower, frozen on days 1 to 3, earns on Day 37 as it did on days 19 to 21; the same rule on futures is worth building only if two of three crops are positive on time and three ticks late. Panels a and b are retrospective: the regressions were read as numbers before the figure was drawn, and the expectation going in was that a fall in price would by itself be followed by a rise on a live day.

**Observed · consistent for the basket, a departure for the rest.** The basket follower earned 23.7 thousand on paper (8.6 thousand when it loses every same-tick race on the published tape, about what the live trader's basket leg made). In futures one crop of three passed in each arm. And the fall is not what is followed by the rise: given the taking, the last 20 ticks' price change says nothing about the next 20 (within 0.05 of zero), while the taking does (+0.14 to +0.21), and the taking itself runs against the last move (−0.17 to −0.24). On bot days all three relations are zero.

**Possible explanations.** The takers know which dips are passing, from something not yet found, and their taking is the footprint. Or the bots re-centre their quotes when a player takes, whatever the size. A plain per-lot push by the takers' own size, the first reading of this figure, does not fit: a burst is about 30 lots net, worth under a point at the fitted rate, against a rise of 4.5 to 5.9, and the move after taking grows two- to threefold for ten times the lots (second-agent review).

**Test.** Written before Day 38's files exist: among takes that clear exactly the size the bots displayed, which the bots draw at random, regress the next 1 to 5 ticks' signed move on that size, pooling Days 37 and 38. A per-lot push predicts about +0.015 a lot, the other two readings zero. Alongside it, panel b's three coefficients on Day 38 with nothing refitted.

**Reproduce.** `python3 research/hypotheses/mechanism-anomalies/scripts/figures.py` from [follower](../../hypotheses/mechanism-anomalies/results/follow-futures.csv) · [regressions](../../hypotheses/mechanism-anomalies/results/flow-response.csv) · [bursts](../../hypotheses/mechanism-anomalies/results/burst-path.csv). The tables come from [`scripts/live/follow_futures.py`](../../hypotheses/mechanism-anomalies/scripts/live/follow_futures.py) and [`flow_response.py`](../../hypotheses/mechanism-anomalies/scripts/live/flow_response.py) with the Day 37 files, which are not in the repository.

## 8. Do the futures follow the weather, and does anyone trade on it?

![Three panels. Left: share of the futures price response arriving on each tick after a temperature reading, for the three crops: it builds evenly to a peak of 8% at tick 9 and fades by about 15% a tick. Middle: futures move per degree against the average temperature of the half-day, one dot per crop and half-day: about minus 6 at 10 degrees, zero near 16, plus 3 to 4 near 19 and plus 10 near 29. Right: share of lots taking a bot quote in the futures that were buys, by the temperature forecast for the next 10 ticks: flat at about 50% on bot days 30 to 36, rising from 3% to 92% on Day 37.](temperature-futures.png)

**Expected.** Retrospective for the left and middle panels: the lead came from the [section 15 screen](../../hypotheses/mechanism-anomalies/README.md#15-what-does-a-trader-see-at-the-tick-the-winners-take), where temperature was the one weather series that went with the direction of Day 37's taking, and the shape was found on days 22 to 29. Stated before days 30 to 36 and Day 37 were scored: the fitted response forecasts the next 5 ticks there as well. An earlier study had read temperature as moving the forward in the same window with no lead ([options figures, item 10](../options/README.md)).

**Observed · a departure from that earlier reading.** The forecast's correlation with the next 5 ticks is 0.29 to 0.31 on the fitted days, 0.18 to 0.24 on days 30 to 36 (all 21 crop-days positive) and 0.23 to 0.26 on Day 37; it is gone by 20 ticks. The temperature part accounts for 13 to 32% of 50-tick futures moves. The other five weather series explain nothing. On Day 37 the takers' direction and the forecast correlate at +0.56 to +0.60 by lots; one named player's fills on our quotes went with it on 98.5% of 330 lots. A taker acting on the forecast alone loses on paper at thresholds of 2 and 3 points on every block of days; at 4 and 5 it makes +4.0k and +4.6k a day on the fitted days, about nothing on days 30 to 36 and loses on Day 37: the forecast is about 1 point against 3 to cross. The curved form was adopted after a straight-line model failed on the cold check days, so Day 38 is the first clean test of the form, and of the claim that players trade on it. The Day 37 counts cover the 61% of far-futures lots that printed at or through the published best quote.

**Possible explanations.** The futures are priced off a smoothed temperature (a 10-reading average with a slow catch-up) through a curve that is lowest at a mild temperature. Or the bots that set futures quotes react to a hidden driver that the published reading follows. The two give the same forecast.

**Test.** On Day 38's files, with nothing refitted: the 5-tick correlation per crop (expected 0.18 to 0.26) and the buy share in the seven forecast groups. A probe backtest should confirm that the observations row a trader receives at tick t is the row the file shows for tick t.

**Reproduce.** `python3 research/hypotheses/mechanism-anomalies/scripts/figures.py` from [weights](../../hypotheses/mechanism-anomalies/results/temperature-lag-weights.csv) · [by day](../../hypotheses/mechanism-anomalies/results/temperature-by-day.csv) · [takes by forecast](../../hypotheses/mechanism-anomalies/results/temperature-takes-by-forecast.csv). The tables come from [`scripts/live/temperature_lag.py`](../../hypotheses/mechanism-anomalies/scripts/live/temperature_lag.py) with the Day 37 files, which are not in the repository.

## 9. Do spot crops and the basket drift with the temperature level?

![Three panels. Left: the basket's average change over the next 250 ticks by smoothed temperature band, a bowl on both the fitted days 22 to 29 and the check days 30 to 36: about plus 9 to plus 15 below 13 degrees, minus 6 to minus 13 between 13 and 22, and plus 9 (check) to plus 43 (fitted) above 25. Middle: the same for CARROT, POTATO and BROCCOLI on the check days. Right: paper result of the drift rule by day for days 22 to 37 with the flipped rule as a dash: positive on four of the seven check days and on Day 37, the flipped rule negative on every day.](temperature-drift.png)

**Expected.** Written before days 30 to 36 were read ([section 17](../../hypotheses/mechanism-anomalies/README.md#17-do-spot-crops-and-the-basket-drift-with-the-level-of-temperature), plan committed at 72f4904): the curve fitted on days 22 to 29 forecasts the 250-tick change on the check days in all four products; prices rise below 13 and above 25 degrees and fall between 16 and 22; a paper rule that holds the limit by the sign of the forecast is positive on at least five of seven days and its flipped version loses.

**Observed · consistent for CARROT and the basket, a miss for the paper rule.** Forecast correlation on the check days: CARROT 0.22, basket 0.19, POTATO 0.08, BROCCOLI 0.04, each positive on five or six of seven days; against other days' temperature paths only CARROT and the basket (two parts CARROT) stand clear. The hot side of the curve has too few check-day samples to count. Cold stretches, which the fitted days barely held, came out up for CARROT (+3.8 per 250 ticks), POTATO (+2.2) and the basket (+14.6). The paper rule made +11,934 a day but on four days of seven, one short of its rule; flipped it lost 35,404 a day on seven of seven. Day 37: +17,102, flipped −43,992.

**Possible explanations.** Bad weather raises crop prices slowly while it lasts and the futures take the expected rise at once, which fits section 8. Or the check days' trends happen to line up with temperature: two cold days carry most of the paper result, so the day count is the fair summary.

**Test.** Day 38's files with the frozen fit, tests 1 to 3. A lean on listen v1's spot and basket direction when no trusted bot is speaking would need its own rule written first.

**Reproduce.** `python3 research/hypotheses/mechanism-anomalies/scripts/figures.py` from [per day](../../hypotheses/mechanism-anomalies/results/temperature-drift.csv) · [by band](../../hypotheses/mechanism-anomalies/results/temperature-drift-bands.csv). The tables come from [`scripts/live/temperature_drift.py`](../../hypotheses/mechanism-anomalies/scripts/live/temperature_drift.py).
