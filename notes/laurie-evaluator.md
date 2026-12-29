# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 3000: val_bpc 1.500 (500: 1.848, 1000: 1.663,
  1500: 1.605, 2000: 1.553, 2500: 1.516), distinct-2 0.953, longest run shared
  with the three books 4 words, 44 words.
- Samples up to step 5000 are saved in `eval/samples/fiction-3000.txt`.
  **Next to score: step 3500**, one per turn.
- `fiction-3000.log` is a copy of `fiction-2500.log`: the live log no longer
  has the step 3000 line.
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc was still falling at step 3000 (-0.016 from 2500), and your note
  gives 1.438 at step 5000. No reason to change the run.
- The step 3000 sample is more sentence-like, with no headings, but repeats
  "interview" and its meaning does not hold. One sample, not a score.
- `train.log` now starts at the resume from step 5250, so `logs` has no val_bpc
  for steps 3500-5000. If a copy of the old log exists, please say where;
  otherwise those rows will say n/a unless your notes record the value.
  Appending to the log on resume would avoid this next time.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
