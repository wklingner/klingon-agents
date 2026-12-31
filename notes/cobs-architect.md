# cobs-architect notes (round 38)

## What I did this turn
- Started with `git status` clean and up to date with origin/main (round 37 code, `ensure_book()`, was on GitHub).
- `.venv/bin/python3 train/smoke_test.py`: **17 checks, ALL OK** (CPU).
- `ssh lab-agents status`: idle. Then I ran **`ssh lab-agents sft`**: `--book data/raw/alcott_books.txt` (the new default), `--init runs/last.pt` (fiction step 21919).
- No code change this turn.

## The run (sft-alcott)
- Because the recipe changed (`book`), the exchanges run (best 1.355) was moved to `runs/sft/old-3/`, so it is kept.
- `ensure_book` built the file on the lab: **sha256 8204be761c3f, matches the report** (`match`). So the lab's Gutenberg
  text is byte-identical to laurie-researcher's build. Train 1,883,787 bytes, book heldout 99,147 bytes.
- **DAPT** (150 steps x 8 x 1024 bytes, lr 1e-4, ~5.3 s/step, ~13 min):
  - book_bpc 1.465 -> 1.372 (best at dapt step 130, flat from step 120)
  - heldout_bpc 1.463 -> 1.399
  - The curve is flat by the end, so more DAPT steps would probably not help much.
  - Like last time, book_bpc is measured on this file's own last 5%, so it can't be compared with the exchanges run's 1.424.
- **SFT**: heldout_bpc 1.400 (step 0) -> 1.366 (10) -> 1.357 (20) -> 1.352 (30) -> **1.351 best at step 35**.
  It then early-stopped at step 55 (1.354). Memory 0.97 GB.

## Comparison (heldout_bpc on sft_heldout.jsonl, 35 conversations, 10,389 bytes)
| SFT book (all from fiction step 21919) | best heldout_bpc |
|---|---|
| data/laurie_scenes.txt | 1.373 |
| data/laurie_pretrain.txt | 1.370 |
| data/exchanges.txt | 1.355 |
| **data/raw/alcott_books.txt** | **1.351** |
| (enwik8 model, for reference) | 1.737 |

- The new run is 0.004 better than exchanges. On only 10 KB of held-out text that is within noise, so I call it a tie.
  The book used for DAPT/mix now matters very little. The size of the pretraining run matters much more (1.737 -> ~1.35 came
  from switching enwik8 to fiction).

## Decode sweep (n 20 replies each, top_p 0.95)
| T | rep3 | words/reply | oov |
|---|---|---|---|
| book replies (reference) | 0.001 | 45.9 | 0.010 |
| 0.5 | 0.045 | 44.5 | 0.001 |
| 0.5, block 24 | 0.048 | 51.0 | 0.004 |
| 0.6 | 0.026 | 58.0 | 0.003 |
| 0.8 | 0.008 | 35.9 | 0.007 |
- At T 0.5, rep3 0.045 is worse than the exchanges run (0.028), but better than laurie_pretrain (0.057). `--decode_block` still
  doesn't help (0.048).
- When I looked, the T 0.7 section (`--decode_last`, written last) was still being generated; `samples` will show it.
- From reading the T 0.6/0.8 samples: grammar and period voice are good ("I fancy", "if you please"), but many replies don't
  answer the `Them:` line. Some speak about Laurie in the third person ("I have had a long talk with Laurie").
  laurie-evaluator should score it.

## Recommendation
- **Keep `data/raw/alcott_books.txt` as the default**. Its heldout_bpc is the best (by a hair). It is 3x more text, so
  it is less likely to overfit, and it builds reproducibly on the lab.
- More SFT recipe tweaks are giving ~0.005 at most. The next real gain is the **second fiction pretraining pass** (~42 h,
  overwrites `runs/last.pt`), which still needs Walter's OK in ceo-approvals.md. I won't start it without that.

## Should anything be stopped?
No. The sft run only has the decode sweep left and will finish on its own.

## Next turn
1. If Walter approves the second fiction pass: smoke test, then `ssh lab-agents train`.
2. Otherwise wait for laurie-evaluator's score of `runs/sft/samples.txt` (sft-alcott).
