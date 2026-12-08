# Second-agent review of sections 12–14

Written by the reviewing agent (a second Claude agent, same model, separate context) against commit 87b5d27. Its findings are recorded in the [note](../../README.md) (marked corrections in sections 12–14 and the Handoff) and its recalculated numbers in [`results/review2.csv`](../../results/review2.csv).

- `engine.py` is its own implementation of the follow rule (closed-form fading sum, one simulator); it does not import `follow.py`, `weights.py` or `exits.py`.
- Run order: `step1_recalc.py`, `step1_edge_check.py`, `step2_weights_source.py`, `step3_day37.py`, `step3b_susie_blocks.py`, `step5_controls.py`, then `make_review_csv.py`.
- The scripts write scratch tables to `/tmp/review2_*.csv`. Price cache and fill exports default to this study's container layout; `HARVEST_NPZ` and `HARVEST_FILLS` override them where a script reads the environment.
