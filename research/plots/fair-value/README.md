# Fair value and the look-ahead bots

Two figures from the December 7 ground-up study of what fair value is and who knows where it is going. Bot-only days 22–36 were used to look, with days 22–29 and 30–36 shown side by side; days with players were tests only. [Study, tables, proposed design and test rule](../../hypotheses/fair-value/README.md)

## 1. How far ahead do the informed bots see?

![After-trade price paths of five bots on days 22-29 and 30-36. Each rises steadily and then goes flat: B29 at 20 ticks, B04 at 50, B16 at 100, B45 at 200; B47 in futures keeps rising past 1,000. A big taker, B07, stays at zero.](look-ahead.png)

**Expected.** Written before the tick-by-tick scan, from the [earlier result](../mechanism-anomalies/README.md) that B45, B29 and B47 trade ahead of moves: a path that rises quickly and then fades or keeps drifting, as it would for a trader reacting to something public. The same shape was expected for every informed bot, with different sizes.

**Observed · a departure.** Each path is a straight rise that stops at its own fixed tick: B29 at 20 ticks (+1.9 on days 22–29, +1.7 on days 30–36), B04 at 50 (+2.3, +2.2), B16 at 100 (+3.3, +3.8), B45 at 200 (+6.1, +6.2 in crops; +33.0, +27.5 in the basket). B47 in futures has no corner: it is still rising at 1,000 ticks (+12.5, +10.6) and reaches +18.9 and +11.8 at 3,000. Every one is positive on 15 of 15 days at its stopping tick (B47 at 1,000; 14 of 15 at 2,000). The big takers stay within 0.2 of zero. Fills a quoting trader received in saved official backtests, about 134 to 173 a day for each of the four spot bots and 79 a day for B47, pooled over the saved runs; midpoint at the fill tick is the starting point, so no spread is included.

**Possible explanations.** Each bot is shown the price a fixed number of ticks ahead and trades towards it, which gives a rise that ends exactly at that tick. An alternative, that the bots react to a public signal we have not found, would give a path that keeps curving and would differ between the two halves. A third, that our own quotes select the fills (we are hit when we are stale), would show for the big takers too, and it does not.

**Test.** If the look-ahead is real, following the two longest-sighted bots across their crop after the spread should pay on every block and lose when flipped: figure 2. On a live day the same paths should appear for the same names: on Day 37, B45's 27 fills moved +18.1 after 200 ticks and B16, B04 and B29 together +11.3 after 100 (54 fills); B47's 14 fills show nothing before 2,000 ticks.

**Reproduce.** `python3 research/hypotheses/fair-value/scripts/oracles.py`, then `figures.py` in the same folder; [paths](../../hypotheses/fair-value/results/horizons.csv), [roster](../../hypotheses/fair-value/results/roster.csv).

## 2. Does following them pay after the spread, and what does it depend on?

![Left: paper profit per bot-only day by leg, positive on all 15 days, from 9 to 239 thousand. Right: mean profit falls from 82 and 61 thousand a day when every fill is heard to 35 and 18 thousand when one in five is heard.](follow.png)

**Expected.** Written in the rule's text before its first run (`scripts/follow.py`): if B45 and B47 know the price 200 and 1,000 ticks ahead, holding the limit across the crop in their last direction should earn more than the spread it pays on both blocks, and the flipped rule should lose about as much plus the spread. No size was predicted.

**Observed · consistent, larger than expected.** +81,843 a day on days 22–29 and +61,231 on days 30–36, positive on 15 of 15 days (median day +65 thousand, range +9 to +239 thousand), of which futures 47 and 36 thousand, the basket 20 and 13, the crops 15 and 12. Flipped: −133,815 and −117,312, negative on every day. Placebo names: −119,480 and −91,141. Acting 10 ticks late costs 3%. Hearing a random half, quarter, fifth or tenth of the fills leaves 58/37, 39/22, 35/18 and 25/12 thousand a day. Offline estimate on recorded prices; fills at the bots' displayed size; futures valued at the exchange's close marks.

**Possible explanations.** The rule turns the look-ahead of figure 1 into positions of 40–100 lots of spot and 75–200 lots of futures a crop. The alternative, that it is a trend rule that happened to fit these days, is what the flipped and placebo arms test: a placebo with ordinary takers' names trades the same way mechanically and loses. Day 23 alone is 239 thousand, so the mean leans on trending days; the median is the safer summary, and without each block's best day the rule makes 59 and 42 thousand. A second agent's independent implementation matched every day, and its controls (other days' ears, shifted times, shuffled sides, count-matched placebo) lose 20–33 thousand a day ([table](../../hypotheses/fair-value/results/review.csv)).

**Test.** An official backtest of a trader that listens with one-lot quotes, under the rule written in [section 9 of the note](../../hypotheses/fair-value/README.md#9-test-rule-for-the-build-written-before-any-trader-exists). On Day 37 the rule unchanged, with the 41 fills we really heard, made +12,252 on paper and −28,813 flipped; Day 38's fills are the registered forward check.

**Reproduce.** `python3 research/hypotheses/fair-value/scripts/follow.py`, then `figures.py`; [per day](../../hypotheses/fair-value/results/follow-per-day.csv), [variants](../../hypotheses/fair-value/results/follow-controls.csv).
