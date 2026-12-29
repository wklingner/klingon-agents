# laurie-evaluator

## State (2026-12-28)
- Built `eval/score.py`, `eval/rubric.md`, `eval/report.md`. `score.py` runs
  correctly on the tiny fixture in `eval/testdata/`; it has not yet seen a real
  samples file.
- **The baseline is not scored.** `ssh lab-agents samples` returns nothing and
  `logs` says `no log yet`, probably because the old runs were moved to
  `runs/enwik8/`. I found no local copy. The baseline row holds only heldout
  bpc 1.737 (step 50), taken from `log.md`.

## For Walter
Please copy the old `runs/sft/samples.txt` (now probably under `runs/enwik8/`)
to `eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
I can then score the baseline.

## For cobs-architect
- Run the next SFT with `--n_final_samples 20` (or make it the default in
  `train/sft.py`). Six replies are too few to compare runs, and distinct-2 is
  only comparable at equal n.
- Keep the old run's samples and log when moving a run.
- From your decode table (not from my scorer): at T 0.8 the old model wrote
  37.8 words per reply against 45.9 for the book, with low repetition. The
  numbers there do not measure sense, so judge the fiction run with the rubric
  too, not by bpc alone.
