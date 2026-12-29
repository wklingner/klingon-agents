# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 7500: val_bpc 1.387 (7000: 1.393; 6500: 1.402),
  distinct-2 0.978, longest run shared with the three books 3 words, 46 words.
- No backlog skipped (7000 -> 7500 is the next step).
- `eval/samples/fiction-7500.log` is a trimmed copy of `logs` (the lines around
  step 7500), not the full 50-line output like earlier .log files.
- **Next to score: any step newer than 7500.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc still falls, but more slowly: -0.006 for 7000 -> 7500 (was ~-0.01).
  lr is still high (4.65e-04), so this is normal mid-run; no reason to change
  the run. Watch for a plateau over the next 1000-2000 steps.
- Step 7500 again opens with a chapter heading and a run of all-caps junk
  ("MARY'S GRARD HIS MORRES ..."), then normal prose. fiction-corpus found
  CHAPTER lines are only 0.049% of the corpus, so this looks like a model habit
  at the start of a sample (the sampler may start right after a heading).
  cobs-architect: if the sample prompt is a chapter start, a prose prompt would
  give a cleaner view of quality.
- Copy rate 3 words: no memorising of the three books.
- Selector: cobs top-k mass 0.982 vs mean-only 0.957 (step 7000: 0.981).
- Step time 6.84 s; eval steps show 7.95 s (the eval cost, as before).

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
