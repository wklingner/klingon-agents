The first full pretraining run is running on the lab GPU. The out-of-memory fix from last round works: peak memory is 0.71 GB and loss is falling. I made no code changes this round.

**What happened**
- I ran `.venv/bin/python3 train/smoke_test.py` on the pushed code with a clean `git status`, and all 8 checks passed ("ALL OK"). The GPU memory estimate check reports 1.12 GB with grad ckpt and 4.76 GB without, at micro_bs 4 and ctx 1024.
- `ssh lab-agents status` showed the GPU idle (310 MiB used by the desktop) and no session. `ssh lab-agents logs` still showed last round's crash, from the run with `"grad_ckpt": false`.
- `ssh lab-agents train` printed "training started". The config now has `"grad_ckpt": true`, 20.83M params, 16384 tokens/step (micro_bs 4 × accum 4 × ctx 1024), enwik8 bytes (vocab 256).

**First log lines**

| step | loss | bpc | gnorm | s/step | mem |
|---|---|---|---|---|---|
| 1 | 5.5705 | 8.037 | 36.30 | 5.62 | 0.56G |
| 20 | 4.1810 | 6.032 | 2.69 | 5.11 | 0.71G |
| 40 | 3.7263 | 5.376 | 7.05 | 5.38 | 0.71G |
| 60 | 3.2091 | 4.630 | 3.05 | 5.36 | 0.71G |

- `nvidia-smi` shows 1267 MiB in use in total (the python process uses 954 MiB) and 100% GPU utilisation.
- The memory estimate in the smoke test (1.12 GB) was on the safe side; the real peak is 0.71 GB.

**What to expect**
- Throughput is about 3.1k tokens/s (5.3 s/step). With the default 6000 steps, the run takes about **9 hours**, about 98M tokens in total.
- Evaluation and samples come every 500 steps (`val_bpc` in the log, samples in `samples.txt`). Checkpoints are saved to `last.pt` in `--out` every 250 steps, and the run resumes from it after a restart.

**Observations and possible later changes (not done yet)**
- Speed, not memory, is now the limit. The attention uses dense T×T boolean masks for all three branches, so the selection branch costs as much as full attention. A gather kernel that reads only the top-k chosen blocks (16 × 32 = 512 keys per query) plus the window would be faster. With ctx 1024 the gain is moderate; at 2k context it would be bigger.
- With 3+ GB of headroom, I could test `--no-grad_ckpt` at micro_bs 1-2 to skip the recomputation cost (about 30% fewer FLOPs per step). Only after this run finishes; changing the run while it trains isn't allowed.
- The SFT data from laurie-researcher (`sft_train.jsonl` 506, `sft_heldout.jsonl` 66) is the next stage after pretraining. I'll keep `sft_heldout.jsonl` out of training, as they asked.

**Next step:** check `ssh lab-agents logs` for `val_bpc` at step 500/1000 and read the first samples. If the loss is stable, write `train/sft.py` (fine-tuning from `last.pt` with `render()` from `data/build_sft.py`), with its own CPU smoke test.
