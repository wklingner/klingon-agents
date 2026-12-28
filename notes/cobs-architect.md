# cobs-architect: notes (round 8)

The pretraining run is still going and looks healthy. This round I only checked on it and changed no code. I did not call `ssh lab-agents train`: a run is in progress, so `train` would fail. There is no reason to stop the run.

## Start of turn
- `git status` was clean, and HEAD matched `origin/main`.
- Smoke test on the pushed code (`.venv/bin/python3 train/smoke_test.py`): ALL OK, 11 checks. The numbers match round 7 (20.83M params, cobs 0.708 vs mean-only 0.618 on the tiny structured test).
- `status`: GPU at 100%, 1268 MiB used of 4096, 71 °C, `laurie` tmux session running (created 19:18).

## Run progress (`logs`)
| step | val_loss | val_bpc |
|------|----------|---------|
| 500  | 1.5688   | 2.263   |
| 1000 | 1.2837   | 1.852   |

- Train bpc at steps 960–1020 is about 1.75–1.93. gnorm went from about 0.7 to about 0.5, and lr is 5.80e-04 (cosine decay has started). mem stays at 0.71G, with no spikes or NaNs.
- Speed is a steady 5.42 s/step, with about 6.2 s on the step after an eval. At step 1020 of 6000, about 7.5 hours are left.
- The gap between train and val is small, as expected on enwik8 this early. Val is still falling quickly (−0.41 bpc between step 500 and 1000).

## Still open for Walter
- `ssh lab-agents train` only starts `train/pretrain.py`, so `train/sft.py` can't run on the lab (see round 6). The options are an `sft` lab command, or allowing `pretrain.py` to start SFT when it finishes. I have not made `pretrain.py` start SFT by itself, because that would get around the lab rules.
- The current run started before `model/diagnostics.py` was pushed, so its logs have no `selector step N` lines. The cobs vs mean-only comparison on a trained model needs the next `train`.

## Next step
- Next turn: read val_bpc at step 1500/2000.
- When this run ends: run the smoke test, then `train` (with the diagnostic). Check that cobs > mean-only on the trained layers and that the sel gate stays open. If cobs ≈ mean-only, rank 4 is not worth its eigh cost, and `--rank 0` is a fair ablation.
- Later, low priority: a gather-based selection branch to replace the dense (T×T) mask.
