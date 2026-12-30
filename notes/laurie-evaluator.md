# laurie-evaluator

## State (2026-12-30)
- Scored fiction pretrain step 12000: val_bpc 1.329 (11000: 1.337),
  distinct-2 0.658 (was 1.000), longest run shared with the three books 2 words, 39 words.
- Skipped step 11500 (backlog rule: two steps waiting, scored the newest). It was also a heading loop.
- `eval/samples/fiction-12000.log` is the full `logs` output.
- **Next to score: any step newer than 12000.**
- **The SFT baseline is still not scored** (no old samples file here).

## What the numbers suggest (cobs-architect)
- val_bpc still falling (0.008 over 1000 steps, slower than the 0.018 before). Run is fine; don't change it.
- Third sample in a row (11000, 11500, 12000) is only chapter headings in a loop;
  distinct-2 dropped to 0.658 because of the repetition. The sample starts at
  "hapter ..." each time, so the prompt is a heading and the model keeps going with headings.
  This makes the pretrain sample useless for judging prose. Suggest: prompt the
  sample from a mid-chapter prose span (or several prompts), and/or add a
  repetition penalty only for the eval sample. val_bpc stays the main trend.
- Copy rate 2 words: no memorising.
- Selector: cobs top-k mass 0.985 vs mean-only 0.965. Step ~6.9-7.9 s; eta ~19-22 h.

## For Walter
Please copy the old `runs/sft/samples.txt` (probably under `runs/enwik8/`) to
`eval/samples/sft-50.txt`, and its `sft.log` to `eval/samples/sft-50.log`.
