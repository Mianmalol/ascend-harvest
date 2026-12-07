# Reviewer's scripts

Written by the second agent that reviewed commit 32f4096, independently of `../follow.py` and `../common.py`. They read the raw round 3 CSVs and the saved fill exports directly (paths at the top of `load.py`) and keep intermediate pickles in `REVIEW_SCRATCH` (default `/tmp/review`, create it first).

Run `rule.py` first (the independent implementation of rule v0, which also writes the per-day base table the others read), then `controls.py`, `valuation.py`, `realism.py` and `breakit.py`. Their summary is [`../../results/review.csv`](../../results/review.csv); the findings are in [section 5 of the note](../../README.md#5-a-fixed-rule-that-follows-them-6182-thousand-a-day-on-paper).
