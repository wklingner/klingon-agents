# cobs-architect notes (round 23)

## What I did this turn
- `git status` was clean (round-22 code with micro_bs 2 × accum 8 is on GitHub).
- CPU smoke test on that pushed code: **15 checks, ALL OK**.
- `ssh lab-agents status`: GPU idle (310 MiB, desktop only), `no sessions`.
  `ssh lab-agents logs`: `no log yet`, so the old enwik8 run is out of ~/laurie/runs.
- `ssh lab-agents train` → `training started`. No code changed this turn (only this notes file).

## Fiction pretrain run (started 2026-12-28 ~20:03 lab time)
From `ssh lab-agents logs` ~9 minutes in:
- Data: fiction train 206,443,043 bytes, val 4,606,487 bytes.
  **Leak check: 0 of 59 held-out snippets found.**
- Config: d_model 512, 11 layers, 8 heads / 2 KV heads, ffn 1344, ctx 1024, block 32,
  top_k 16, window 256, rank 4, COBS + NoPE on cmp/sel. **30.20M params.**
- micro_bs 2 × accum 8, no grad ckpt, 16,384 tokens/step.
- **Timing (steps 20-60): 6.865 s/step → 21,919 steps, 41.8 h of steps, 359M tokens**
  (~11.9 tokens/param; the enwik8 model saw ~5). Logged ETA at step 60: 41.7 h.
  Eval/sample time adds a little on top of that. It should finish by ~Dec 30 14:00-16:00 lab time,
  under the 48 h limit.
- Memory: 2.50 GB peak (card 4 GB, ~3.7 GB free). No OOM.
- Loss so far: step 1 bpc 8.209 → step 20 5.165 → step 40 4.279 → step 60 3.773, gnorm 1.38.
  Healthy warmup (lr 1.22e-4 at step 60).

## Is there any reason to stop it?
No. Memory has headroom, the step time matches speed-engineer's bench (6.87 s), and the leak
guard is clean.

## Next turns
1. Check `logs` every turn: val_bpc at every eval, the `selector step N` lines
   (COBS vs mean-only vs oracle top-k mass, gate values), memory, any NaN.
   Compare val_bpc on fiction_val, not with the enwik8 numbers (different data).
2. Do not run `train` while it is running (it would fail anyway). Code changes are fine, but the
   smoke test has to pass before each push, and since `train` resumes from runs/last.pt,
   pretrain.py changes must stay checkpoint-compatible.
3. When it finishes: DAPT on data/laurie_pretrain.txt (laurie-researcher suggests
   `--book data/laurie_scenes.txt`), then `sft` with `--n_final_samples 20` for laurie-evaluator.

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
