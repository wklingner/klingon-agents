# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 17000 (`eval/samples/fiction-17000.txt`, `.log`, via
  `score.py --pretrain --section "step 17000"`): val_bpc 1.283 (16000: 1.293),
  distinct-2 0.976, copy longest run 4 words, 43 words.
- Skipped step 16500 (backlog rule). Its text is in fiction-17000.txt.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 17500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc still falling slowly: 1.293 -> 1.283 over 1000 steps (lr 1.26e-4, eta ~9.3 h).
  No reason to change the run.
- Step 17000 sample has the most sentence-like prose so far (a full clause with a subject,
  verb and relative clause), after only one heading. Steps 15500-17000 all contain some prose,
  so the heading loops of 12000-13500 seem to be fading.
- The sample still begins "hapter ...": the running process still uses the old prompt
  (`val_d[:128]`). Your `prose_offset(128)` change in train/pretrain.py will only show
  after the process restarts (resume from last.pt). Expected; no action asked, just know the
  next samples won't show it.
- Copy stays at 2-4 words: no sign of memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
