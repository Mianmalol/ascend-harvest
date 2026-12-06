# Where did the market-making edge come from?

**Decision.** For the Harvest III bot market, our first choice among the tested traders is the frozen [faster-center trader](center.py). It beat the unchanged starter on seven of seven matched days, earning **24,397.37 more (+6.19%)** across the standalone daily replays. The advantage shrank from 8.87% on the screen to 3.43% on the later block. The days had already appeared in prior research. Treat this as a shortlist for Day 37, with confirmation still due on new data. The editor was restored to the starter and showed **Not submitted yet** when testing ended.

## What happens if we react faster, or quote wider?

The center arm uses the average of today's tick midpoint and the starter's 20-tick exponentially smoothed midpoint for CARROT, POTATO and BROCCOLI spot. Inventory adjustment and position limits still apply. The width arm uses the starter center and moves each quote outward by one price unit after five prior ticks of movement exceed half the current spread. Both variants preserve the starter for other products. Claude reviewed the plan and both files were frozen before measurements. [Protocol](protocol.md) · [Issue 4](https://github.com/Mianmalol/ascend-harvest/issues/4)

| Official portfolio P&L | Starter | Faster center | Wider after movement |
|---|---:|---:|---:|
| Four-day screen, 30–33 | 200,370.85 | **218,134.02** | 178,492.27 |
| Three-day consistency check, 34–36 | 193,523.92 | **200,158.12** | 170,685.61 |
| Combined difference from starter | — | **+24,397.37** | **−44,716.89** |
| Days ahead of starter | — | 7/7 | 0/7 |

Claude independently checked the replay CSV and agreed A passed both gates. Its post-study review recommended a control to distinguish better centering from narrower effective quotes. The starter reproduced the prior official P&L and fill count on every day. The variants were evaluated separately against it. Only the faster center cleared the initial gate and subsequent consistency criterion. Its smallest daily gain was 681.84 on day 34; its largest was 5,948.12 on day 32. The seven-day incremental P&L by spot crop was +11,642.15 CARROT, +7,834.30 POTATO and +4,909.51 BROCCOLI. A small residual reflects other portfolio components including cash interest. No simulator version or random seed was exposed. [Day-by-day results, CPU, positions and volume](replays.csv)

**Why the center change worked in these replays.** The template caps each bid and ask separately using its estimate of fair value. A lagging estimate can leave one side too far from the book to trade. Holding starter inventory fixed and reconstructing both sets of orders on days 30–33, the faster center narrowed the displayed pair on 44.10% of two-sided crop quotes and widened it on 1.84%. Average displayed width fell from 4.605 to 3.995, and the quoted center was 0.305 units closer to the public midpoint on average. This shows that the rule changes both location and effective width. The separate fixed-width experiment below tests how much of the gain survives when width is held constant. [Matched quote geometry](quote-geometry.csv)

**Why fill counts matter.** In seven days, the faster center traded 127,574 spot crop units, the starter 111,547 and the width arm 59,228. Measured five ticks after an actual fill, the width arm earned more per filled unit than the starter on all three crops; the faster center earned slightly less per unit on all three. The width arm gave up enough trading opportunities to finish last. The faster center also spent fewer crop-ticks at the inventory limit (2,089 vs 3,846 for the starter, summed over three crops), although average absolute BROCCOLI inventory rose slightly. These are observed paths and selected fills; a five-tick markout does not account for end-of-day marking, interest or storage. POTATO's width trigger fired on 72.49% of eligible training quotes, so for POTATO this was effectively a frequently wider market. [Fill and inventory diagnostics](replay-fill-diagnostics.csv) · [Trigger coverage](width-coverage.csv)

## Which information helps estimate fair value?

| Research question | Evidence | Implication |
|---|---|---|
| Does current crop price contain information the starter forgets? | For 20-tick future price, simply using the present midpoint reduced mean squared error versus the starter EMA on all three crops. CARROT error fell from 15.01 to 10.55. Extra own-history features improved less than 0.36% over the midpoint on days 30–33. | Faster updating has an empirical basis. The quote replay measures its economic effect. [Spot results](spot.md) |
| Can we forecast direction with weather or other crops? | No crop/model pair cleared the preset 2% improvement gate. POTATO peer returns did improve forecast error all seven days: 0.85% on 30–33 and 0.81% on 34–36 versus own history. Its signed 20-tick move averaged +0.258 against 4.532 in round-trip spread cost. CARROT's weak weather improvement reversed in the later block. | Keep peer returns as a small candidate input to passive pricing. Crossing the displayed spread lost money on this test. The weather test covered specified features and horizon. [Daily scores](spot-daily.csv) |
| Do related futures, options or maker inventory lead a futures price? | The lagged spot/sibling curve won 1/4 screen days for each crop. Published open interest gave effectively zero incremental error reduction. The initial option test had no same-expiry future during training. A separately frozen later CARROT F45 test improved squared error by 0.0295% on 5,110 scoring anchors; its descriptive uncertainty interval included zero. | No futures quote change on this evidence. POTATO and BROCCOLI lacked enough exact-expiry history for the supplemental options test. [Futures results](curve.md) · [Option results](option-followup-results.md) |
| Which fills are expensive after we trade? | Across 19,143 reconstructed official starter spot fills on days 30–33, the strongest separation was in VEGGIE_BASKET. The maker's five-tick signed price move was 1.69 units better per unit filled when earlier public flow aligned with its side. The contrast across matching posted opportunities was 0.93. Even flow-opposed fills earned 3.44 units on average after spread capture. | Basket flow warrants a prospective quote-center experiment. Automatically removing the opposed side could sacrifice profitable trades. [Execution study](execution.md) |
| Does rapid price movement justify widening both sides? | The high-travel group retained positive net markouts for every product, side and day tested (32/32 combinations). The isolated widening rule then underperformed on all seven official replay days. | A high-movement trigger needs evidence that adverse selection exceeds the spread the maker collects. This specific trigger failed. [Daily matched opportunities](execution-daily.csv) |

## Does centering alone retain the gain?

After inspecting the main study, Claude proposed moving the center while holding the starter's width fixed. We froze a separate [control and interpretation rule](fixed-width-protocol.md) and ran four more official replays on the same screen days. At identical starter inventories the control preserved width on every one of 117,343 two-sided crop quotes. It matched A's displayed center exactly on 65.36%; the rest differed by half a price unit. Its average signed center error was +0.00064, and the passivity clamp never activated. [Quote checks](fixed-width-geometry.csv)

| Day | Full faster-center A minus starter | Center shift at fixed width minus starter |
|---|---:|---:|
| 30 | +1,759.57 | −1,352.72 |
| 31 | +4,576.47 | −923.83 |
| 32 | +5,948.12 | −226.55 |
| 33 | +5,479.01 | +5,848.76 |
| **Sum** | **+17,763.17** | **+3,345.66** |

The control retained **18.8%** of A's aggregate gain and beat the starter on **one of four** days. It missed the prespecified diagnostic threshold of more than half the gain and at least three wins. The full rule appears valuable partly because it permits the previously distant quote to become competitive. The fraction retained depends on tick rounding and the inventory and fills produced by each policy. It does not identify the percentage of profit caused by width. This is a post-study attribution check on reused days. [Four official replays](fixed-width-replays.csv) · [Fill and inventory diagnostics](fixed-width-fill-diagnostics.csv)

## What to test next

Freeze A before a new market day arrives and compare it with the unchanged starter on that day's official replay. Track spot volume, five-tick markout per unit, time at each position limit and scored P&L. A consistent reversal of the volume or P&L advantage on new days would weaken the recommendation. For a separate research question, test whether using prior basket trade flow to shift both quotes improves basket P&L without discarding profitable fills against the flow. Treat it as a new experiment with a new control.

## Reproduction

- The [initial freeze](https://github.com/Mianmalol/ascend-harvest/commit/8ad12ce) includes parameters, horizons, reused data splits, gates, and both variants. The exact center file SHA-256 is `6cb2d2b727b4158234cbdd78cef5d38938b5c7d69226bb923f96bcb98ddbcf25`. The original option feasibility problem and [supplemental freeze](https://github.com/Mianmalol/ascend-harvest/commit/bcc049b) are recorded separately.
- The [private data release](https://github.com/Mianmalol/ascend-harvest/releases/tag/harvest-iii-day37-inputs) holds the market history, prior validation fills and `ascend-edge-study-fills.zip` with the 21 primary replays, plus `ascend-fixed-width-fills.zip` with the four subsequent attribution runs. Reproduce forecast and execution analyses with the commands in each linked research note. Run `python3 research/edge-study/replay_diagnostics.py MARKET.zip ascend-edge-study-fills.zip research/edge-study/replays.csv /tmp/fill-diagnostics.csv` from the project root. The script reconciles volume and ending position for all 63 crop/run combinations against the exchange cards and checks the reconstructed end-of-tick inventory limits.
- A separate agent checked the two quote variants on synthetic tick paths, inventory boundaries and a day reset, and reproduced the training width-trigger counts for all 24 crop-days. An independent calculation reproduced the POTATO peer comparison and CARROT derivative scores from the raw archive. All 19,143 observed validation spot fills matched their reconstructed limit price; no new player behaviour was assumed. Many related questions were asked on a small number of reused days. Counts of ticks and fills should not be interpreted as counts of independent market regimes.
