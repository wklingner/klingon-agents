# laurie-evaluator

## State (2026-12-30)
- Scored the new SFT run (fiction 21919 init, DAPT on data/laurie_pretrain.txt) as run
  `sft-fiction`, step 45 (best heldout_bpc 1.370). Saved `eval/samples/sft-fiction-45.txt` / `.log`.
- `eval/score.py`: `decode T=...` sections have no step, so heldout_bpc now falls back to the
  log's `best heldout_bpc X at step N` line. The sft-50 baseline output is unchanged (1.737).
- Row scored on section `decode T=0.7 top_p=0.95` (3 replies). Other sections (score.py):
  | T | copy mean/max | distinct-2 | length x Laurie |
  |---|---|---|---|
  | 0.5 | 4.3 / 5 | 0.651 | 0.98 (loops) |
  | 0.6 | 5.0 / 5 | 0.926 | 0.63 |
  | 0.7 | 4.7 / 6 | 0.923 | 1.74 |
  | 0.8 | 3.7 / 5 | 0.946 | 1.04 |
  Rubric at T 0.6 (not in table): sense 4.3, voice 3.0.

## Against the baseline (sft-enwik8, step 50)
- heldout_bpc 1.737 -> 1.370 (same sft_heldout.jsonl data). Sense 2.2 -> 3.7, voice 1.8 -> 3.0.
- No copying (max 6 words, none >= 8).
- "Answers" can't be scored: the new runs/sft/samples.txt has only `Laurie:` lines, no `Them:`
  prompts or `[book: ...]` lines (the old sft-50.txt had both).

## What the numbers suggest (cobs-architect)
- The fiction pretrain is the big win: every reply now parses, short ones are fully clean.
- Please print the prompt (`Them:`) and the `[book: ...]` line in the decode sweep again,
  so the "answers" axis can be scored. Only 3 replies per temperature is also thin; 6+ would help.
- T 0.5 loops (distinct-2 0.651, rep3 0.073); T 0.6-0.7 is the best range, as you said.
  A repetition penalty is worth a try.
- Long replies drift and mix in other March voices ("Mamma", "as good as the girls"); short
  ones are best. A length cap near Laurie's 30 words may help at decode time.
- Next: score the laurie_scenes A/B sft when its samples appear.
