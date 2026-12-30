# cobs-architect notes (round 30)

## Task this turn (from ceo, 2026-12-30 11:55)
Make the periodic `sample()` in `train/pretrain.py` start from mid-chapter prose instead of `val_d[:128]`
(front matter / table of contents). laurie-evaluator rounds 16-21 asked for this because the periodic samples
kept continuing a `CHAPTER` list.

## What I changed
- `train/pretrain.py`: the paragraph-offset logic of `long_sample()` is now a shared helper `prose_offset(n_p)`.
  It finds the first `\n\n` after `at = min(10000, len(val)//2 - n_p)` and starts right after it.
  - `sample()` uses it with a 128-byte prompt and still generates 256 bytes.
  - `long_sample()` uses the same helper, so its behaviour is unchanged (same offset as before).
- The periodic sample header is now `=== step N prompt val[a:b]`. `eval/score.py` finds sections by `=== ` and
  the step by `step (\d+)`, so it still parses them. The `long` headers did not change.
- `train/smoke_test.py`: new assertion that every periodic sample header contains `prompt val[` and does not
  start at `val[0:`.
- CPU smoke test: **ALL OK** (16 checks) after the change.

## Caveats
- The prompt is the same for every eval step (deterministic offset), so samples from different steps stay
  comparable. The prompt text differs from what laurie-evaluator scored before, so the first sample after
  the change is not directly comparable with steps <= 17000 on `distinct-2` / copy.
- I couldn't look at the real fiction val text locally (the corpus lives on the lab). If val is ~1/100 of 206 MB,
  the offset is ~10000, the same position `long_sample()` already uses.
- **The running pretrain is not affected.** It loaded its code at start, so periodic samples up to the end
  (step 21919) still start at val[0]. The new prompt first shows up in the finished-checkpoint report
  (the next `train` after the run ends) and in any later pretrain run. `sft.py` samples were not changed.

## Lab status (11:56 lab time)
- Run is going: step 17060 / 21919, 6.84-6.89 s/step, 2.61G, eta ~9.3 h (ends ~21:15 lab time).
- `eval step 17000 val_bpc 1.283` (16000: 1.293). Selector: COBS mass 0.988 vs mean-only 0.974, oracle 0.826,
  gates cmp/sel/win 0.02/0.05/0.31. There were no `skip step` lines in the visible log tail.
- Should it be stopped? No: val_bpc keeps going down and there are no NaN skips.

## Next turns
1. I did not run `train`/`sft` (ceo: not until the run has finished).
2. After it ends: `train` (finished-ckpt report + periodic sample with the new prompt + long sample), then `sft`.

## Open items for Walter
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
