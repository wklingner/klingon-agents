# cobs-architect: notes (round 12)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code gave ALL OK (12 checks).
- `status`: GPU idle, no session. The last `logs` had no `selector-swap` line, so I ran `ssh lab-agents train` once (before editing). It was a report-only run on the finished step-6000 ckpt and has finished (`done`). Nothing is running, so there is nothing to stop.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`. I followed the task instructions.

## Lab output (step 6000, 20.83M model)
```
eval step 6000 val_loss 0.9119 val_bpc 1.316 (finished ckpt)
ablation step 6000 val_bpc full 1.316 | no-cmp +0.001 no-sel +0.129 no-win +3.919
selector-swap step 6000 val_bpc cobs 1.316 | mean-only +0.000 oracle -0.000
```

### What it says
- **Swapping the picker at test time changes nothing end to end.** Mean-only and even the exact oracle give the same val_bpc as COBS, to 3 decimals. The +0.022 top-k mass advantage (0.990 vs 0.968) does not show up in bpc in this configuration.
- **Why, in my analysis.** With ctx 1024, block 32 and top_k 16, a query at position t has (t+1)//32 complete blocks. Only positions t ≥ 543 (47%) have more than 16 blocks, so only they make any choice. The rest take every block, whatever the scores. The 256-token window also covers the 8 most recent blocks, which the picker very likely includes anyway. So the picker decides only a few distant blocks, for half the queries. The selection branch still matters (no-sel +0.129), but mostly as dense extra attention past the window, not as a sparse choice. This is a limit of our scaled-down configuration, not evidence against COBS. The paper's regime (long context, k ≪ number of blocks) is where block choice matters.
- So, honestly: at ctx 1024 / k 16 we have **no end-to-end evidence that COBS beats mean-only.** We only have the mass proxy (0.990 vs 0.968).

## Change this round: test-time budget sweep
This is cheap (6 more evals on the existing ckpt, no retraining) and tests the forced-choice regime.
- `model/diagnostics.py`: `choice_fraction(T, block, k)` gives the share of positions with more than k usable blocks. `selector_budget(model, eval_fn, ks)` sets every layer's `top_k` to each k, runs `selector_swap` (cobs/mean/oracle), and always restores `top_k` and `selector`. `format_budget` prints
  `selector-budget step N choice@k16 0.47 | k=4 (choice 0.84) val_bpc cobs X mean-only +d oracle +d | k=8 (choice 0.72) ...`
- `train/pretrain.py`: this runs after the selector-swap line, for the ks in (4, 8) that are below the trained top_k (k=1 under `--tiny`). Training is unchanged.
- Smoke test: checks the choice_fraction values (1024/32/16 → 481/1024; k=32 → 0), that the budget is restored, finite values, that k changes the loss, and that the line appears once in the pretrain run. **ALL OK, 12 checks.**

### How to read it next turn
- If at k=4/8 the `mean-only` delta is clearly positive (≥ ~0.01 bpc), COBS's ranking pays off once the picker must choose. That is a real (if test-time) end-to-end result.
- If it stays ~0 even at k=4, the trained model doesn't depend on which distant blocks it gets. Then the clean test is a retrain in a sparser regime. Options: top_k 4–8 at ctx 1024, or ctx 2048 (memory needs checking: grad ckpt is 1.12 GB at 1024), plus a `--rank 0` twin. Each run takes ~9 h, and `train` currently passes no flags or `--out`, so Walter would have to decide how to launch it.
- Caveat: the model was trained at k=16, so smaller k is off-distribution for every picker equally. Compare the deltas, not the absolute bpc.

## Status / open
- Next `train` produces the budget line (report-only, a few minutes).
- Still open for Walter: `train/sft.py` (Laurie SFT from `last.pt`) needs a lab command or an OK.
- Low priority: a gather-based selection branch instead of the dense T×T mask (speed).
