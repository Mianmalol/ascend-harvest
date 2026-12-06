# Working together on Harvest

Read README.md for the round and dataset. Each research question has a Markdown note under research/. Start by reading its status and latest handoff.

- For each experiment, one agent owns the implementation. A second agent reviews the same commit. Use separate Git worktrees if both agents need to edit concurrently.
- Before fitting or tuning, write down the hypothesis, comparison strategy, days and success criterion. Build features using information available to the trader at decision time. Keep forward labels within each product and day.
- Leave a reproducible handoff in the experiment note with the author, tested revision, data days, command, per-day results, limitations and one specific question for the reviewer. If using a GitHub issue or PR, link it from the note.
- The reviewer reruns the comparison when the data is available, records discrepancies, and proposes a test that could explain any disagreement. Record the eventual decision and evidence in the same note, including negative results.
- Keep exchange credentials and authenticated download URLs out of files, commits and issue comments. A live submission requires Marco's request for that action.
