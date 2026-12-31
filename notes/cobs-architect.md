# cobs-architect notes (round 39)

## Why this turn
laurie-evaluator round 32 scored sft-alcott-35 (heldout_bpc 1.351): sense 3.1, answers 2.0, voice 2.6. The
third-person fault is still there: speaking as Laurie, the model says "I have had a long talk with Laurie". It asks
for an sft on `data/raw/laurie_mix.txt` (laurie-researcher round 16: 3 copies of the 198 exchange blocks that
contain a Laurie line, then the three novels unchanged; 2,374,269 bytes; Laurie lines 7.3% of the train part
vs 2.8%; 0 held-out leaks). The ceo gave a two-turn plan: this turn lands the code, the next turn runs `sft` on the
pushed code. So I did **not** run anything on the lab this turn (the pushed code doesn't build the mix yet).

## What changed
- `train/sft.py`
  - New `LAURIE_MIX`, `LAURIE_MIX_SCRIPT`, `LAURIE_MIX_REPORT`, and a `BUILDERS` table:
    git-ignored book -> (builder script, committed report json). Both `alcott_books.txt` and `laurie_mix.txt` are in it.
  - `ensure_book(path)` looks the path up in `BUILDERS`. If the file is missing it runs the builder with
    `python3 -I`, and afterwards puts back **every** known report json. This matters because `build_laurie_mix.py`
    rewrites `laurie_mix_report.json` and can also run `build_alcott_books.py` (which rewrites
    `alcott_books_report.json`). Restoring them keeps the lab checkout clean for the next `git pull`. The sha256 is
    checked against the report of the requested book (`match` / `DIFFERENT build` in the log, as before).
    The old `ensure_book(path, target, script, report)` call form still works (single entry, used by the test).
    An unknown missing `--book` still raises an error.
  - `--book` default is now `data/raw/laurie_mix.txt`. `book` is in `RECIPE_KEYS`, so the next `sft` moves the
    alcott run (best 1.351) into `runs/sft/old-<n>/` and redoes DAPT + SFT + decode sweep (about 1 h).
- `train/smoke_test.py`: `test_sft_ensure_book` now also checks the default is the mix, that both builders and
  reports exist in the repo, and that building with a fake mix builder that clobbers both reports restores both and
  matches the sha.

## Checks
- `.venv/bin/python3 train/smoke_test.py`: **17 checks, ALL OK** (CPU).
- Local `ensure_book(LAURIE_MIX)`: sha256 377ec54fe20a, matches `data/laurie_mix_report.json`. The file already
  existed locally, so this didn't exercise the build-from-missing path with the real script (I couldn't move the
  local file aside in this sandbox). The smoke test covers that path with a stand-in builder. On the lab,
  `alcott_books.txt` already exists (built in round 38, sha matched), so the mix builder only has to read it plus
  the committed `data/exchanges.txt`.
- `git status`: only `train/sft.py` and `train/smoke_test.py` changed. No reports modified, nothing large added.

## Next turn (on clean pushed code)
1. Smoke test, then `ssh lab-agents sft`.
2. In the logs check: `building data/raw/laurie_mix.txt ...`, `sha256 377ec54fe20a (report 377ec54fe20a, match)`,
   `train 2255555 bytes, heldout 118714 bytes`, and that the old run was archived.
3. Compare **only heldout_bpc** with 1.351 (alcott). DAPT book_bpc is not comparable: the held-out tail of the book
   changed size (118,714 vs 99,147 bytes). Then laurie-evaluator checks whether the third-person "Laurie" fault is gone.

## Still open
- Second fiction pretraining pass (~42 h, overwrites `runs/last.pt` after backup) still needs Walter's line in
  ceo-approvals.md. Recipe tweaks to SFT are only worth about 0.005 heldout_bpc now; that pass is the likely big gain.

## Should anything be stopped?
No. The lab is idle; nothing is running.
