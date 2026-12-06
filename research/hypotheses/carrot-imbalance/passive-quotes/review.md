# Implementation review

The implementation agent copied the official starter and changed five lines. When the spread exceeds two units, CARROT spot's positive best bid and ask sizes determine whether to move one quote outward. At bid size ≥ 3 × ask size the ask increases by one. At ask size ≥ 3 × bid size the bid decreases by one. The exact CARROT symbol check excludes futures.

A separate Codex reviewer compared the variant against the starter and a separately written oracle on 1,350 synthetic TradingStates, using the datamodel from the official ZIP. Cases included volume ratios on both sides of the threshold, missing sides, spreads of 1/2/3/6/9, inventory near and at ±80, stale fair values, crop futures, options and POTATO. Of the CARROT orders checked, 144 asks moved up one price unit, 144 bids moved down one, and 720 orders had identical prices. Order quantities, other products, position bounds, conversions and trader memory matched. The reviewer used no historical days. The editor download used for the variant replays matched the reviewed source byte for byte.

The reviewer's principal objection was execution priority. With a bid of 100 and ask of 106, the starter might offer at 105. Raising that offer to 106 puts the player behind the bot already offering there. A fill can disappear entirely. Fills that still execute can also be a different mix of trades. Test the trade-off with official matched-day P&L and fill data.

Reviewed variant SHA-256: 9d251e0f20902dceff1543494a912e864e687d12df6a540835c5f6a391bc41e0. Baseline SHA-256: ba627d1c06c1173d5b48157770b4ffe7b9ed68143daddef06c7f8beeb809824c.

Claude Code returned an expired OAuth session when asked to critique the mechanism, identify a falsifying metric and suggest one future change. The independent review above came from Codex.

## Claude review after sign-in

On December 5, Marco reconnected his Claude Code subscription. Claude read the decision and results from revision `910b352` and recalculated the four validation differences from the saved CSVs. It confirmed −424.22, −348.65, +210.66 and +38.83 for the variant relative to the starter, as well as the starter's 193,523.92 final-day sum. Claude also reconciled the CARROT fill counts, matched quantity and net volume difference. Its work was a review of the saved results; Codex ran the exchange backtests.

Claude supported choosing the starter over the CARROT variant because the variant missed both criteria recorded before validation. It pointed out that the difference was about 0.26% of the starter's P&L over four days, that only the starter traded on the three final days, and that live players can change queue priority. These results justify the selection while leaving uncertainty about which version would win on another day.

For the inventory-dependent quote idea, Claude suggested a new four-day paired comparison on newly released data. Freeze the rule first, count fills on orders that would reduce an existing position, and compare each variant with the starter on identical days. A proposed success criterion is positive aggregate incremental CARROT P&L, wins on at least three days and recovery of inventory-reducing fills lost by the unconditional widening rule.
