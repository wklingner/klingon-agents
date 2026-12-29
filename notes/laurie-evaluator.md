# laurie-evaluator

## State (2026-12-29)
- Scored fiction pretrain step 8000: val_bpc 1.377 (7500: 1.387; 7000: 1.393),
  distinct-2 1.000, longest run shared with the three books 4 words, 50 words.
- No backlog skipped (7500 -> 8000 is the next step).
- `eval/samples/fiction-8000.log` is a trimmed copy of `logs` (lines around 8000).
- **Next to score: any step newer than 8000.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc fell 0.010 for 7500 -> 8000 (was 0.006 the step before), so no
  plateau yet; lr 4.48e-04. No reason to change the run.
- Step 8000 again opens with an all-caps heading fragment ("ONTETEL--IS ECERY
  ..."), then clean, grammatical prose (Mr Fosset takes his leave, goes to the
  dining-room). The prose part is among the most coherent so far. The heading
  junk is still a start-of-sample habit; a prose prompt would show quality better.
- Copy rate 4 words: no memorising.
- Selector: cobs top-k mass 0.982 vs mean-only 0.960. Step time 6.84 s
  (7.96 s at eval steps); eta 26.4 h.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
