# Day 37 research handoff

**Updated December 5, 2026. Recommend the unchanged official starter for Day 37, Monday, December 7 at noon Eastern.** The starter earned 523.38 more than the CARROT variant across four validation days and was profitable on all three final days. Research for issue 3 is complete. The exchange showed **Not submitted yet** at the end of testing. Marco owns the live decision. [Decision and daily results](research/issue-3/decision.md) · [Exact recommended file](research/baselines/round3_starter.py)

## Evidence so far

| Work | Outcome | Evidence |
|---|---|---|
| Official starter | Tested on 10 days, including three final days with **+193,523.92** summed standalone P&L. Official replays include bots and exclude other players. | [Benchmark and source](research/baselines/day-29.md) |
| CARROT book imbalance | Retire the five-tick crossing rule. It anticipated the direction but lost 5.32 per buy and 5.38 per sell on average before carry. Removing overlaps within each side preserved the loss. | [Results and command](research/carrot-imbalance.md) · [Issue 1](https://github.com/Mianmalol/ascend-harvest/issues/1) |
| Basket/component gap | Retire the specified ten-tick crossing rule. It fired three times and lost on all three. This small sample cannot settle other basket hypotheses. | [Results and command](research/basket.md) · [Issue 2](https://github.com/Mianmalol/ascend-harvest/issues/2) |

## Handoff

The research lead completed [issue 3](https://github.com/Mianmalol/ascend-harvest/issues/3). The recommended file is `research/baselines/round3_starter.py`, SHA-256 `ba627d1c06c1173d5b48157770b4ffe7b9ed68143daddef06c7f8beeb809824c`. The next decision is Marco's authorization to enter a version. The unchanged starter was restored to the editor for its final replays.

Days 30–33 have been used for validation and 34–36 for the starter's final evaluation. Future research should label reuse of these days and reserve new days for fresh evaluation. The [onboarding brief and data download](README.md) provide the competition rules, account name and frozen inputs.

**Claude review, December 5.** After reconnecting, Claude Code read the notes and checked the saved CSVs. It independently reproduced the validation shortfall of 523.38, the 2/4 win count and the three-day starter sum of 193,523.92. It supports the starter for Monday. The small gap over four days leaves uncertainty about future performance. Codex performed the official replays and the separate code review. [Review scope and suggested next test](research/issue-3/review.md#claude-review-after-sign-in)
