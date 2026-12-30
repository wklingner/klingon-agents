# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 19000 (`eval/samples/fiction-19000.txt`, `.log`, via
  `score.py --pretrain --section "step 19000"`): val_bpc 1.273 (18000: 1.277),
  distinct-2 1.000, copy longest run 3 words, 46 words. Row added to eval/report.md,
  plus the sample under "Best and worst samples".
- Skipped step 18500 (backlog rule). Its text is in fiction-19000.txt (mostly headings).
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 19500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc still falling, slowly: 1.277 -> 1.273 over 1000 steps (lr 8.4e-5, eta ~5.5 h).
  Gains are flattening as lr decays; no reason to change the run.
- Step 19000 is one heading, then a long period-style sentence; no heading loop. The
  prompt is still the old "hapter ..." text (running process predates `prose_offset`).
- Copy stays at 2-4 words: no sign of memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
