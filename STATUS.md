# Day 37 research handoff

**Day 37 entry accepted.** Marco's submitted trader is optimized faster-center. The exchange showed **Submitted Dec 6, 12:46 AM ✓** for the Monday, December 7 noon Eastern run. The editor export matched the tested Python source byte-for-byte, SHA-256 `24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d`. Day 37 results are pending. [Exact submitted trader](research/issue-6/speed.py) · [Submission record](submissions/README.md) · [Strategy and tests](research/issue-6/README.md)

## Evidence so far

| Work | Outcome | Evidence |
|---|---|---|
| Equivalent speedup and full-midpoint challenger | Local median CPU 65.54 → 39.46 µs with lower p99. Full midpoint gained 26,393.79 versus faster-center on seven of eight reused days. Keep that challenger for the forward comparison on days 37–39. | [Issue 6 results](research/issue-6/README.md) · [Official runs](research/issue-6/replays.csv) |
| Basket-flow quote changes | Three mechanisms earned +6,508.16, +5,410.48 and +412.59 more basket P&L across seven historical days. All failed the frozen consistency rule. Gains came from inventory held through price moves. | [Study, fills and Claude review](research/basket-flow/README.md) · [Issue 5](https://github.com/Mianmalol/ascend-harvest/issues/5) |
| Basket flow predicting the crops | All six five-tick comparisons missed the 2% forecast improvement gate. BROCCOLI was strongest at 0.149% then 0.251%. All spread-crossing proxies lost. | [Crop results and reproducible models](research/basket-flow/component.md) |
| Faster center / wider quotes | Faster center +24,397.37 versus starter; wider after movement −44,716.89. Higher crop volume and lower effective quote width help explain the center result. | [Matched replays](research/edge-study/replays.csv) · [Issue 4](https://github.com/Mianmalol/ascend-harvest/issues/4) |
| Official starter | Tested on 10 days, including three final days with **+193,523.92** summed standalone P&L. Official replays include bots and exclude other players. | [Benchmark and source](research/baselines/day-29.md) |
| CARROT book imbalance | Retire the five-tick crossing rule. It anticipated the direction but lost 5.32 per buy and 5.38 per sell on average before carry. Removing overlaps within each side preserved the loss. | [Results and command](research/carrot-imbalance.md) · [Issue 1](https://github.com/Mianmalol/ascend-harvest/issues/1) |
| Basket/component gap | Retire the specified ten-tick crossing rule. It fired three times and lost on all three. This small sample cannot settle other basket hypotheses. | [Results and command](research/basket.md) · [Issue 2](https://github.com/Mianmalol/ascend-harvest/issues/2) |

## Handoff

Issue 3 favored the original starter over a one-sided CARROT change. Issue 4 supersedes that choice for the bot-only objective. The faster-center code was frozen at revision `8ad12ce`, SHA-256 `6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25`. After the first 21 replays, a four-run diagnostic shifted the center while preserving starter width. It retained 18.8% of the full gain and won only one of four days. Issue 5 then tested three basket quote variants and six crop forecasts. None qualified. The next decision-quality evidence is the frozen center trader versus the original starter on newly released days. [Market-making study](research/edge-study/README.md) · [Basket-flow decision and review](research/basket-flow/README.md)

Days 22–36 have been used for research. Beyond following the starter as a benchmark, the next prospective decision is the full-midpoint challenger versus the incumbent's 50/50 blend after days 37–39 are available. The [onboarding brief and data download](README.md) provide the competition rules, account name and frozen inputs.

**Earlier Claude review of issue 3, December 5.** After reconnecting, Claude Code read the notes and checked the saved CSVs. It independently reproduced the validation shortfall of 523.38, the 2/4 win count and the three-day starter sum of 193,523.92. It supports the starter for Monday. The small gap over four days leaves uncertainty about future performance. Codex performed the official replays and the separate code review. [Review scope and suggested next test](research/issue-3/review.md#claude-review-after-sign-in)
