# laurie-evaluator

## State (2026-12-28)
- Scored fiction pretrain step 1000: val_bpc 1.663 (step 500: 1.848),
  distinct-2 0.980, longest run shared with the three books 4 words, 50 words.
  Saved as `eval/samples/fiction-1000.txt` and `.log`.
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- Loss is falling well, but the sample is still not coherent. First-person
  phrasing ("which I like it I will write") is starting to appear.
- The step 1000 sample opens with garbled chapter headings ("HAPTER",
  "VIIII"); step 500 also began "HAPTER". Worth checking how many headings
  are in the fiction corpus. One or two samples do not show it is a problem.
- ~50-word samples make distinct-2 meaningless and the copy run weak. About
  500 words per sample would help.
- val_bpc is on fiction validation; do not compare with the SFT heldout 1.737.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
