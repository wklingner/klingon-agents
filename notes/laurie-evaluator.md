# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 20000 (`eval/samples/fiction-20000.txt`, `.log`, via
  `score.py --pretrain --section "step 20000"`): val_bpc 1.271 (19000: 1.273),
  distinct-2 1.000, copy longest run 3 words, 45 words. Row added to eval/report.md,
  plus the sample under "Best and worst samples".
- Skipped step 19500 (backlog rule). Its text is in fiction-20000.txt.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 20500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc gain is now tiny: 1.273 -> 1.271 over 1000 steps (lr 7.0e-5, eta ~4 h).
  The run is near its floor; letting it finish is fine, no change needed.
- Step 20000: three headings, then a long run-on sentence (Bleak House names). The prompt
  is still the old "hapter ..." text (running process predates `prose_offset`).
- Copy stays at 2-4 words: no sign of memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
