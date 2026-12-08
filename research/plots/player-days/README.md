# Player-day stress test

One figure from the December 6 replay of hybrid v2 and options v1 on the six earlier-round days on which real players traded (Round 1 days 1–3, Round 2 days 19–21), next to the same replay on Round 3's bot-only days 22–36. [Study, replay limits and tables](../../execution/player-days/README.md)

## Do the traders still earn when other players are trading?

![Left: daily replay P&L of hybrid v2 and options v1, positive on all 15 bot-only days and mostly negative on the six player days, where a vertical line spans four fill assumptions. Right: share of spot and basket volume printed at the bots' best price, one tick inside, two or more ticks inside, or past it; 92% at the bots' price on bot-only days, 43–89% inside on player days.](stress-test.png)

This figure stays as the record of the two-trader stress test. The same replay of all nine traders built since, with Day 37 added, is in the [nine-trader figures](../order-flow/README.md#4-what-does-each-trader-make-a-day-on-each-kind-of-day).

**Expected · retrospective.** No expectation was written before the replay ran. The working assumption in the strategy notes was that counted days make the bot-only gains an upper bound, with fewer fills because players compete for them.

**Observed · a departure.** Both traders lost on the player days under all four fill assumptions: hybrid v2 −64,902 to −126,795 and options v1 −113,802 to −216,708 over six days, against +58,491 and +121,675 a day on bot-only days in the same replay. Fill volume did not collapse. Fill quality did: 50-tick markouts per unit fell from +1.0 to +1.5 (crops) and +3.2 (basket) on bot-only days to about 0 and −2.7 to −4.0 on player days. On player days 43–89% of spot and basket volume printed inside the bots' spread and 24–51% two or more ticks inside, ahead of our one-tick-inside quotes; on bot-only days none did.

**Possible explanations.** Faster or tighter players take the uninformed bot flow before it reaches our price, and the orders left over are informed or move the bots' prices. Alternatively, the replay overstates toxic fills, because the exchange matches players' orders against the bots' quotes before ours. The "inside only" assumption removes those prints and still loses 64,902 and 113,802. The Round 1 and Round 2 bots may also differ from Round 3's.

**Test.** On live Day 37, split the submitted trader's fills by counterparty (player names against bot ids) and compare each group's 50-tick markout and daily volume with this replay's range.

**Reproduce.** `python3 research/plots/player-days/plot_stress.py research/execution/player-days/results research/plots/player-days/stress-test.png`, after the replay commands in the [study](../../execution/player-days/README.md#reproduce).
