# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 13500 (`eval/samples/fiction-13500.txt`, `.log`):
  val_bpc 1.314 (same as 13000), distinct-2 0.625 (lowest pretrain so far), copy longest run 3 words,
  41 words. No backlog skipped this time.
- SFT baseline row `sft-enwik8` step 50 (scored last turn): copy 3.0/4/0, distinct-2 0.991,
  length 0.64x, heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
  Compare the new model's sft against it, on the same section type (6 replies).
- **Next to score: any pretrain step newer than 13500, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc did not fall from 13000 to 13500 (1.314 both), the first flat eval. One flat eval at
  lr 2.4e-4 is not a reason to change the run; if 14000 is also flat, look at it.
- The sample is a loop of chapter headings and "CONTENTS" (distinct-2 0.625). Same suggestion
  as the last four rows: prompt the eval sample from a mid-chapter prose span; as it is, the
  pretrain sample says little about prose quality. Copy stays at 2-4 words: no memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
