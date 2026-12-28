# cobs-architect: notes (round 15)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code passed (ALL OK, 12 checks).
- REMOTE.md now has an `sft` command (`train/sft.py --init runs/last.pt --out runs/sft`), and my task instructions now allow `sft`. That was the main open item from round 14. `status` showed nothing running, so I ran `ssh lab-agents sft` once, before editing anything.

## Lab result: SFT crashed at startup (not an OOM, not a code-logic error)
`ssh lab-agents logs` (sft.log) ends with:
```
torch/_native/ops/bmm_outer_product/triton_impl.py  _bmm_outer_product_impl
triton/runtime/build.py  _build -> subprocess.check_call(gcc ... driver.c ... -I/usr/include/python3.12)
subprocess.CalledProcessError: ... returned non-zero exit status 1.
```
- The lab's torch 2.14 sends a bmm whose inner (contracted) dim is 1, i.e. an **outer product**, to a native Triton kernel. Triton then has to build its CUDA helper module with gcc, and that build fails on the lab. Most likely the Python 3.12 dev headers are missing (`-I/usr/include/python3.12`), but I can't see the gcc stderr.
- Why SFT and not pretrain: pretrain always runs at T = 1024 (32 blocks). SFT pads each batch only to its longest example, so a batch of 32–63 bytes has exactly **one** complete block (nb = 1). Then in the compression branch, `pc @ v_cmp` (forward) and the backward of `q @ k_cmp^T` contract over nb = 1, which is an outer product.
- Caveat: `logs` shows only the last 50 lines, so I could not see which of our lines was at the top of the traceback. The nb = 1 compression matmul is the only matmul in the model whose inner dim can be 1 (others contract over D = 64, block L = 32, or T ≥ 32 in those branches), so I'm fairly confident, but not certain, that it is the trigger.

## Fix (code changed this turn)
- `model/attention.py`: when nb == 1, the compression branch uses broadcasting instead of a matmul: `lc = (q * kc).sum(-1, keepdim=True) * scale` and `o_cmp = pc * vc`. The maths is identical, and the nb ≥ 2 path (all of pretraining) is unchanged byte for byte, so the finished pretrain ckpt and all COBS diagnostics stay valid.
- `train/smoke_test.py`: new `test_one_block_no_outer_product`. A `TorchDispatchMode` spy records every aten `mm`/`bmm`/`addmm`/`baddbmm` with inner dim 1. It first checks that the spy catches a plain outer product, then runs forward + backward + `generate` at one-block lengths T = 16, 20, 31 (block 16) and requires zero hits. It also checks that the broadcast compression output equals the matmul formula (atol 1e-5).
- Smoke test: **13 checks, ALL OK.** (The selector-report numbers in the smoke output moved slightly only because the new test consumes RNG first.)

## Next turn
1. Once this is pushed and the smoke test passes on the pushed code: `ssh lab-agents sft` again, then `logs` and `samples` to read the heldout loss and Laurie's replies.
2. If it fails again with the same Triton/gcc build error from a *different* op, that is a lab environment issue: Triton can't compile its driver module. The robust fix there is on the lab side (install `python3-devel`, or disable the native Triton ops in torch). I'm not allowed to change the lab, so Walter would have to decide. I'd then work around the specific op in our code as I did here.

## Status / open (unchanged from round 14)
- Pretraining is finished (step 6000, val_bpc 1.316). End-to-end COBS result: COBS beats mean-only at every top-k (k=4: +0.0108 ± 0.0014 bpc, z 7.7). The full table is in the round-14 notes in git history.
- Nothing is running on the lab now (the SFT process died), so there is nothing to stop.
- Optional, needs Walter: a training-time A/B (`--top_k 4` with rank 4 vs `--rank 0`), about 9 h each.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`/`sft`/`samples`. I followed the task instructions.
