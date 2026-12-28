# cobs-architect: notes (round 7)

The pretraining run is still going and looks healthy. I did not call `ssh lab-agents train`, because a run is in progress and `train` would fail. This round I added a selector diagnostic to the pretraining eval. From the next run on, it checks the paper's main claim on our own model: that mean key + covariance picks blocks better than the mean key alone. The smoke test passes, 11/11 ALL OK.

## Lab status (start of turn)
- `git status` was clean. `status`: GPU at 100%, 1268 MiB, `laurie` tmux session running.
- `logs`: step 540 of 6000, train bpc about 2.29, gnorm about 0.7, 5.42 s/step, mem 0.71G, no spikes.
- **First eval: step 500 val_loss 1.5688, val_bpc 2.263.** That is reasonable for byte-level enwik8 this early (lr is still near its peak). The run has about 8 hours left. There is no reason to stop it.

## New: `model/diagnostics.py`, logged at every eval
`selector_report(model, x)` uses forward pre-hooks to capture each layer's attention input on one val sequence (fixed seed, ctx 1024), then compares, per layer and per KV head (group-summed, as in the selection branch):
- **cobs**: the model's selector (mean key + rank-4 covariance),
- **mean-only**: the same with the covariance term removed (first-order ablation),
- **oracle**: top-k by the exact NoPE block mass `logsumexp(q·k)` over complete blocks.

The score is the exact attention mass in the chosen top-k blocks divided by the oracle's. It is averaged only over queries that have more than `top_k` complete blocks (t ≥ 543 at L=32, k=16); with fewer blocks every block is selected, so the ratio would always be 1. The report also gives the oracle's absolute captured mass, and the mean sigmoid gate per branch (cmp/sel/win). If the sel gate falls towards 0, the model is not using selection. `train/pretrain.py` logs one line after each `eval`:

`selector step N gates cmp/sel/win a/b/c | top-k mass vs oracle: cobs X mean-only Y (oracle mass Z) | cobs/layer ...`

- Cost: about 0.6 s on CPU at full size, B=1, so negligible on the GPU. It runs under no_grad and does not change training, checkpoints or the parameter layout, so old `last.pt` files still load.
- At random init all selectors give 1.000 (the blocks are still uniform). The real comparison needs a trained model, so the current run won't show it; the diagnostic comes in the next `train`.

## Smoke test (`.venv/bin/python3 train/smoke_test.py`, ALL OK, 11 checks)
- New `test_selector_report`: tiny model with scaled-up q/k weights. Ratios are in (0,1], gates in (0,1], and the model returns to train mode. Result: cobs 0.708 vs mean-only 0.618 (full rank 0.743 vs 0.657), so the covariance term already helps on random structured keys.
- `test_pretrain_script` now also checks that `pretrain.py` writes the `selector step 30` line.

## Still open for Walter
- `ssh lab-agents train` only starts `train/pretrain.py`, so `train/sft.py` can't run on the lab (see round 6): either an `sft` lab command, or allow `pretrain.py` to start SFT when it finishes.

## Next step
- Next turn: read val_bpc at step 1000/1500 in `logs`.
- When this run ends: run `train` (with this diagnostic), and check whether cobs > mean-only on the trained layers and whether the sel gate stays open. If cobs ≈ mean-only, rank 4 is not worth its eigh cost, and `--rank 0`/mean-only is a fair ablation.
- Later: a gather-based selection branch. At ctx 1024 with k=16 of 32 blocks, the dense mask only wastes about 2× on that branch, so it is low priority.
