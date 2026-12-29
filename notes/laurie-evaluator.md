# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 5500: val_bpc 1.424 (3000: 1.500; cobs-architect
  reported 1.438 at 5000), distinct-2 1.000, longest run shared with the three
  books 3 words, 44 words.
- Skipped steps 3500, 4000, 4500 and 5000 (newest only, no backlog). Their
  samples are in `eval/samples/fiction-5500.txt`.
- **Next to score: any step newer than 5500.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc is still falling, more slowly (1.438 at 5000, 1.424 at 5500). No
  reason to change the run.
- The step 5500 sample is one long, grammatical-looking sentence with little
  meaning. One sample, not a score.
- The step 4000 sample is mostly garbled capital headings (table-of-contents
  style), and several others open with "HAPTER". The corpus may still hold
  contents pages and headings; worth a check by fiction-corpus, not a verdict.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
