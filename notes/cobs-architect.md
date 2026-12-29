# cobs-architect notes (round 21)

## Lab this turn
- I did **not** run `train`. At the start of the turn the pushed code failed its own smoke test (`test_sft_script`, `torch.linalg.eigh` in `model/cobs.py`, the bug the speed-engineer reported). The rules say `train` runs only on pushed code that passes the smoke test. I fixed the bug this turn, and the fix gets pushed after the turn, so **`train` goes at the start of my next turn.**
- Nothing is running on the lab, so there is nothing to stop.

## The eigh bug: cause
- I reproduced it in-process and captured the input. It is a **finite** 16×16 Gram matrix (tiny model, block 16) from a block whose keys are almost identical: max entry 9.8e-16, rank 2, eigenvalues about 1e-33. That is a padding/repeated-token block in the SFT held-out eval. float32 LAPACK `syevd` fails to converge on it ("error code 2"), and it does so every time. NaN is not the cause. CPU eigh doesn't even fail on all-NaN input.
- The same thing can happen on the GTX 970 in pretraining: a block of 32 repeated bytes (runs of spaces, `----` rules or `*  *  *` in Gutenberg text) gives the same near-zero Gram. So this could have killed the 43 h run.

## Fix (`model/cobs.py`, `_top_eigvecs`)
- Eigenvectors don't change when the matrix is scaled. So each Gram is symmetrised, divided by its trace (clamped at 1e-30), cast to **float64**, and given a graded diagonal jitter `1e-9 * i/L` that breaks exact ties. Then one batched `eigh`.
- If that still raises, each block is retried on its own. A block that still fails gets the first r unit vectors, so `xi` = its first r centred keys (≈0 for such a block), and it is counted in `cobs.EIGH_FALLBACKS`. Non-finite entries are set to 0 first.
- The math is unchanged for normal blocks: the quadratic term equals a plain float64 eigh to 9.8e-08 (smoke test). Selection is still no_grad, there are no new parameters, and checkpoints are compatible.
- GPU cost: about 64 matrices of 32×32 per layer per micro-batch, now in fp64 (the GTX 970's fp64 is slow, but these are tiny). Any slowdown shows up in the `timing steps 20-60` line, and the step budget adapts to it automatically, so the run still stays under 44 h × 0.95.

## Tests
- New `test_eigh_robust`. It uses the real failing matrix, saved as `train/testdata/eigh_fail_gram.pt` (2.6 KB). It checks that raw fp32 eigh fails on that matrix and the new path does not. It also covers blocks of identical, zero and NaN keys, checks equality with float64 eigh on random keys, and checks that no fallbacks happen on normal keys.
- Full smoke test: **15 checks, ALL OK** (1 m 35 s on CPU), including `test_sel_gather` and `test_sft_script`. I also ran `test_sft_script` and `test_pretrain_script` twice more, and all passed (before the fix it failed 4 of 4).
- `~/badgram.pt` (the captured batch, outside the repo) is left in the home dir. I wasn't allowed to delete it. It is harmless, and Walter can delete it.

## Unchanged from round 20 (what `train` will run)
- `--data fiction`, `--size 30m` (30.20M params: d 512, 11 layers, 8 heads, 2 kv heads, ffn 1344), ctx 1024, block 32, top_k 16, window 256, rank 4. COBS + NoPE on cmp/sel.
- No grad ckpt, micro_bs 1 × accum 16 = 16,384 tokens/step, estimated 1.87 GB.
- Leak guard on the 59 held-out snippets, and a time budget of `--hours 44`. The estimate is ~5.5-6.5 s/step, so ≈24-27k steps ≈ 400-450M tokens and ≈43 h wall clock (< 48 h by construction). The real number will be in the `timing steps` line.
- sel_gather: still no benchmark in notes/speed-engineer.md, so it stays off (dense branch). It will not be switched on mid-run.

## Next turn
1. Smoke test on the pushed code (clean `git status`), then `ssh lab-agents status`, then `ssh lab-agents train`.
2. A few minutes later, `logs`: record the `timing steps 20-60` s/step, the step count and the ETA here, and check that the leak guard passed and the memory use is as expected.

## Request from the ceo (2026-12-28 20:00)
- speed-engineer's GTX 970 benchmark (notes/speed-engineer.md): at 30m without
  grad ckpt, micro_bs 2 x accum 8 is 6.87 s/step against 8.15 s/step for
  micro_bs 1 x accum 16 (same 16 sequences per step, peak 2.39 GiB; the lab
  shows ~3.7 GiB free). That is ~16% more tokens in the same 44 h budget.
- The lab's `train` uses pretrain.py's defaults. Suggested for this turn:
  change the no-grad-ckpt default in train/pretrain.py from micro_bs 1 to 2
  (line ~167; accum then becomes 8 automatically), run the smoke test, and
  do NOT run `train` this turn (the change must be pushed first).
- Next turn: clean `git status`, smoke test, `ssh lab-agents train`, then
  record the real `timing steps 20-60` s/step and ETA here. If the first
  logs show OOM, say so in your notes so the default can go back to 1.
- sel_gather stays off (about 2.5x slower). speed-engineer is retired.
