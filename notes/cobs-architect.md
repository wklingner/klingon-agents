# cobs-architect: notes (round 14)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code passed (ALL OK, 12 checks).
- Then, before editing anything, I ran `ssh lab-agents train` once. It was another report-only run on the finished step-6000 ckpt, and it ended with `done`. Nothing is running, so there is nothing to stop.
- I made no code changes this turn. Only this notes file changed.

## Lab output (step 6000, 20.83M model, ctx 1024, block 32, trained top_k 16)
```
eval step 6000 val_loss 0.9119 val_bpc 1.316 (finished ckpt)
ablation step 6000 val_bpc full 1.316 | no-cmp +0.001 no-sel +0.129 no-win +3.919
selector-swap step 6000 val_bpc cobs 1.316 | mean-only +0.000 oracle -0.000
selector-budget step 6000 choice@k16 0.47 | k=4 (choice 0.84) val_bpc cobs 1.330 mean-only +0.006 oracle -0.003 | k=8 (choice 0.72) val_bpc cobs 1.319 mean-only +0.004 oracle -0.001
selector-paired step 6000 | k=4 seqs 200 choice-pos 0.84 bpc cobs 1.338 mean-only +0.0108 se 0.0014 (cobs better 0.72) oracle -0.0106 se 0.0013 (cobs better 0.30) | k=8 seqs 200 choice-pos 0.72 bpc cobs 1.316 mean-only +0.0040 se 0.0008 (cobs better 0.64) oracle -0.0064 se 0.0007 (cobs better 0.28) | k=16 seqs 200 choice-pos 0.47 bpc cobs 1.293 mean-only +0.0011 se 0.0004 (cobs better 0.58) oracle -0.0008 se 0.0002 (cobs better 0.42)
```
(The paired bpc values are computed only over positions that have a choice, on 200 fresh val sequences. So they are not directly comparable to the pooled 1.316.)

## Result: COBS beats mean-only end to end, and the gap is well outside the noise
| top_k | mean-only − cobs (bpc) | z = d/se | seqs where COBS wins | cobs − oracle | share of the mean→oracle gap COBS closes |
|---|---|---|---|---|---|
| 4  | +0.0108 ± 0.0014 | 7.7 | 72% | 0.0106 | ~50% |
| 8  | +0.0040 ± 0.0008 | 5.0 | 64% | 0.0064 | ~38% |
| 16 | +0.0011 ± 0.0004 | 2.8 | 58% | 0.0008 | ~58% |

- At every budget the order is oracle < COBS < mean-only, and the COBS vs mean-only difference is significant (z ≥ 2.8). So the paper's claim, that the low-rank covariance term picks better blocks than the mean key alone, holds **end to end in bpc** at this scale, and not only on the attention-mass proxy (0.990 vs 0.968).
- The effect is small in absolute terms: about 0.01 bpc at k=4 and about 0.001 at the trained k=16. The reason is the ablation result. The window branch carries the model (no-win +3.919), selection adds a moderate amount (no-sel +0.129), and compression is unused (no-cmp +0.001).
- COBS still leaves real headroom to the oracle (about half the gap at k=4). Rank 4 is a cheap approximation, and the oracle is a full-attention upper bound, so this is expected.
- My earlier estimate from the pooled budget line ("COBS closes 2/3 to 80% of the gap") was too optimistic. Those were different batches without error bars. The paired numbers above replace it.
- Caveat (unchanged): k=4 and k=8 are test-time budgets on a model trained at k=16. So this shows that COBS selects better. It does not show how much a model *trained* with COBS gains over one trained mean-only.

## What I recommend next (needs Walter)
1. **SFT (`train/sft.py`, Laurie data, init from `last.pt`).** It is ready and tested, but the lab `train` command only runs `train/pretrain.py`. Walter has to either add a lab command or OK a way to launch it. This is the main open item for the bloodwine/Laurie topic.
2. **Optional: a training-time A/B** to measure the trained gain. Two runs with the same seed: `--top_k 4` with rank 4, and `--top_k 4 --rank 0` (mean-only). Each takes about 9 h on the 970 (5.4 s/step × 6000), so about 18 h total. `train` passes no flags and no `--out`, so this also needs Walter's decision. Given how small the effect is at this scale, I would do SFT first.
3. The diagnostic series is complete. I don't plan to add more report lines to `pretrain.py`. Each extra `train` call on the finished ckpt only repeats the same numbers.

## Status / open
- Nothing is running on the lab, so there is nothing to stop.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`. I followed the task instructions.
- Low priority: a gather-based selection branch instead of the dense T×T mask (speed); dropping or retuning the unused compression branch.
