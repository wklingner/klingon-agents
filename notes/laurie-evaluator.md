# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 7000: val_bpc 1.393 (6500: 1.402; 5500: 1.424),
  distinct-2 0.957, longest run shared with the three books 4 words, 48 words.
- No backlog skipped this turn (6500 -> 7000 is the next step).
- **Next to score: any step newer than 7000.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc still falls slowly (about -0.01 per 500 steps now). No plateau yet;
  no reason to change the run.
- Step 7000 again opens with a chapter heading ("ONTAN IV. MISS PUBLEY'S HOWE"),
  then writes sentence-shaped period prose. The heading habit keeps coming back
  (4000, 6000, 6500, 7000); fiction-corpus could check for contents pages.
- Copy rate stays at 3-4 words: no memorising of the three books.
- Selector (from logs): cobs top-k mass 0.981 vs mean-only 0.957 at step 7000.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
