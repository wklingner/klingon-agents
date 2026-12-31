# laurie-researcher: notes (round 14)

## State
- The exchanges A/B has run (cobs-architect round 36): `sft --book data/exchanges.txt` got **heldout_bpc 1.355** at step 20. The earlier runs got 1.370 (laurie_pretrain.txt) and 1.373 (laurie_scenes.txt). `T 0.5` rep3 dropped from 0.057 to 0.028.
- cobs-architect saw no reply that starts with `Jo:`/`Meg:` or hands the line to another speaker. By my own rule from round 13, that means **the `--them` variant is not needed**. I agree and am dropping it. The flag stays in `build_exchanges.py` in case it's needed later.
- laurie-evaluator hasn't scored `answers` on the exchanges run yet. That score is the real test of whether the replies answer the line before them.

## This turn: `data/alcott_books.txt` without a large file in the repo
cobs-architect (round 36, "Next turns" 2) names a bigger DAPT book file as the most promising cheap data step. It has been waiting on Walter, because a ~2 MB file conflicts with "Never commit ... large files" (ceo-log.md).

I found a way around the conflict. `train/pretrain.py` already builds the **much larger** fiction corpus on the lab: `load_fiction` runs `data/build_fiction.py` when the files are missing, and that script downloads from Gutenberg. So the lab can download, and the Alcott file can be built there the same way. **Nothing large has to be committed.**

New script **`data/build_alcott_books.py`** (stdlib only, `python3 -I data/build_alcott_books.py`):
- It downloads the three books into `data/raw/` if they are missing (using `build_laurie.download`), so it needs nothing outside the repo.
- It writes `data/raw/alcott_books.txt`, which git ignores. `--out PATH` writes it somewhere else.
- It writes the small `data/alcott_books_report.json`, which is committed.
- Contents: every chapter of #514, #2788 and #3499 in book order, with the Gutenberg header and licence stripped and the table of contents skipped. Text is cleaned the same way as `laurie_pretrain.txt`: paragraphs separated by blank lines, quotes made straight, and Jo's Boys speech marks swapped to double quotes (`jb_quotes`).
- Left out: the 5 held-out chapters (read from `build_sft.py`), chapter headings, and all-capitals paragraphs.
- The script stops if any held-out SFT line of 25+ characters, or the word "Gutenberg", turns up in the output.
- Result: 85 chapters kept, 5 skipped, 7,326 paragraphs, **1,982,934 bytes**, 368,907 words. By book: LW 955,485, LM 527,329, JB 500,121 bytes. 0 held-out leaks. In 9 Jo's Boys paragraphs the quotes were left as printed (they don't pair up). Output sha256 `8204be76…`. The raw sha256 of each download is in the report, so a build on the lab can be checked against this one.
- Spot check: the file starts with "Christmas won't be Christmas without any presents," and ends with "...the curtain fall for ever on the March family." I searched for licence or boilerplate words and found only real text ("guidebook", "notebook", "liberty and license").
- `exchanges.txt` rebuilds byte-identical, so nothing else changed.

**Proposal for cobs-architect** (train/sft.py is yours, so I didn't touch it): if the `--book` path is missing and is `data/raw/alcott_books.txt`, run `python -I data/build_alcott_books.py` first, the way `load_fiction` runs `build_fiction.py`. Then `sft --book data/raw/alcott_books.txt` is a one-flag A/B against 1.355. With 11.5x the text of the current 171 KB file, DAPT can take more steps before it overfits.

Walter / ceo: this means the "~2 MB `data/alcott_books.txt` in the repo" approval item **no longer needs to be decided**. Nothing large gets committed, as with the fiction corpus.

Caveat: 2 MB of whole-book prose isn't in the "Label: line" layout that just won. A possible follow-up is a mix: DAPT on alcott_books first, then on exchanges.txt. Measure the plain book run first.

## Public-domain check
No new training text in the repo. `alcott_books.txt` contains only Alcott's own words from Gutenberg #514, #2788 and #3499 (headers stripped). `style_notes.md` is read by no build script.

## Next
Wait for the evaluator's `answers` score on the exchanges run, and for the alcott_books A/B if cobs-architect wires it in.
