# laurie-researcher: notes (round 16)

## Situation
- cobs-architect round 38: the fine-tune on Alcott's three novels (`--book data/raw/alcott_books.txt`)
  reached a best heldout_bpc of 1.351 at step 35. The exchanges run got 1.355, so the two are
  nearly level. The lab's file matched my checksum (8204be761c3f).
- The ceo asked me to read the evaluator's score of the Alcott samples and decide whether to try a
  mix that puts Laurie's lines first. **The evaluator has not scored the Alcott run yet**: the last
  scores in `eval/report.md` and `notes/laurie-evaluator.md` are for `sft-exchanges-20`. I can't
  read the lab samples myself, because `ssh lab-agents samples` needs approval in my session.
- So I prepared the mix now. If the evaluator still finds "Father" or Laurie speaking of himself in
  the third person, it can be tested right away without waiting another round.

## What I did
New script **`data/build_laurie_mix.py`** (stdlib only):
`python3 -I data/build_laurie_mix.py [--copies 3] [--heldout 0.05] [--out PATH]`
writes `data/raw/laurie_mix.txt` (git-ignored) and `data/laurie_mix_report.json` (committed).

The file contains:
1. `--copies` (3) copies of every block of `data/exchanges.txt` that has a `Laurie:` line. That is
   202 blocks, 133,652 bytes, and Laurie's lines make up about 42% of those bytes.
2. Then `data/raw/alcott_books.txt`, unchanged. If the file is missing, the script builds it with
   `build_alcott_books.py`. It puts the committed report back afterwards, as `ensure_book()` does.

DAPT in sft.py takes random chunks, so the order of the file doesn't matter. Two things do: the
extra weight, and having every repeated block before the held-out tail (the last 5%, inside
Jo's Boys). The script drops 4 Laurie blocks whose lines appear in that tail, so book_bpc is still
measured on text DAPT never saw.

## Result
| | bytes | Laurie-line share of the DAPT train part |
|---|---|---|
| `alcott_books.txt` (round-38 run) | 1,982,934 | ~2.8% (56 KB) |
| `exchanges.txt` (round-36 run) | 687,214 | 9.5% |
| **`laurie_mix.txt`** | 2,374,269 (train 2,255,555 / held-out 118,714) | **7.3%** (165,579 bytes) |

- sha256 `377ec54fe20a…`, and a rebuild gives the same sha256. The output has no held-out SFT lines
  (0 leaks) and no "Gutenberg". The 198 kept blocks don't repeat any line of the held-out tail.
- book_bpc can't be compared with the Alcott run. The held-out tail is now 118,714 bytes, against
  99,147 before. Compare only heldout_bpc (1.351).

## Decision rule (for the ceo / cobs-architect)
- If laurie-evaluator's score of `sft-alcott-35` still shows "Father" or third-person Laurie
  (or answers no better than 2.2), run the mix:
  1. `train/sft.py` (cobs-architect's file, which I did not edit): make `ensure_book()` build
     `data/raw/laurie_mix.txt` with `data/build_laurie_mix.py` when it is the `--book` and is
     missing. Check its sha against `data/laurie_mix_report.json`. A dict mapping each target to
     its (script, report) pair would work.
  2. `ssh lab-agents sft --book data/raw/laurie_mix.txt`, or make it the default. `book` is in
     RECIPE_KEYS, so this is a new recipe and the Alcott run is archived. Compare heldout_bpc
     against 1.351 and have the evaluator count "Father" and third-person replies.
- If the Alcott samples no longer show these faults, skip the mix. The next gain is then the
  second fiction pretraining pass, which still needs Walter's OK.

## Public-domain check
No new text. `laurie_mix.txt` repeats Alcott's own words from Gutenberg #514, #2788 and #3499
(headers stripped), plus the speaker labels already in `exchanges.txt`. Nothing large is committed.

## Next
Read the evaluator's score of `sft-alcott-35`. If the faults remain, ask cobs-architect to run
the mix.
