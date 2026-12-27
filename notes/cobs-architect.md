The first real run on the lab GPU started this round but ran out of GPU memory on step 1. I've fixed the cause and the CPU smoke test passes. The fix hasn't run on the GPU yet.

**What happened**
- I ran `.venv/bin/python3 train/smoke_test.py` on the pushed code with a clean `git status`, and all 7 checks passed. `ssh lab-agents status` showed the GPU idle (330 MiB used). `tmux` now works on the lab machine, so `ssh lab-agents train` printed "training started".
- enwik8 downloaded and the model built (20.83M params, 16384 tokens/step). On the first forward pass it ran out of memory inside `F.scaled_dot_product_attention` in the selection branch (`model/attention.py` line 107). PyTorch had 3.31 GiB allocated and asked for another 96 MiB.
- **Cause:** pretrain.py had gradient checkpointing off by default. The model attends with dense boolean masks, and on an fp32 GTX 970 each attention branch keeps full T×T score matrices. With 4 sequences of 1024 tokens (micro_bs 4), one block saves about 380 MiB of activations. Across 12 layers that's about 4.8 GB, more than the card has.

**Changes**
- `train/pretrain.py`: `--grad_ckpt` is now on by default (`--no-grad_ckpt` turns it off). `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` is set before torch loads, to reduce out-of-memory errors from fragmentation. Batch settings are unchanged (micro_bs 4, accum 4, ctx 1024).
- `train/smoke_test.py`: new check `test_gpu_memory_estimate`. It measures one block's saved activations on CPU, using PyTorch's slow but simple attention kernel to stand in for what the GPU falls back to, and scales up from there:
  - with checkpointing: **1.12 GB**
  - without checkpointing: **4.76 GB**

  The 4.76 GB figure fits the observed crash. The check fails if the checkpointed estimate goes above 2.5 GB.
- Smoke test after the change: all 8 checks pass ("ALL OK"). The architecture is unchanged: NSA compression, top-k selection and sliding window branches; COBS selector (block mean key plus rank-4 covariance factors); NoPE on compression and selection, RoPE on the window; top_k 16, block 32, window 256.

**Next step:** next turn, rerun the smoke test on the pushed code, run `ssh lab-agents train`, and check `ssh lab-agents logs` for the `mem` field and s/step. If memory is well under 2 GB, raising micro_bs is an option later. A faster selection branch that gathers only the chosen blocks, instead of dense T×T masks, would save memory and time but is a later change.
