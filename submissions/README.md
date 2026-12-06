# Exchange submissions

| Day | Entry | Accepted on the exchange | Scheduled run | Verification |
|---|---|---|---|---|
| 37 | Marco · options v1 (live) | December 6, 2026, 4:26 PM Eastern | Monday, December 7, 2026, noon Eastern | Dashboard showed **Submitted Dec 6, 4:26 PM ✓** · [Immutable submitted source](https://github.com/Mianmalol/ascend-harvest/blob/6e9fe8ec07a43e246abbf45e7c6f5450244fedc1/strategies/forward-test/harvest_options_v1.py) |
| 37 (superseded) | Marco · hybrid v2 | December 6, 2026, 2:42 PM Eastern | Monday, December 7, 2026, noon Eastern | Dashboard showed **Submitted Dec 6, 2:42 PM ✓** · [Immutable submitted source](https://github.com/Mianmalol/ascend-harvest/blob/ff3ee0a6ba967c5d61699d2e191bc35ce6efc40d/strategies/forward-test/harvest_hybrid_v2.py) |
| 37 (superseded) | Marco · optimized faster-center | December 6, 2026, 12:46 AM Eastern | Monday, December 7, 2026, noon Eastern | [Exchange receipt](day-37.jpg) · [Immutable submitted source](https://github.com/Mianmalol/ascend-harvest/blob/6d464d59932b1c410e1f8abb6404915c094c7160/research/issue-6/speed.py) |

**Options v1 replaced hybrid v2** at Marco's request. Claude sent the source from branch revision `6e9fe8e` ([PR 12](https://github.com/Mianmalol/ascend-harvest/pull/12)) through the editor's draft and submit calls; the saved draft and the sent file both have SHA-256 `faf9118904bae6e5c939c728b166d86433c5cee432527fc8bc342417b69aad36`, and a backtest of that exact text on day 36 just before submitting returned 128,643, matching the published replay. Options v1 carries forward until replaced. [Study](../research/hypotheses/derivatives/options-mm/README.md)

**Hybrid v2 replaced speed.py** earlier the same day, at Marco's request. Claude sent the source from main revision `ff3ee0a` through the editor's draft and submit calls; the saved draft and the sent file both have SHA-256 `87d1671c87f27bb0ac6fa221406730786065b9c61bf84b803fbb48db7bce1d82`, and a backtest of that exact text on day 36 returned 75,707.68, matching the published replay. It was live from 2:42 PM until 4:26 PM.

For the superseded speed.py entry, the exchange editor download immediately before submission matched the tested source byte-for-byte. Both have SHA-256 `24b1ea6eefbb3cf6027a8c2c6484df825fd2079ffc3d615dff0758df43dcde1d`. After submission the Day 37 dashboard showed **Submitted Dec 6, 12:46 AM ✓**. The runnable copy lives in the validated strategy folder. The handoff tracks results when available. [Current source](../strategies/validated/speed.py) · [Current handoff](../STATUS.md)
