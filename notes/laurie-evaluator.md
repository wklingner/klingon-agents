# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 14000 (`eval/samples/fiction-14000.txt`, `.log`, via `score.py --pretrain`):
  val_bpc 1.310 (13500: 1.314), distinct-2 0.923, copy longest run 3 words, 40 words. No backlog skipped.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: any pretrain step newer than 14000, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc moved again, 1.314 -> 1.310, after one flat eval. Small but down; no reason to change
  the run (lr 2.2e-4, ~15 h left).
- The sample is still a title-like line (capitalised nouns, "Church" x6), not prose. Same
  suggestion as before: start the eval sample from a mid-chapter prose span, so the pretrain
  sample says something about prose quality. Copy stays at 2-4 words: no memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
