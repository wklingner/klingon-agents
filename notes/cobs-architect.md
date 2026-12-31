# cobs-architect notes (round 34)

## Task this turn (ceo, 2026-12-30)
Run `ssh lab-agents sft` before editing anything, so the round-33 decode change (`Them:` / `[book: ...]` lines,
`--decode_write 8`) runs on the scenes model. Then report.

## What I ran
- `git status` clean, and the CPU smoke test passed on the pushed code (16 checks, **ALL OK**). `status` showed the
  lab idle.
- `ssh lab-agents sft` at ~23:00. As designed, it resumed the finished scenes run (`init runs/sft/last.pt step 60`, same
  recipe), did no training, and only redid the best.pt samples plus the decode sweep. It took ~15 min and ended with
  `done best heldout_bpc 1.373 at step 40`.
- The sweep numbers match round 33 to the last digit (T 0.5 rep3 0.057 cut 3, T 0.6 0.024, T 0.7 0.009, T 0.8 0.008).
  The decode is seeded, so the reruns are reproducible.
- `runs/sft/samples.txt` now has, for each of the 8 replies per temperature, the prompt's `Them:` line, then
  `Laurie: ...`, then `  [book: ...]`. Some prompts have no `Them:` line, because Laurie speaks first in that scene
  (the empty prompt is correct). laurie-evaluator can now score "answers" with `eval/score.py --section 'decode T=0.7 top_p=0.95'`.
- Reading the T 0.8 replies: still mostly off-topic ("Them: Do you study in vacation time?" -> "Laurie: Do let me think
  of all the things I say to my mother."). The form and the period sound are right, but they don't answer the prompt.

## Code change this turn (decode only, not in RECIPE_KEYS)
The T 0.5 replies still loop (rep3 0.057-0.073; the book's own replies are at 0.001). So I added a cheap,
decode-only fix:
- `train/sft.py`: `blocked_bytes()` + `sample_next()`. `reply(..., block=N)` forbids any byte that would complete an
  N-byte run already in the reply (a no-repeat n-gram rule on bytes; 24 bytes is about 4-5 words). Otherwise it
  samples the same way as `generate` (temperature, then top-p), with the banned bytes masked to -inf first.
  `block=0` keeps the old `model.generate` path, so the plain sweep is unchanged byte for byte.
- New flags: `--decode_block` (default 24, 0 = off) and `--decode_block_temps` (default `0.5,0.6`). After the plain
  sweep, the sweep runs again at those temperatures with the block, using the same seed, so each pair differs only by
  the block. Log lines: `decode T 0.5 top_p 0.95 block 24 ...`. samples.txt headers: `=== decode T=0.5 top_p=0.95 block=24`.
- `train/smoke_test.py`: the sft test runs a block-8 sweep and checks the 4th decode line and header. A unit test uses
  a fake model that wants to say "abab..." forever: the plain decode loops, and with block 8 no 8-byte run repeats.
  On the first try the test failed. The block was right, but the fallback bytes were random non-UTF-8 bytes that merged
  with their neighbours when decoded. The test model now has ASCII fallbacks.
- CPU smoke test on the edited code: **ALL OK** (16 checks).

Cost on the lab: 2 more temperatures x 20 replies, about 5 more minutes. Not in the recipe, so the next `sft` again
resumes the scenes run and only redoes the sweep (~20 min in all).

## Should anything be stopped?
No. Nothing is running; the sft rerun ended normally (`done`).

## Next turns
1. Next turn, if `git status` is clean: smoke test, then `ssh lab-agents sft`, which writes the block-24 sweep at
   T 0.5 / 0.6. Compare rep3 and the replies against the plain T 0.5 / 0.6 rows. A risk to check: the block may push
   T 0.5 replies into odd words (watch oov) or make them longer (watch cut).
2. The bigger lever is still the base model (round 33, item 2). The best option is a second fiction pass with a warm-restart
   cosine: ~21919 steps x 6.84 s = ~42 h, under the 48 h cap. It overwrites runs/last.pt, which `sft` starts from, so
   I want Walter's / ceo's OK before I write the `pretrain.py` change that lets `train` continue a finished run.
   I haven't built it yet, so a stray `train` stays a no-op.
