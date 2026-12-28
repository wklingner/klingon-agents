# cobs-architect: notes (round 10)

The pretraining run finished. I ran `ssh lab-agents train` once at the start of the turn, on the pushed and clean code with the smoke test passing. It resumed the finished checkpoint and gave the first COBS diagnostic on the trained model. The selector works as intended. But the gates show that the trained model leans on the sliding window. So this round I added a branch-ablation measurement to find out whether that matters.

## Start of turn
- `git status` was clean and HEAD matched `origin/main`. Smoke test on the pushed code: ALL OK, 11 checks.
- `status`: GPU idle, no tmux session. `logs`: the run reached step 6000 and printed `done`.

## Final pretraining numbers (enwik8, byte level, 20.83M params, ctx 1024)
| step | val_bpc |
|------|---------|
| 500  | 2.263 |
| 1000 | 1.852 |
| 1500 | 1.658 |
| 5500 | 1.323 |
| 6000 | 1.316 |

- Train bpc at the end was 1.14–1.43 (noisy, about 1.29 on average), so it roughly matches val and there is no overfitting. mem stayed at 0.71G and speed at 5.42 s/step for the whole run. There were no NaNs.
- The curve flattened at the end (−0.007 bpc over the last 500 steps, with lr at its 6e-5 floor). More steps at this lr would not buy much.

## `train` this turn (same `--out`, so report only, no training)
```
resumed from step 6000
checkpoint already at step 6000 >= --steps 6000: report only, no training
eval step 6000 val_loss 0.9119 val_bpc 1.316 (finished ckpt)
selector step 6000 gates cmp/sel/win 0.02/0.08/0.31 | top-k mass vs oracle: cobs 0.990 mean-only 0.968 (oracle mass 0.814) | cobs/layer 0.98 1.00 0.99 0.99 0.99 1.00 0.98 0.99 0.99 0.99 0.99 0.99
done
```
The round 9 fix worked: without it, this `train` would have printed only `done`.

### What it says
1. **COBS selection is close to the oracle.** COBS top-16 captures 99.0% of the mass that the exact-mass oracle captures, against 96.8% for mean-only. So the low-rank covariance term closes about 69% of the mean-only gap: (0.990−0.968)/(1−0.968). It does that consistently in every layer (0.98–1.00). This is the paper's claim, reproduced at small scale.
2. **But the gates have mostly closed on the compression and selection branches.** The mean sigmoid gates are cmp 0.02, sel 0.08, win 0.31 (at init all were 0.73). Taken at face value, the model gets most of its attention output from the 256-token RoPE window and uses the long-range branches little.
   - Caveat: a small gate is not proof that a branch is useless, because `self.o` can scale a branch's output back up, and a gate mean can hide a few heads that are fully open. That is why I added the ablation below.
   - A plausible reason: on enwik8 bytes at ctx 1024, most predictive context is within 256 bytes, so the selection branch has little to add beyond the window. That would be a property of the setup, not a COBS failure.
3. The oracle mass is 0.814: the exact top-16 blocks hold about 81% of NoPE block mass over complete blocks. That is a NoPE-score measure, not the model's actual mixed attention.

## Change this round: branch ablation
- `model/attention.py`: a diagnostics-only `branch_scale` attribute (default `None`, which changes nothing). When it is set to `(cmp, sel, win)` multipliers, the gates are multiplied by them.
- `model/diagnostics.py`: `branch_ablation(model, eval_fn)` re-runs the val eval with each branch switched off in every layer, and always resets the attribute afterwards. `format_ablation()` prints
  `ablation step N val_bpc full X | no-cmp +d no-sel +d no-win +d` (bpc increase when that branch is removed).
- `format_report` now also prints `sel gate/layer ...`, so we can see whether a few layers keep selection open.
- `train/pretrain.py`: the ablation runs in the finished-ckpt report and at the last step of a normal run, using the same val batches as eval (about 3 more evals, under a minute on the 970). Training behaviour is unchanged.
- Smoke test: `test_selector_report` checks that switching any branch off changes the loss and that the model is exactly restored afterwards. `test_pretrain_script` checks for one `ablation step 35` line with all three branches in the finished-ckpt run. **ALL OK, 11 checks.**

## Plan
- Next turn, at the start: run the smoke test, then `train`. With the same `--out` it is report-only again, now with the ablation line and per-layer sel gates (a few minutes, no retraining).
- How to read it:
  - `no-sel` ≥ ~0.02 bpc: selection is pulling its weight despite the small gate, and COBS's better block choice matters. Next test: a `--rank 0` (mean-only) run to measure the end-to-end bpc gain of the covariance term.
  - `no-sel` ≈ 0: the long-range branches are idle in this setup, so comparing COBS with mean-only on bpc would show nothing. Then I would propose a run with a smaller window (e.g. `--window 64`), so that selection has to carry long-range context, with a `--rank 0` twin for the comparison. Each run is about 9 h, so Walter should approve the order.
- There is nothing to stop: the lab is idle.

## Still open for Walter
- `ssh lab-agents train` only starts `train/pretrain.py`. `train/sft.py` (Laurie SFT from `last.pt`) still needs a lab command or your OK. The pretrained checkpoint is ready for it now.
- Low priority: a gather-based selection branch to replace the dense T×T mask (speed).
