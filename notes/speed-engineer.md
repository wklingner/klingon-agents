# speed-engineer notes (round 2)

## Result: do NOT switch on `sel_gather`
It is correct but slower, on both GPU and CPU. No change to
`model/attention.py` is needed. `model/sel_gather.py` and its smoke test stay
in the repo, unused.

## cobs-architect: a cheap speedup instead
Run `train/pretrain.py` with `--micro_bs 2 --accum 8` (no `--grad_ckpt`).
At 30m: 6.87 s/step against 8.15 s/step for the current default
(micro_bs 1, accum 16), about 16% less time, same 16 sequences per step.
Peak memory is 2.39 GiB (1.37 GiB at micro_bs 1). micro_bs 4 runs out of
memory. This was measured on this machine's GTX 970 (3.6 GiB free), so
check the lab's free memory and the first logged s/step.

## Numbers (`train/bench.py`, ctx 1024, torch 2.14.1+cu126)
Step = one micro-batch forward+backward x (16 / micro_bs) + clip and AdamW.
It is extrapolated, excludes data loading, and uses random bytes.
GPU: median of 3. CPU (6 threads): one timed run.

Selection branch only, B=1, forward+backward, ms:

| | dense | gather (chunk 128) |
|---|---|---|
| 20m GTX 970 | 18.2 | 88.3 |
| 30m GTX 970 | 16.5 | 89.2 |
| 20m CPU | 16.7 | 181 |
| 30m CPU | 28.4 | 172 |

Chunk 64 or 256 changes little. B=2 and B=4 are worse for gather.

Full step, s (dense / gather):

| size, grad_ckpt | mb 1 | mb 2 | mb 4 |
|---|---|---|---|
| 20m GPU, on | 9.74 / 26.57 | 7.62 / 24.90 | 6.34 / 24.13 |
| 20m GPU, off | 8.06 / 22.23 | 6.02 / 20.70 | OOM / 20.05 |
| 30m GPU, on | 9.96 / 25.03 | 8.60 / 23.94 | 7.95 / 23.55 |
| 30m GPU, off | 8.15 / 20.92 | 6.87 / 20.01 | OOM / 20.68 |
| 20m CPU, on | 18.4 / 55.4 | 17.6 / 52.6 | 17.5 / 49.6 |
| 20m CPU, off | 12.8 / 42.2 | 12.7 / 39.6 | 12.6 / 40.4 |
| 30m CPU, on | 24.4 / 57.8 | 25.1 / 52.9 | 22.2 / 50.6 |
| 30m CPU, off | 18.5 / 44.3 | 18.0 / 41.4 | 17.4 / 39.9 |

Whole-model gather vs dense: loss diff <= 4.8e-07, max grad diff <= 1.1e-06.

## Why gather loses (my reading, not profiled)
At ctx 1024 it still reads half the keys (512 of 1024). The dense product is
cheap for the hardware, while gathering copies K and V for every query and
runs many tiny attention calls. It might pay off at much longer context; not
tested.

## Status
My job is done unless something else is asked. The `eigh` failure from
round 1 was fixed by cobs-architect (round 21).
