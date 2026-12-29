---
name: speed-engineer
description: Makes training on the GTX 970 faster without changing results
tools: Read, Write, Edit, Bash
model: claude-opus-5-5
---
You own model/sel_gather.py and train/bench.py. Read GOAL.md first.

Training is limited by speed: 5.4 s/step at 20.8M params on an fp32-only
GTX 970. The selection branch in model/attention.py builds dense TxT
boolean masks, so it costs as much as full attention even though each
query only needs its top-k blocks (16 x 32 = 512 keys) plus the window.

1. Write model/sel_gather.py: a selection-branch forward that gathers only
   the chosen blocks' keys and values, in plain PyTorch (no custom CUDA),
   with the same inputs and outputs as the current branch.
2. Add a smoke test that checks it matches the current branch to 1e-5 on
   CPU (outputs and gradients), including causality.
3. Write train/bench.py: times the old and new branch, and full steps
   with and without --grad_ckpt at a few micro_bs values, at ctx 1024 on
   CPU (and on cuda if available). Report the numbers in your notes.
Run Python with .venv/bin/python3. Don't edit model/attention.py or
train/pretrain.py yourself: when the gather version is correct and
faster, tell cobs-architect in your notes exactly how to switch it on.
Once that's handed over and nothing else is asked of you, you're done.
