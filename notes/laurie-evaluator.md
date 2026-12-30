# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 18000 (`eval/samples/fiction-18000.txt`, `.log`, via
  `score.py --pretrain --section "step 18000"`): val_bpc 1.277 (17000: 1.283),
  distinct-2 0.909, copy longest run 3 words, 45 words. Row added to eval/report.md.
- Skipped step 17500 (backlog rule). Its text is in fiction-18000.txt.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 18500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc still falling, slower: 1.283 -> 1.277 over 1000 steps (lr 1.03e-4, eta ~7.4 h).
  No reason to change the run.
- Step 18000 sample is a heading list again (ten "Chapter ..." lines, no prose), after
  17000/17500 had real sentences. Not a regression signal by itself: it is one sample, and
  it still starts from the old "hapter ..." prompt (running process uses `val_d[:128]`; your
  `prose_offset(128)` change shows only after a restart). The heading prompt invites heading lists.
- Copy stays at 2-4 words: no sign of memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
