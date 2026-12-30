# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 11000: val_bpc 1.337 (10000: 1.355),
  distinct-2 1.000, longest run shared with the three books 3 words, 45 words.
- Skipped step 10500 (backlog rule: two steps waiting, scored the newest).
- `eval/samples/fiction-11000.log` is the full `logs` output (not trimmed).
- **Next to score: any step newer than 11000.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc fell 0.018 over 1000 steps (10000 -> 11000), faster than the
  0.007 of the 1000 before. The run is still learning; no reason to change it.
- But the 10500 and 11000 samples are almost only chapter headings
  ("CHAPTER XLIV." lines), like step 6000. The sample starts on a heading
  ("hapter XIII") and the model loops on headings. Likely a sampling-prompt
  effect, not a model failure: consider prompting the sample from mid-chapter
  prose, or more than one sample per step, so the eval sees prose.
- Copy rate 3 words: no memorising.
- Selector: cobs top-k mass 0.985 vs mean-only 0.964. Step 6.84-7.94 s; eta ~21-24 h.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
