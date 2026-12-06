# Day 37 research handoff

**Day 37 entry accepted.** Marco's submitted trader is optimized faster-center. The exchange showed **Submitted Dec 6, 12:46 AM ✓** for the Monday, December 7 noon Eastern run. The editor export matched the tested Python source byte-for-byte, SHA-256 `24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d`. Day 37 results are pending. [Exact submitted trader](strategies/validated/speed.py) · [Submission record](submissions/README.md) · [Strategy and tests](research/execution/runtime/README.md)

## Evidence so far

| Work | Outcome | Evidence |
|---|---|---|
| Equivalent speedup and full-midpoint challenger | Local median CPU fell from 65.54 to 39.46 µs, and p99 also fell. Full midpoint gained 26,393.79 summed over eight reused days, winning seven. It is the challenger for days 37–39. | [Issue 6 results](research/execution/runtime/README.md) · [Official runs](research/execution/runtime/results/replays.csv) |
| Basket-flow quote changes | Three mechanisms earned +6,508.16, +5,410.48 and +412.59 more basket P&L across seven historical days. All failed the frozen consistency rule. Gains came from inventory held through price moves. | [Study, fills and Claude review](research/hypotheses/basket-flow/README.md) · [Issue 5](https://github.com/Mianmalol/ascend-harvest/issues/5) |
| Basket flow predicting the crops | All six five-tick comparisons missed the 2% forecast improvement gate. BROCCOLI was strongest at 0.149% then 0.251%. All spread-crossing proxies lost. | [Crop results and reproducible models](research/hypotheses/crop-forecasts/basket-flow/README.md) |
| Faster center / wider quotes | Faster center +24,397.37 versus starter; wider after movement −44,716.89. Higher crop volume and lower effective quote width help explain the center result. | [Matched replays](research/hypotheses/crop-pricing/results/replays.csv) · [Issue 4](https://github.com/Mianmalol/ascend-harvest/issues/4) |
| Official starter | Tested on 10 days, including three final days with **+193,523.92** summed standalone P&L. Official replays include bots and exclude other players. | [Benchmark and source](strategies/baseline/day-29.md) |
| CARROT book imbalance | Retire the five-tick crossing rule. It anticipated the direction but lost 5.32 per buy and 5.38 per sell on average before carry. Removing overlaps within each side preserved the loss. | [Results and command](research/hypotheses/carrot-imbalance/README.md) · [Issue 1](https://github.com/Mianmalol/ascend-harvest/issues/1) |
| Basket/component gap | Retire the specified ten-tick crossing rule. It fired three times and lost on all three. This small sample cannot settle other basket hypotheses. | [Results and command](research/hypotheses/basket-relative-value/README.md) · [Issue 2](https://github.com/Mianmalol/ascend-harvest/issues/2) |

## Handoff

Visual research now has a [plot gallery](research/plots/README.md) with exploratory views of spot returns, futures, options and weather on previously used days. Each topic records its own assumptions and next check.

Issue 3 favored the original starter over a one-sided CARROT change. Issue 4 found that faster-center beat the starter on all seven matched bot-only days. Its code was frozen at revision `8ad12ce`, SHA-256 `6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25`. A four-run diagnostic moved the center while preserving starter width. It retained 18.8% of the full gain and won one of four days. Issue 5 then tested three basket quote variants and six crop forecasts. None qualified. Issue 6 verified the faster implementation of the same orders and fills. That implementation is the accepted Day 37 entry. [Market-making study](research/hypotheses/crop-pricing/README.md) · [Basket-flow decision](research/hypotheses/basket-flow/README.md) · [Runtime and parity](research/execution/runtime/README.md)

Days 22–36 have been used for research. On days 37–39, pair the frozen full-midpoint challenger with the original faster-center reference, `center.py`, in official bot-only replays. Track the starter as a secondary benchmark. Marco’s order-equivalent `speed.py` is the accepted live entry and carries forward until replaced. Record its live P&L separately. [Frozen forward rule](research/hypotheses/crop-pricing/full-midpoint/README.md) · [Strategy index](strategies/README.md) · [Research index](research/README.md) · [Competition rules and data](README.md)

**Earlier Claude review of issue 3, December 5.** Claude Code checked the saved CSVs and independently reproduced the validation shortfall of 523.38, the 2/4 win count and the three-day starter sum of 193,523.92. It favored the starter in that two-trader comparison. Codex performed the official replays and the separate code review. [Review scope and suggested next test](research/hypotheses/carrot-imbalance/passive-quotes/review.md#claude-review-after-sign-in)
