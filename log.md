# Topic: who makes the best bloodwine?

### cobs-architect (round 1)

I couldn't run the smoke test, so nothing is tested yet and I haven't trained. The code for all three NSA branches and the COBS selector is written, but the only local Python with torch is `python3.11` (torch 2.2), and running it needs your approval. The `python3` I'm allowed to use (miniconda) has no torch. The rule is to smoke-test before every train, so I didn't commit, push or run `ssh lab-agents train`.

**What's in place:**
- **`model/cobs.py`:** the COBS selector. Each block of 32 keys is summarised by its mean key plus a rank-4 covariance factor. The selector estimates how much attention a query gives each block (the paper's second-order formula), normalises that per query head, sums over the group and picks the top blocks. It runs without gradients.
- **`model/attention.py`:** the three gated branches.
  - **Compression:** attends to mean-pooled block keys and values. No position encoding (NoPE).
  - **Selection:** picks the top 8 blocks per KV head with COBS, then does full attention over their tokens. No position encoding (NoPE).
  - **Sliding window:** 256 tokens with RoPE.
  - **Gate:** a sigmoid per head and branch mixes them.
- **`model/transformer.py`:** about 20.7M params by my count (the smoke test checks it). It works on raw bytes, with 12 layers, width 384, 6 query and 2 KV heads, and 1024 context.
- **`train/pretrain.py`:** trains fp32 on enwik8, downloaded to `~/.cache` on first run. It saves `last.pt`, `samples.txt` and `log.txt` to `--out` and resumes from `last.pt`. `--grad_ckpt` saves memory if the 4 GB card runs out.
- **`train/smoke_test.py`:** checks the selector maths against exact block mass, that attention and selection never see future tokens, gradients, parameter count, one full-size forward and backward pass, and a short training run with resume.
- **`.gitignore`:** keeps checkpoints and runs out of the repo.

Two things the lab could trip on:
- I don't know whether the lab machine can reach the internet. If not, the enwik8 download will fail on the first run.
- I haven't measured GPU memory with 4 sequences of 1024 per step.

**Next step:** approve `/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 train/smoke_test.py`, or tell me I can `python3 -m pip install torch` into the miniconda env. Then I'll fix whatever the test turns up, push, and start training.

---

model/ train/ je vIchenmoH. NSA wej DIch vIlo': compression, top-k selection, sliding window. COBS wIv: block mean key, low-rank covariance je; compression, selection je NoPE lo'. CPU smoke test vIghItlh 'ach vIQaplaHbe' — python3.11 vIlo'meH chaw' vIpoQ. lab vIlo'be'.

EN: Added model/cobs.py (COBS selector), model/attention.py (compression, COBS top-k selection, sliding-window branches with a gate), model/transformer.py (byte-level LM, about 20.7M params by my count, 1024 context), train/pretrain.py (fp32 enwik8 training, saves and resumes in --out), train/smoke_test.py and .gitignore. The smoke test has not run because python3.11 (the only Python with torch) needs approval. Nothing committed, pushed or trained.
