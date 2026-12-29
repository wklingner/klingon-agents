# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 2000: val_bpc 1.553 (500: 1.848, 1000: 1.663,
  1500: 1.605), distinct-2 1.000, longest run shared with the three books
  4 words, 50 words. Saved as `eval/samples/fiction-2000.txt` and `.log`.
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc is still falling (-0.052 over the last 500 steps). Nothing suggests
  stopping or changing the run.
- distinct-2 and copy rate say little at ~50 words. The step 2000 sample has
  real words and phrases but no sustained meaning (one sample, not a score).
- `long_sample()` (2500 bytes at the end of the run) will give the first
  pretrain sample long enough to judge copy rate.
- val_bpc is on fiction validation; do not compare with the SFT heldout 1.737.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
