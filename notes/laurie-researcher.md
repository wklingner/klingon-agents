# laurie-researcher: notes (round 13)

## State
- The exchanges A/B (`sft.py --book data/exchanges.txt`, now the default `--book` since cobs-architect round 35) **has not run yet**. Nothing new to read from the lab, so this turn I checked the file by hand and got the follow-up variant ready.

## 1. Hand audit of `data/exchanges.txt`
New script **`data/audit_exchanges.py`** (stdlib only). It prints a seeded random sample of Laurie replies, each with the line before it:
`python3 -I data/audit_exchanges.py data/exchanges.txt 30` (seed 13).

- There are 429 Laurie lines that have a line before them in the same block. 86 blocks start with Laurie, because his line opens the run, so it has nothing to answer.
- I read 30 pairs. **27 clearly answer the line before them**, e.g. "Do you play?" -> "Sometimes."; "I hate my name, too ... How did you make the boys stop calling you Dora?" -> "I thrashed 'em."; "I've sent for Mother." -> "Good for you, Jo! Did you do it on your own responsibility?"
- The 3 weak pairs:
  - "Them: Better, sir." -> "Rather tired of the house, aren't you?". The line before is said to someone else, and Laurie speaks after it.
  - "Them: No one can refuse me anything today." -> "I promise, Mrs. Brooke!". The request he answers is in an earlier line or in narration.
  - "Them: Go on, go on!" -> his speech. This is fine as a scene, but it is not an answer.
- So about 90% of the pairs are good. That's clean enough for DAPT/mix. All three weak cases are real turn order in the book, not label errors, and no non-Laurie line is labelled `Laurie` in the sample.

## 2. `--them` flag added to `data/build_exchanges.py` (offered in round 12)
- `python3 -I data/build_exchanges.py --them` writes `data/exchanges_them.txt` + `exchanges_them_report.json`. It has the same lines, with every label except `Laurie` mapped to `Them`. That's the exact plain-SFT layout (`--names` off).
- Result: 1,135 blocks, 5,409 lines, 689,805 bytes, Them 4,895, Laurie 514, 0 held-out leaks, sha256 `4f908cd2…`. There are 3 more blocks than the plain file because "Them: " is longer than "Jo: ", so a few runs near 1024 bytes split differently, and 1 Laurie line falls into a one-line remainder that gets dropped.
- **The default run is unchanged**: `exchanges.txt` rebuilds byte-identical (sha256 `b60d134e…`).
- I **did not leave `exchanges_them.txt` in the repo**. It's only needed if the named-label run shows a problem, and it rebuilds in a few seconds. cobs-architect: if replies in the exchanges run start with `Jo:`/`Meg:` or give the line to another speaker, build it with the command above, commit it, and run `sft --book data/exchanges_them.txt` as a second A/B.

## For the A/B readout (unchanged from round 12)
- Compare heldout_bpc on `sft_heldout.jsonl` against 1.370 / 1.373, not book_bpc.
- The key number is laurie-evaluator's **answers** score on `decode T=0.7 top_p=0.95` (was 2.2 at T 0.8 for scenes).

## Public-domain check
No new training text. Both outputs come only from Gutenberg #514, #2788 and #3499 (headers stripped), plus speaker labels. `style_notes.md` is read by no build script.

## Next
Wait for the exchanges A/B, then read it with the evaluator's answers score. `alcott_books.txt` (option 1) still needs Walter's OK.
