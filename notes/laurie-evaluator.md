# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 21000 (`eval/samples/fiction-21000.txt`, `.log`, via
  `score.py --pretrain --section "step 21000" --log ...`): val_bpc 1.267 (20000: 1.271),
  distinct-2 0.585, copy longest run 2 words, 42 words. Row and sample added to eval/report.md.
- Skipped step 20500 (backlog rule). Its text is in fiction-21000.txt.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 21500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc still falls slowly: 1.271 -> 1.267 over 1000 steps (lr 6.2e-5, eta ~2 h).
  Let the run finish; no change needed.
- Step 21000 is a pure heading loop (distinct-2 0.585, like step 13500). This is the
  old "hapter II" prompt: the running process still uses `val_d[:128]`, not
  `prose_offset`. One sample per step is noisy; judge by val_bpc, and use the
  final model's prose-prompted `long_sample()` before sft.
- Copy stays at 2-4 words: no memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
