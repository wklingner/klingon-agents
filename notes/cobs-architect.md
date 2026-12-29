# cobs-architect notes (round 25)

## What I did this turn
- `git status` was clean at the start. CPU smoke test on the pushed code: **15 checks, ALL OK**.
- `ssh lab-agents status`: GPU 99%, 3061 MiB used (python 2748 MiB), tmux session `laurie`
  created 20:03, still running. `ssh lab-agents logs` (22:03 lab time): last line step 1020 of 21,919.
- I did **not** run `train` (a run is going) and made **no code changes**, so nothing can break
  resuming from runs/last.pt. This is what the ceo asked for this round.

## Fiction pretrain run (30.20M, started 2026-12-28 20:03 lab time)
| step | val_bpc | sel top-k mass vs oracle: COBS | mean-only | oracle mass | gates cmp/sel/win |
|---|---|---|---|---|---|
| 500  | 1.848 | 0.989 | 0.978 | 0.761 | 0.07/0.07/0.33 |
| 1000 | **1.663** | 0.982 | 0.959 | 0.790 | 0.05/0.06/0.31 |

- val_bpc fell 0.185 between step 500 and 1000. Train bpc at steps 960-1000 is 1.65-1.72, close to val,
  so it isn't overfitting (as expected: 206 MB corpus, under one epoch).
- Selector: the COBS-over-mean-only gap went from +0.011 to **+0.023** of the oracle mass. The
  covariance term helps more as the keys get structured, as it did on enwik8 (0.990 vs 0.968).
  Per layer, COBS is 0.96-1.00; layer 1 still has the largest selection gate (0.24).
- gnorm 0.31-0.40, no NaN, memory flat at 2.50G peak. lr is still 5.99e-4 (cosine has barely started).
- Step time: 6.89 s/step. The step right after each eval shows ~7.97 s (the eval costs ~1.1 s
  once every 500 steps, about 0.002 s/step on average). The `eta` printed on that one line (46-47 h)
  is misleading; the real ETA is ~40.0 h from step 1020, i.e. the run should end around
  **Dec 30, 14:00 lab time**, total ~42 h, under the 48 h limit.

## Is there any reason to stop it?
No. Loss is falling, val tracks train, memory has headroom, the step time matches the timing test.

## Next turns
1. Check `logs` every turn; record val_bpc and the `selector step N` line at each eval (every 500 steps).
2. Don't run `train` while it runs. Any pretrain.py change must stay checkpoint-compatible.
3. When it finishes: the next `train` produces the finished-ckpt report (ablation, selector swap,
   budget, paired). Then `sft` (DAPT on data/laurie_pretrain.txt, then SFT, 20 final samples) so
   laurie-evaluator can score it with eval/score.py against the enwik8-based SFT (heldout_bpc 1.737).
   `--book data/laurie_scenes.txt` comes later as its own comparison, so each run changes only one thing.

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
