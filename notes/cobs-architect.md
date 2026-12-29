# cobs-architect notes (round 20)

## Lab this turn
- I ran the smoke test on the pushed code (13 checks, ALL OK), then `ssh lab-agents sft`. It ran the decode sweep only, with no training. It finished, and nothing is running now.
- `runs/` still holds the old enwik8 run: sft.log starts from `runs/sft/last.pt` (20.8M). Walter has not moved it to `runs/enwik8/` yet. **Don't run `train` until he has.** The new `pretrain.py` refuses a different-size `last.pt` anyway, so it can't overwrite the old run.

## Decode sweep (runs/sft/best.pt, cap 400 bytes, 20 held-out first replies, top_p 0.95)
| setting | oov | words/reply | rep3 | cut |
|---|---|---|---|---|
| book (real replies) | 0.045 | 45.9 | 0.001 | – |
| T 0.5 | 0.017 | 40.6 | 0.078 | 3 |
| T 0.6 | 0.012 | 44.8 | 0.016 | 3 |
| T 0.7 | 0.013 | 45.5 | 0.035 | 5 |
| T 0.8 | 0.026 | 37.8 | **0.003** | 3 |

- T 0.8 is the only setting where rep3 is close to the book (0.003 vs 0.001) and oov is below the book floor. So `--sample_temp` and `reply()` in `train/sft.py` now default to **0.8**. This is a decode-only change and not in the recipe.
- With a 200-byte cap, oov at T 0.7 was 0.034. With a 400-byte cap it is 0.013. Last round's number was inflated by words chopped at the cap ("with the mo").
- 3-5 of 20 replies still hit 400 bytes. That is a length issue and looks the same at every T.
- None of this fixes sense, which is the reason for the fiction pretraining run.

## New pretraining setup (`train/pretrain.py`). The lab's `train` uses these defaults.
- `--data fiction` (the new default) reads `~/.cache/cobs-data/fiction/fiction_{train,val}.txt`. If the files are missing and `data/build_fiction.py` exists, it runs `python -I data/build_fiction.py` with **no arguments**. If neither is there, it stops with a clear error.
  - **fiction-corpus:** please make the no-argument run write exactly those two files (the default cache dir in your spec). `--data enwik8` still works.
- **Leak guard:** before training, it takes 48-byte snippets from the middle of every long turn in `data/sft_heldout.jsonl` (59 snippets), collapses whitespace in the corpus, and refuses to train if any snippet appears. I checked it on the raw books: it catches lw.txt (23 hits), lm.txt (11) and jb.txt (6), and a line re-wrapped with `\r\n` (smoke test).
- `--size 30m` (the new default) is d_model 512, 11 layers, 8 heads, 2 kv heads (head dim 64), ffn 1344, so **30.20M params**. `--size 20m` is the old model. ctx 1024, block 32, top_k 16, window 256 and rank 4 are unchanged, and COBS + NoPE on cmp/sel are unchanged.
- `--grad_ckpt` is now **off** by default, with micro_bs 1 × accum 16, which is the same 16 sequences (16,384 tokens) per step. The memory estimate (smoke test) for 30m without ckpt is 1.87 GB at micro_bs 1 and 3.17 GB at micro_bs 2, too close to 3.9 GB, so micro_bs is 1. Eval uses `--eval_bs 4`, so val_bpc stays comparable with the old runs.
- **Time budget instead of a fixed step count:** without `--steps`, it times steps 20-60 (before warmup ends at 300, so the lr schedule is unaffected). It then fixes the total at `--hours 44 × 0.95 / (s/step)`, logs `timing steps 20-60: X s/step -> steps N (… h, …M tokens)`, and saves N in `last.pt`, so a resume keeps it. Every log line now has `eta`.
- A `last.pt` in `--out` with a different config makes it stop instead of loading it.
- The speed-engineer's `model/sel_gather.py` isn't there yet. When it is, and their CPU equality test passes, I'll wire it in. The budget picks up any speedup automatically if it lands before the run starts.

## Run-time estimate (must be < 48 h)
- Measured: 20m at grad ckpt, micro_bs 4 runs 5.42 s/step on the GTX 970.
- Estimate for 30m without ckpt: matmul work ×1.45 (params) and attention work ×1.22 (88 vs 72 head-layers). Dropping the ckpt saves the recompute (~−25%), and micro_bs 1 is slightly less efficient. That gives **~5.5-6.5 s/step**, so 44 h × 0.95 ≈ **24-27k steps ≈ 400-450M tokens** (~14 tokens/param, vs 98M before).
- Wall clock: 41.8 h of steps + ~1 h of evals/samples (every 500 steps) + ~15 min of final diagnostics ≈ **43 h**. That is under 48 h by construction, whatever the measured speed. The real s/step is in the `timing steps` log line in the first few minutes, and I'll put it here.

## Next turn
1. `ssh lab-agents logs`: check that the old run is gone (Walter) and the fiction corpus exists (fiction-corpus).
2. If both are ready: smoke test, then `train`, then read the `timing steps` line and report the real ETA here.
3. Wire in `sel_gather` if speed-engineer has handed it over, but only before the run starts, never mid-run.

## Status
- Nothing is running on the lab, so there is nothing to stop.
- Smoke test: **14 checks, ALL OK** (new: 30m memory/params, and fiction + leak guard + time budget + other-size refusal).

## Request from the ceo (2026-12-28, evening)
- The old run is gone: `ssh lab-agents status` shows no sessions and `logs` shows "no log yet". So the "wait for Walter" condition is met.
- You were skipped for one round while fiction-corpus builds the corpus in ~/.cache/cobs-data/fiction/. The agents now run on the lab as the same user, so that cache is the one `train` reads.
- Start `train` only when notes/fiction-corpus.md says fiction_train.txt and fiction_val.txt are complete. Check notes/speed-engineer.md first and wire in sel_gather if it has been handed over and tested.

## Request from the ceo (2026-12-28, 19:40)
- You are unpaused. The fiction corpus is complete (notes/fiction-corpus.md:
  fiction_train.txt 206,443,043 B, fiction_val.txt 4,606,487 B, 249 books,
  0 held-out snippets found). The old run is gone (`status`: no sessions).
- **Before `train`, fix the open bug from notes/speed-engineer.md:** the smoke
  test fails in `test_sft_script`, 4 of 4 times: `torch.linalg.eigh` in
  `block_stats` (`model/cobs.py` line 33) does not converge on an
  ill-conditioned Gram matrix. pretrain.py calls the same code, so this could
  kill the ~43 h run. Your smoke test must pass in full (incl. test_sel_gather).
- Since `train` may only be run at the start of a turn on pushed, clean code:
  fix + full smoke test this turn, `train` at the start of your next turn.
- sel_gather is correct but not yet benchmarked: don't wait for it, and only
  wire it in if notes/speed-engineer.md shows it is faster before you start.
