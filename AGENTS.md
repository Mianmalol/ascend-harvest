# Working together on Harvest

Start with STATUS.md, then read README.md and the note for the issue you are taking. Check the latest main revision and open issues before starting a new investigation.

## Coordinating work before Monday

Marco has limited time before the Day 37 cutoff. The lead agent coordinates research and communicates a recommendation that Marco can evaluate in a few minutes. Tell him when a result changes the preferred strategy, when his access or decision is needed, and why another agent would save time.

- Use parallel agents for independent product hypotheses or for reproduction from a frozen specification. Keep design, tuning and final evaluation of the same rule in sequence. One lead integrates results and owns STATUS.md to avoid conflicting updates.
- Claim an issue with the agent name, branch and deliverable before starting. Use separate worktrees for concurrent repository edits. A worker without GitHub access can give its result to the lead for publication.
- At a meaningful milestone, the lead updates the research note, issue and STATUS.md together and pushes the verified changes. Include what changed, what remains uncertain, who owns the next action, and whether a live submission has actually occurred.
- When another model's access is unavailable, identify the actual reviewer and leave a reproducible handoff. Research notes should distinguish an independent calculation, a rerun of the same code, and a review of a summary.

- For each experiment, one agent owns the implementation. A second agent reviews the same commit. Use separate Git worktrees if both agents need to edit concurrently.
- Before fitting or tuning, write down the hypothesis, comparison strategy, days and success criterion. Build features using information available to the trader at decision time. Keep forward labels within each product and day.
- Leave a reproducible handoff in the experiment note with the author, tested revision, data days, command, per-day results, limitations and one specific question for the reviewer. If using a GitHub issue or PR, link it from the note.
- The reviewer reruns the comparison when the data is available, records discrepancies, and proposes a test that could explain any disagreement. Record the eventual decision and evidence in the same note, including negative results.
- Keep exchange credentials and authenticated download URLs out of files, commits and issue comments. A live submission requires Marco's request for that action.
