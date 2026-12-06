# Day 37 research handoff

**Updated December 5, 2026.** Marco wants the strongest reproducible candidate we can prepare by **Monday, December 7 at noon Eastern**, with few interruptions while he studies. The exchange showed submissions open and no Marco submission. The current deliverable is a short decision brief and the exact candidate code. Marco owns the decision to submit.

## Evidence so far

| Work | Outcome | Evidence |
|---|---|---|
| Official starter | Day 29 replay earned **+66,957.94** across 9,204 fills. One exploration day establishes a benchmark. The official replay includes bots and excludes other player strategies. | [Benchmark and source](research/baselines/day-29.md) |
| CARROT book imbalance | Retire the five-tick crossing rule. It anticipated the direction but lost 5.32 per buy and 5.38 per sell on average before carry. Removing overlaps within each side preserved the loss. | [Results and command](research/carrot-imbalance.md) · [Issue 1](https://github.com/Mianmalol/ascend-harvest/issues/1) |
| Basket/component gap | Retire the specified ten-tick crossing rule. It fired three times and lost on all three. This small sample cannot settle other basket hypotheses. | [Results and command](research/basket.md) · [Issue 2](https://github.com/Mianmalol/ascend-harvest/issues/2) |

## Next decision

**Lead agent, with one researcher and one reviewer.** Establish how the unmodified starter performs across more exploration days. As a single variant, test moving only the CARROT spot quote on the exposed side one price unit away when book sizes reach the existing 3:1 threshold: raise the ask on a strong bid, lower the bid on a strong ask. This asks whether the small directional signal can improve a resting quote. Keep quantity, inventory logic, other products and trading days identical. Record fills lost as well as price improvement. This variant is proposed and untested. [Decision issue](https://github.com/Mianmalol/ascend-harvest/issues/3)

Use days 22–29 for exploration. Freeze a promising variant before comparing it with the starter on days 30–33. Reserve 34–36 for one final evaluation. If the variant fails to improve on the starter across validation days, evaluate the starter as the fallback. Report paired daily P&L, worst day, fills, CPU time and any inventory-limit issues before recommending either one.

**Claude handoff.** Claude Code's saved session expired during the review request. After signing in, ask Claude to read this page and issue 3, examine the proposed quote change, and identify one reason it could worsen fills. Claude has not reviewed the results yet.
