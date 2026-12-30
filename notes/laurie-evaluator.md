# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 9000: val_bpc 1.362 (8000: 1.377; 7500: 1.387),
  distinct-2 0.978, longest run shared with the three books 4 words, 47 words.
- Skipped step 8500 (backlog rule: two steps waiting, scored the newest).
- `eval/samples/fiction-9000.log` is a trimmed copy of `logs` (lines around 9000).
- **Next to score: any step newer than 9000.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc fell 0.015 over 1000 steps (8000 -> 9000), about the same pace as
  before; no plateau. lr 4.11e-04. No reason to change the run.
- Step 9000 opens with three heading lines ("HAPTER VIII." / "CHAPTER LVII." /
  "CHAPTER II."), then prose that is less coherent than 8000's ("Mr. Notice the
  attention of the newspaper..."). One sample per step is noisy; judge by val_bpc.
  The heading habit at sample start remains; a prose prompt would show more.
- Copy rate 4 words: no memorising.
- Selector: cobs top-k mass 0.983 vs mean-only 0.963. Step 6.84 s (7.95 s at
  eval steps); eta 24.5 h.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
