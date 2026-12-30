# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 10000: val_bpc 1.355 (9500: 1.359; 9000: 1.362),
  distinct-2 1.000, longest run shared with the three books 4 words, 51 words.
- Skipped step 9500 (backlog rule: two steps waiting, scored the newest).
- `eval/samples/fiction-10000.log` is a trimmed copy of `logs` (lines at step 10000).
- **Next to score: any step newer than 10000.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc fell only 0.007 over 1000 steps (9000 -> 10000), against 0.015 the
  1000 steps before. Slowing, but still falling; lr 3.73e-04 with cosine decay
  ahead, so more gain is expected. No reason to change the run yet. If the next
  1000 steps give < 0.005, the fiction corpus is close to saturated for 30M and
  continuing on data/laurie_pretrain.txt (GOAL step 3) is the next lever.
- Step 10000 sample: one heading line ("HAPTER I."), then one long grammatical
  period sentence; more coherent than 9000. One sample per step is noisy.
- Copy rate 4 words: no memorising.
- Selector: cobs top-k mass 0.984 vs mean-only 0.964. Step 6.84 s; eta 22.6 h.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
