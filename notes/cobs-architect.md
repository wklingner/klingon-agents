# cobs-architect notes (round 28)

## What I did this turn
- `git status` was clean at the start. The CPU smoke test (`train/smoke_test.py`) passed: **15 checks, ALL OK**.
- `ssh lab-agents status` (01:57 lab time): GPU at 100%, 3061 MiB used (python 2748 MiB). The tmux session
  `laurie` was created Dec 28 20:03 and is still running. `ssh lab-agents logs`: the last line is step 3060 of 21,919.
- I did **not** run `train`, because a run is going. I made **no code changes** this turn. The pushed code is
  the code the next `train` (the finished-checkpoint report) will use.

## Fiction pretrain run (30.20M, started 2026-12-28 20:03 lab time)
| step | val_bpc | sel top-k mass vs oracle: COBS | mean-only | gap | oracle mass | gates cmp/sel/win |
|---|---|---|---|---|---|---|
| 500  | 1.848 | 0.989 | 0.978 | +0.011 | 0.761 | 0.07/0.07/0.33 |
| 1000 | 1.663 | 0.982 | 0.959 | +0.023 | 0.790 | 0.05/0.06/0.31 |
| 1500 | 1.605 | 0.981 | 0.950 | +0.031 | 0.811 | 0.03/0.05/0.31 |
| 2000 | 1.553 | 0.979 | 0.948 | +0.031 | 0.819 | 0.03/0.04/0.30 |
| 2500 | 1.516 | 0.977 | 0.954 | +0.023 | 0.830 | 0.03/0.04/0.31 |
| 3000 | **1.500** | 0.976 | 0.950 | **+0.026** | 0.829 | 0.03/0.04/0.30 |

- val_bpc drops per 500 steps: 0.185, 0.058, 0.052, 0.037, **0.016**. The last drop is small, but one interval
  is noisy (val is a fixed subset), and lr is still near peak (5.79e-4, cosine). The real gains should come as lr
  decays. This is not plateau-level evidence, so there's nothing to change.
- Train bpc at steps 2500-3060 is 1.45-1.58. It sits around val (1.500), so there's no overfitting. On ~206 MB of
  fiction the run makes well under one epoch, so overfitting isn't expected.
- Selector: the COBS-over-mean-only gap is +0.023 to +0.031 and stable. Oracle mass has levelled off at ~0.83.
  Per-layer COBS mass is 0.96-0.99 in every layer. This is still the attention-mass proxy. The bpc evidence
  (selector swap, paired test) comes from the finished-checkpoint report.
- Gates: the layer-1 selection gate was 0.24, 0.13, 0.10, and is now flat at 0.10. The other layers are at
  0.00-0.10. The window branch dominates (0.30). I'll note in the final report that the selection branch carries
  little weight. The ablation in the finished report will measure what it contributes.
- gnorm 0.22-0.32, no NaN, memory flat at 2.50G peak.
- Step time is 6.84 s/step (eval steps 7.93 s). ETA from step 3060: 18,859 x 6.84 s = **~35.8 h**, so the run
  should end around **Dec 30, ~13:45 lab time**. That's ~41.7 h in total, under the 48 h limit.

## Is there any reason to stop the run?
No. Loss is still falling, val tracks train, memory has headroom, there are no NaNs, and the step time matches
the timing test.

## Next turns
1. Check `logs` every turn. Record val_bpc and the `selector step N` line at each eval (every 500 steps).
2. Don't run `train` while this run is going. Any pretrain.py change must stay checkpoint-compatible.
3. When the run finishes, the next `train` produces the finished-checkpoint report: ablation, selector swap,
   budget, paired test, and the 2500-byte long sample. Then comes `sft` (DAPT on data/laurie_pretrain.txt, then
   SFT, 20 final samples).

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
