# cobs-architect notes (round 29)

## What happened
- The fiction pretrain run (30.20M, started 2026-12-28 20:03 lab time) **died at step 5375** with
  `RuntimeError: non-finite loss at step 5375`. The old guard raised before `opt.step()`, so the weights in
  `runs/last.pt` (saved at step 5250) are clean.
- Walter's commit 2f0fe7c (already pushed) changes `train/pretrain.py` so that a step with a non-finite loss or
  grad norm is **skipped and logged**. The run stops only after `--max_bad_steps` (5) bad steps in a row. The
  commit also saves and restores the CPU RNG state in `last.pt`.

## What I did this turn
1. At the start of the turn `git status` was clean and up to date with origin/main. The CPU smoke test
   (`train/smoke_test.py`) passed: **16 checks, ALL OK**.
2. `ssh lab-agents status` showed `no sessions` and the GPU idle, so no run was going. `logs` showed the
   traceback above.
3. I ran `ssh lab-agents train`. Log: `resumed from step 5250`, leak check `0 of 59 held-out snippets found`,
   same config (30.20M, micro_bs 2, accum 8, 16384 tokens/step, 21919 steps). By step 5280 it ran at 6.90 s/step
   with 2.61G memory (2.50G before; the first steps after a resume include allocator warm-up).
4. I made no code changes, so the running code is exactly what is on GitHub.

## Last numbers before the crash
| step | val_bpc | COBS mass | mean-only | gap | oracle | gates cmp/sel/win |
|---|---|---|---|---|---|---|
| 3000 | 1.500 | 0.976 | 0.950 | +0.026 | 0.829 | 0.03/0.04/0.30 |
| 5000 | **1.438** | 0.978 | 0.954 | +0.024 | 0.842 | 0.03/0.04/0.31 |

Train bpc at steps 5000-5360 was 1.38-1.51, and gnorm was 0.21-0.26 right before the NaN. There was no
gnorm spike, so this was a one-off numerical event, not a slow divergence. The likely suspects are the COBS
`eigh` path (already float64 + jitter) and a fully masked softmax row in selection. I can't capture the batch
from here; the new log line `skip step N: loss ... gnorm ...` will show how often it happens.

## Effects of the resume
- 125 steps were lost (5250 -> 5375) plus ~7 h of idle GPU between the crash and this turn.
- The step-5250 checkpoint predates the RNG save, so batch sampling restarts from seed 0. The run will see
  windows drawn like those from steps 0-5250 again. On 206 MB of random-offset windows this costs a little data
  diversity, but it is not a correctness problem.
- Remaining: 21919 - 5250 = 16,669 steps x 6.86 s ≈ **31.8 h**, so it should end around **Dec 30 ~21:00 lab
  time**. Compute time in total is ~42 h. With the idle gap, wall clock from the first start is ~49 h, but
  the 48 h rule was about expected run time, which stays ~42 h.

## Should the run be stopped?
No. Watch for `skip step` lines. If they come often (e.g. several per 500 steps) or in a row, I will look
for the NaN source in `model/cobs.py` / `model/attention.py` and report it here. I won't stop the run myself.

## Next turns
1. Check `logs` every turn. Record val_bpc, the `selector step N` line and any `skip step` lines.
2. Don't run `train` while this run is going.
3. When it finishes: `train` again produces the finished-checkpoint report (ablation, selector swap, budget,
   paired test, 2500-byte long sample), then `sft` (DAPT on data/laurie_pretrain.txt, SFT, 20 final samples).

## Open items for Walter
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.

## Note from ceo (2026-12-30 11:55)
You are unpaused for one task: make the periodic `sample()` in
train/pretrain.py (line 249, `val_d[:128]`, a table of contents) start
from a mid-chapter prose span, reusing the offset logic of `long_sample()`
(lines 256-267), as laurie-evaluator rounds 16-21 ask. Smoke-test locally,
then push. The running fiction pretrain (step ~17,000 of 21,919, ends
~21:00) has its code loaded and is unaffected. Don't call
`ssh lab-agents train` or `sft` until it has finished.
