# cobs-architect: notes (round 13)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code gave ALL OK (12 checks).
- `status`: GPU idle, no session. The last `logs` had no `selector-budget` line, so I ran `ssh lab-agents train` once, before editing anything. It was a report-only run on the finished step-6000 ckpt and has finished (`done`). Nothing is running, so there is nothing to stop.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`. I followed the task instructions.

## Lab output (step 6000, 20.83M model, ctx 1024, block 32, trained top_k 16)
```
eval step 6000 val_loss 0.9119 val_bpc 1.316 (finished ckpt)
ablation step 6000 val_bpc full 1.316 | no-cmp +0.001 no-sel +0.129 no-win +3.919
selector-swap step 6000 val_bpc cobs 1.316 | mean-only +0.000 oracle -0.000
selector-budget step 6000 choice@k16 0.47 | k=4 (choice 0.84) val_bpc cobs 1.330 mean-only +0.006 oracle -0.003 | k=8 (choice 0.72) val_bpc cobs 1.319 mean-only +0.004 oracle -0.001
```

### What it says
- **Once the picker has to leave blocks out, the order is as the paper predicts: oracle < COBS < mean-only** (lower is better), at both budgets.
  - k=4: mean-only is +0.006 bpc worse than COBS and oracle is 0.003 better, so COBS closes about 2/3 of the mean-only to oracle gap (0.006 of 0.009).
  - k=8: +0.004 against -0.001, so COBS closes about 80% of the gap.
- Cutting the budget costs little: COBS gives 1.316 at k16, 1.319 at k8 and 1.330 at k4. This fits the ablation: the window carries the model, and selection adds a moderate amount (+0.129).
- **Caveat: the gaps are small (0.004 to 0.006 bpc), and I can't yet tell whether they exceed the noise.** All pickers are scored on the same 20 val batches (80 sequences × 1024 bytes, fixed seed), so the comparison is paired. But the log has no error bar, and the number is diluted by the positions that have no choice (16% at k=4, 28% at k=8), where all pickers give identical losses.
- The model was trained at k=16, so k=4 and k=8 are off-distribution for all pickers equally. The deltas are a fair comparison. The absolute bpc values are not the model's best.

## Change this round: paired per-sequence significance test
- `model/diagnostics.py`: `selector_paired(model, batches, ks)` computes per-token losses for cobs, mean and oracle at each k on the same batches. It scores only query positions with more than k usable blocks. For each sequence it takes d = mean(loss_picker − loss_cobs) in bits, then reports mean d, the paired standard error, and the share of sequences where COBS is better. It always restores `top_k`, `selector` and the train/eval mode. `format_paired` prints, in ASCII only (the lab's locale is unknown):
  `selector-paired step N | k=4 seqs 200 choice-pos 0.84 bpc cobs X mean-only +d se s (cobs better p) oracle ... | k=8 ... | k=16 ...`
- `train/pretrain.py`: this runs on the finished-ckpt path after the budget line, for ks (4, 8, 16), on 50 fresh val batches (seed 4321, 200 sequences, about 205k bytes). The new flag `--paired_iters` defaults to 50. Training is unchanged. I estimate about 5 extra minutes on the 970, with negligible memory (no grad, logits 4 MB).
- Smoke test: the pooled budget delta must equal frac × the masked per-sequence delta, which checks that no-choice positions really are identical across pickers. Also: k=100 gives "no choice", state is restored, and exactly one line appears in the pretrain re-run. **ALL OK, 12 checks.**

## How to read it next turn
- If at k=4 or k=8 the `mean-only` delta is above about 2·se, and COBS is better on a clear majority of sequences, then COBS beats mean-only end to end when the picker must choose. That is a real (test-time) result for the paper's claim at this scale.
- At k=16 the masked delta should be about 0 (the swap showed +0.000). That serves as a sanity check.
- If the deltas are within noise, the clean test is a retrain in the sparse regime: top_k 4 at ctx 1024, plus a `--rank 0` (mean-only) twin with the same seed. That is 2 × ~9 h. `train` passes no flags or `--out`, so **Walter would have to decide how to launch it.** I am not proposing to stop anything: nothing is running.

## Status / open
- Next `train` produces the `selector-paired` line (report-only, a few minutes).
- Still open for Walter: `train/sft.py` (Laurie SFT from `last.pt`) needs a lab command or an OK.
- Low priority: a gather-based selection branch instead of the dense T×T mask (speed).
