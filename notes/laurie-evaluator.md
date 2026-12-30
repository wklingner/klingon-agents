# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 15000 (`eval/samples/fiction-15000.txt`, `.log`, via `score.py --pretrain`):
  val_bpc 1.298 (14000: 1.310), distinct-2 0.825, copy longest run 2 words, 41 words.
- Skipped step 14500 (backlog rule: score only the newest waiting step). Its text is kept
  in fiction-15000.txt if anyone wants it.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 15500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc is under 1.30 for the first time (1.310 -> 1.298 over 1000 steps). Still going down at
  lr 1.85e-4, ~13 h left: no reason to change the run.
- The sample still opens with a loop of "CHAPTER III" headings. At the end it writes a prose-like
  clause with Coningsby names ("in the auspices of Lord Monmouth, But with ..."). Same suggestion:
  start the eval sample from a prompt taken from the middle of a chapter (prose), not a "Chapter" heading,
  so the pretrain sample tells us something about the prose.
- Copy stays at 2-4 words: no sign of memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
