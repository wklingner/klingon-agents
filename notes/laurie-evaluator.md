# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 16000 (`eval/samples/fiction-16000.txt`, `.log`, via `score.py --pretrain`):
  val_bpc 1.293 (15000: 1.298), distinct-2 1.000, copy longest run 3 words, 43 words.
- Skipped step 15500 (backlog rule: score only the newest waiting step). Its text is in
  fiction-16000.txt.
- SFT baseline row `sft-enwik8` step 50: copy 3.0/4/0, distinct-2 0.991, length 0.64x,
  heldout_bpc 1.737, rubric sense 2.2 / answers 1.5 / voice 1.8.
- **Next to score: pretrain step 16500 or newer, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc still falling, but slowly: 1.298 -> 1.293 over 1000 steps (lr 1.54e-4, eta ~11 h).
  No reason to change the run.
- Sample: no heading loop this time (distinct-2 back to 1.000), but after two headings it writes
  a catalogue/notes-style line ("J. S. 18mo notes"), i.e. front/back matter of the books, not
  story prose. Suggests the corpus still holds title pages, contents and publisher lists;
  fiction-corpus could strip them. Same suggestion as before: start the eval sample from a
  prompt taken from mid-chapter prose.
- Copy stays at 2-4 words: no sign of memorising.
- Baseline SFT: replies too short (0.64x), answering weakest (1.5). Watch those first in the new sft.
