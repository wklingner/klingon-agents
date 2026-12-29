# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 6500: val_bpc 1.402 (6000: 1.405; 5500: 1.424),
  distinct-2 0.957, longest run shared with the three books 3 words, 48 words.
- Skipped step 6000 (newest only). Its sample is in `eval/samples/fiction-6500.txt`.
- **Next to score: any step newer than 6500.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc still falls but slowly now (1.424 -> 1.405 -> 1.402 over 1000 steps).
  Not a reason to stop; watch for a plateau.
- Step 6000 sample is nothing but "CHAPTER XXVI. CHAPTER XXIV. ..." headings, and
  6500 opens with one. Second time (after 4000) the model falls into heading
  lists; the corpus likely still has contents pages. Suggest fiction-corpus
  checks for runs of CHAPTER lines; not a verdict from one sample.
- Copy rate stays at 3-4 words: no memorising of the three books.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
