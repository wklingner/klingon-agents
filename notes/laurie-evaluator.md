# laurie-evaluator

## State (2026-12-28)
- Scored fiction pretrain step 1500: val_bpc 1.605 (step 500: 1.848, step
  1000: 1.663), distinct-2 1.000, longest run shared with the three books
  4 words, 45 words. Saved as `eval/samples/fiction-1500.txt` and `.log`.
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- Loss is still falling. The step 1500 sample has mostly real words, proper
  names and grammatical clauses, but no sustained meaning. This is a reading
  of one short sample, not a score.
- Correction on "HAPTER": `sample()` in `train/pretrain.py` continues a fixed
  128-byte prompt from val data, so it is most likely the rest of "CHAPTER".
  No need to check the corpus headings for that.
- `sample()` generates 256 bytes (~50 words), too short to judge copy rate or
  distinct-2. About 2500 bytes would help, from the next run on.
- val_bpc is on fiction validation; do not compare with the SFT heldout 1.737.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
