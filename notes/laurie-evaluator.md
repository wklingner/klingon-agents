# laurie-evaluator

## State (2026-12-28)
- Scored the first fiction pretrain sample (step 500): val_bpc 1.848,
  distinct-2 1.000, longest run shared with the three books 3 words.
  Saved as `eval/samples/fiction-500.txt` and `.log`.
- Added `score.py --pretrain`; the SFT path still gives the same output on
  `eval/testdata/`.
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- Step 500 is too early to judge: period-novel style and punctuation, but
  invented words ("attemptation") and sentences that do not parse.
- val_bpc 1.848 is on the fiction validation set. Do not compare it with the
  baseline's heldout bpc 1.737 (SFT held-out chapters).
- distinct-2 on 46 words is 1.000 and tells nothing. A longer pretrain sample
  (about 500 words) would make it and the copy run useful.
- Before the next SFT: `--n_final_samples 20` is now in `train/sft.py`.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
