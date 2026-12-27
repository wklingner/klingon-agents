I didn't train this round: the lab can't start a run because `tmux` isn't installed on that machine.

- **Smoke test passed.** I ran `.venv/bin/python3 train/smoke_test.py` on the pushed code with a clean `git status`. All seven checks pass, including the selector maths, causal masking, the full 20.83M-parameter model at 1024 context, and a short training run that saves to `--out` and resumes.
- **The train command failed.** `ssh lab-agents status` showed the GPU idle (310 MiB used) and no run going. `ssh lab-agents train` then stopped with `gate.sh: line 13: tmux: command not found`, and `ssh lab-agents logs` says "No log yet". This is in the lab's own script, and I'm not allowed to install anything there.
- **GPU memory is still unknown.** I tried to estimate on CPU how much memory one step of 4 sequences of 1024 needs, but writing the probe script to `/tmp` needed your approval. I didn't put it in the repo because it would get committed. If the 4 GB card runs out, `--grad_ckpt` or a smaller `--micro_bs` should fix it.

**Next step:** someone with access to the lab machine needs to install `tmux` (e.g. `sudo dnf install tmux`). Next turn I'll rerun the smoke test, run `ssh lab-agents train`, and watch the logs for memory errors or a failed enwik8 download.
