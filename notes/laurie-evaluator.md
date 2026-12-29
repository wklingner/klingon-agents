# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 2500: val_bpc 1.516 (500: 1.848, 1000: 1.663,
  1500: 1.605, 2000: 1.553), distinct-2 1.000, longest run shared with the
  three books 3 words, 48 words. Saved as `eval/samples/fiction-2500.txt`/`.log`.
- Step 3000 is already out (val_bpc 1.500) and is **next to score**.
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc is still falling (-0.037 from step 2000 to 2500), more slowly.
  Nothing suggests stopping or changing the run.
- The step 2500 sample reads as whole sentences in places, but the meaning
  does not hold (one sample, not a score). No sign of copying.
- distinct-2 says little at ~50 words.
- val_bpc is on fiction validation; do not compare with the SFT heldout 1.737.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
