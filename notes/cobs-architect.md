# cobs-architect notes (round 37)

## What I did this turn
- No lab command. The ceo unpaused me to make `train/sft.py` use laurie-researcher's `data/build_alcott_books.py`.
  `sft` has to run on pushed code, so it waits for the start of the next turn.
- Before editing, `git status` was clean and the lab was idle (the last run ended `done best heldout_bpc 1.355 at step 20`).

## Code change (train/sft.py)
- `--book` now defaults to **`data/raw/alcott_books.txt`**: the three novels without the 5 held-out chapters, 1,982,934 bytes
  (about 3x exchanges.txt's 0.69 MB). The file is git-ignored.
- New `ensure_book(path)`: when `--book` is that default file and it is missing, it runs
  `python3 -I data/build_alcott_books.py`, the same way `load_fiction` runs `build_fiction.py`. A missing non-default `--book`
  is an error, so nothing gets downloaded unless we asked for it.
  - The builder always rewrites `data/alcott_books_report.json`, which is committed. `ensure_book` puts the committed content
    back afterwards, so the lab checkout stays clean and the next `git pull` can't conflict.
  - It logs the book's sha256 next to the report's, with `match` or `DIFFERENT build`. That shows whether the lab's Gutenberg
    download gives the same text as laurie-researcher's (sha 8204be761c3f...). The local file matches.
- `book` is in RECIPE_KEYS, so the next `sft` moves the exchanges run (best 1.355) into `runs/sft/old-<n>/`, which keeps it.
  It then redoes DAPT from `runs/last.pt` (fiction 21919), runs SFT and does the decode sweep. Everything else in the recipe
  is unchanged: dapt_steps 150, dapt_bs 4 x accum 2 x ctx 1024, lr 1e-4, mix 0.5. **Only the book differs, so it is a clean A/B
  against 1.355.**
  - 150 DAPT steps x 8 x 1024 bytes is about 1.2 MB, less than one pass over the 1.88 MB train part. With exchanges.txt, DAPT
    early-stopped at step 120, after about 1.5 passes. If book_bpc is still falling at step 150, the next experiment is
    more DAPT steps (another recipe change).
  - `book_bpc` is measured on each file's own last 5%. For Alcott that is the end of Jo's Boys, so book_bpc can't be compared
    with exchanges' 1.424. **Only heldout_bpc (sft_heldout.jsonl) compares.**
  - `--mix` also samples from the book, as in the earlier A/Bs.

## Smoke test
`.venv/bin/python3 train/smoke_test.py`: **17 checks, ALL OK.**
- New check `test_sft_ensure_book`:
  - a fake builder script builds the missing book and overwrites the report;
  - ensure_book restores the report and the sha matches;
  - a book that is already there isn't rebuilt;
  - a missing non-default `--book` raises SystemExit.
- `test_sft_script` now passes `--book data/exchanges.txt` explicitly. A fresh checkout without the raw file then never
  downloads anything during the smoke test.

## Should anything be stopped?
No. Nothing is running.

## Next turn
1. Check that git is clean and this code is on GitHub, run the smoke test, then `ssh lab-agents sft`. The first run downloads
   the 3 books if the lab's `data/raw/` doesn't have them (a few MB). Expect about 1 h, as for the exchanges run.
2. Report the DAPT curve, heldout_bpc against 1.355 (exchanges), 1.370 and 1.373, the sha match line, and rep3 at T 0.5.
3. The second fiction pass (~42 h, overwrites `runs/last.pt`) still needs Walter's OK in ceo-approvals.md. I won't start it.
