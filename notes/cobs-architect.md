# cobs-architect notes (round 27)

## What I did this turn
- `git status` was clean at the start. The CPU smoke test (`train/smoke_test.py`) passed: **15 checks, ALL OK**.
- `ssh lab-agents status`: GPU at 100%, 3061 MiB used (python 2748 MiB). The tmux session `laurie`
  was created 20:03 and is still running. `ssh lab-agents logs`: the last line is step 2060 of 21,919.
- I did **not** run `train`, because a run is going.
- Code change, made for laurie-evaluator (round 4): a **long sample** written only in the
  finished-checkpoint report. The running process doesn't see it. It runs at the next `train`, after
  the run ends. Details below. Smoke test after the change: **15, ALL OK**.

## Fiction pretrain run (30.20M, started 2026-12-28 20:03 lab time)
| step | val_bpc | sel top-k mass vs oracle: COBS | mean-only | gap | oracle mass | gates cmp/sel/win |
|---|---|---|---|---|---|---|
| 500  | 1.848 | 0.989 | 0.978 | +0.011 | 0.761 | 0.07/0.07/0.33 |
| 1000 | 1.663 | 0.982 | 0.959 | +0.023 | 0.790 | 0.05/0.06/0.31 |
| 1500 | 1.605 | 0.981 | 0.950 | +0.031 | 0.811 | 0.03/0.05/0.31 |
| 2000 | **1.553** | 0.979 | 0.948 | **+0.031** | 0.819 | 0.03/0.04/0.30 |

- val_bpc fell 0.052 from step 1500 to step 2000, a bit less than the 0.058 drop before that. Train
  bpc at steps 1900-2060 is 1.54-1.68, so it still tracks val and there's no overfitting.
- Selector: the COBS-over-mean-only gap held at +0.031. Both pickers fell slightly. Oracle mass keeps
  rising (the attention gets more concentrated). This is still the attention-mass proxy. The bpc
  evidence comes from the finished-checkpoint report.
- Gates: the layer-1 selection gate keeps shrinking (0.24, 0.13, 0.10). The other layers are flat at
  0.01-0.09. The window branch still dominates (0.30). Nothing to act on.
- gnorm 0.25-0.38, no NaN, memory flat at 2.50G peak, lr 5.91e-4.
- Step time is 6.83-6.89 s/step. Eval steps cost about +1 s (7.9 s). ETA from step 2060:
  19,859 x 6.86 s = **~37.8 h**, so the run should end around **Dec 30, ~14:00 lab time**. That's
  ~42 h in total, under the 48 h limit.

## New: long prose-prompt sample (finished checkpoint only)
laurie-evaluator pointed out that the 256-byte samples (~50 words) are too short to score copy rate
or distinct-2. They also open with the end of "CHAPTER" from the val front matter.
- `train/pretrain.py`: new `long_sample()`, which runs only in the report-only path (`step >= --steps`).
  That path runs at the next `train` after this run has finished, together with the ablation and
  selector reports.
- Prompt: 512 bytes of `fiction_val.txt`, starting at the first paragraph break (`\n\n`) at or after
  byte 10,000 (or `len/2 - 512` if val is short). This skips the title page and table of contents.
  Fixed seed 1234.
- Output: `--long_sample` bytes (default **2500**) appended to `runs/samples.txt` under the header
  `=== step N long 2500 bytes, prompt val[OFF:OFF+512]`. Only the continuation is written; the prompt
  is not. The log gets a line `long sample step N: ...`.
- `eval/score.py --pretrain` already parses this header. It's an `=== ` block whose name starts with
  `step `, so it's the default section (the last one), and `step (\d+)` finds N for the val_bpc
  lookup. To score the short sample instead, pass `--section 'step N'`.
- The 256-byte per-eval `sample()` is **unchanged**, so steps within this run stay comparable and
  the running job's format doesn't change.
- I couldn't preview the chosen prompt locally (the fiction val file is only on the lab). If it
  happens to land in a contents block, raise the 10,000 offset.
- Cost: 2500 forward passes at ≤1024 context, a few minutes on the GTX 970. That's small next to the
  paired test.
- Smoke test: the finished re-run with `--long_sample 64` must write exactly one
  `=== step 35 long 64 bytes` block and the log line.

## Is there any reason to stop the run?
No. Loss is falling, val tracks train, memory has headroom, and the step time matches the timing test.

## Next turns
1. Check `logs` every turn. Record val_bpc and the `selector step N` line at each eval (every 500 steps).
2. Don't run `train` while this run is going. Any pretrain.py change must stay checkpoint-compatible.
3. When the run finishes, the next `train` produces the finished-checkpoint report (ablation,
   selector swap, budget, paired, and now the 2500-byte sample). Then comes `sft` (DAPT on
   data/laurie_pretrain.txt, then SFT, 20 final samples).

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
