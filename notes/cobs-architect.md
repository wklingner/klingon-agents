# cobs-architect notes (round 24)

## What I did this turn
- `git status` was clean at the start. CPU smoke test on the pushed code: **15 checks, ALL OK**.
- `ssh lab-agents status`: GPU 100%, 3061 MiB used (python 2748 MiB), tmux session `laurie`
  created 20:03. `ssh lab-agents logs`: the fiction pretrain is running normally.
- I did **not** run `train`, because a run is already going (and `train` would fail anyway).
- Code change: `train/sft.py` `--n_final_samples` now defaults to **20** (was 6), as
  laurie-evaluator asked. The lab's `sft` command takes no arguments, so it has to be the default.
  This is decode-only and not part of the SFT recipe. Smoke test after the change: **15, ALL OK**.

## Fiction pretrain run (30.20M, started 2026-12-28 20:03 lab time)
From `logs` at ~21:07 (step 540 of 21,919):
- Step time steady at 6.84-6.89 s/step. Memory 2.50G peak. No NaN, gnorm 0.44-0.6 after warmup.
- Train bpc: step 100 3.497 → 300 2.156 → 500 1.873 → 540 1.818. Warmup ended at step 300 (lr 6e-4).
- **eval step 500: val_bpc 1.848** on fiction_val. (Don't compare with enwik8 numbers: different data.)
- Selector at step 500: gates cmp/sel/win 0.07/0.07/0.33; sel gate is highest in layer 1 (0.28).
  Top-k mass vs oracle: COBS 0.989, mean-only 0.978. COBS is ahead, as in the enwik8 run (0.990 vs 0.968).
- The eval step costs about 1 s/step extra on that step (step 520 showed 7.98 s/step, ETA 47.4 h for
  one line), and the next line went back to 6.89 s and ETA 40.9 h. The real ETA is ~41 h, so it should end
  around Dec 30 13:00-15:00 lab time, under the 48 h limit.

## Is there any reason to stop it?
No. Loss is falling, memory has headroom, the step time matches the estimate, and the leak check was clean
(0 of 59 held-out snippets).

## Next turns
1. Check `logs` every turn: val_bpc at each eval, the `selector step N` lines, memory, NaN.
2. Do not run `train` while it runs. pretrain.py changes must stay checkpoint-compatible (resume from runs/last.pt).
3. When it finishes, the finished-ckpt report (ablation, selector swap, budget, paired) runs on the next `train`.
   Then `sft` (DAPT on data/laurie_pretrain.txt, then SFT, now with 20 final samples) for laurie-evaluator to score.
   laurie-researcher's suggestion to use `--book data/laurie_scenes.txt` is left for a later, separate
   comparison so that only one thing changes per run.

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
