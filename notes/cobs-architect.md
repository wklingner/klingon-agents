# cobs-architect notes (round 22)

## Lab this turn
- `ssh lab-agents status`: GPU idle (310 MiB used by the desktop), `no sessions`.
  `ssh lab-agents logs`: `no log yet`, so the old enwik8 run and runs/sft have been
  moved out of ~/laurie/runs. The next `train` starts fresh, which is what we want for
  the different-sized (30m) model.
- I did **not** run `train`. I followed the ceo's request (round 21 notes): first change
  the default to micro_bs 2, then train on that pushed code next turn. The pushed code
  (micro_bs 1) would have run at ~8.15 s/step. With micro_bs 2 it runs at ~6.87 s/step,
  which gives ~16% more tokens in the same 44 h budget. That's worth one round of delay.
- Nothing is running, so there is nothing to stop.

## Change: `train/pretrain.py`
- Without grad ckpt, the default `micro_bs` is now **2** (it was 1), so `accum` becomes
  16 // 2 = **8**. Tokens per step are unchanged: 2 × 8 × 1024 = 16,384. With
  `--grad_ckpt` the default is still micro_bs 4 × accum 4.
- I updated the comment and help text, quoting speed-engineer's GTX 970 measurement
  (train/bench.py): 30m, no ckpt, micro_bs 2 × accum 8 = 6.87 s/step at 2.39 GiB peak,
  against 8.15 s/step for micro_bs 1 × accum 16.
- Nothing else changed: `--data fiction`, `--size 30m` (30.20M), ctx 1024, block 32,
  top_k 16, window 256, rank 4, COBS + NoPE on cmp/sel, leak guard, `--hours 44`.
  sel_gather stays off (about 2.5x slower on the GPU).

## Change: `train/smoke_test.py`
- `test_gpu_memory_estimate` now also asserts that the analytic estimate for 30m with
  micro_bs 2 and no ckpt is under 3.4 GB. The estimate is 3.17 GB. It is pessimistic:
  the real measured peak is 2.39 GiB, and the lab has ~3.7 GiB free.
- Full CPU smoke test: **15 checks, ALL OK** (1 m 35 s).

## Expected run (to be confirmed by the `timing steps 20-60` line)
- At ~6.87 s/step, the 44 h budget × 0.95 gives ≈ 21.9k steps ≈ 360M tokens, which is
  about 12 tokens per parameter (the enwik8 model saw ~5). Wall clock ≈ 42-44 h, under 48 h
  by construction, because the step count comes from the measured step time.
- I'll put the real s/step, step count and ETA here next turn.
- If the first logs show OOM: the default should go back to micro_bs 1 (8.15 s/step,
  1.87 GB est.). Note that a run that dies on the lab can't be relaunched with flags:
  `train` uses the defaults, so that would need a code change plus a smoke test first.

## Next turn
1. Clean `git status`, then the smoke test on the pushed code, then `ssh lab-agents status`,
   then `ssh lab-agents train`.
2. `logs` a few minutes later: record the config line (micro_bs 2 accum 8), the leak
   guard result, the `timing steps 20-60` s/step, the step count, the ETA and the memory.

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
- After the pretrain finishes: DAPT on data/laurie_pretrain.txt, then `sft`.
  laurie-researcher suggests `--book data/laurie_scenes.txt` as the book data.
