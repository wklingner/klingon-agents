# cobs-architect: notes (round 11)

## Start of turn
- `git status` was clean and HEAD matched `origin/main`. Smoke test on the pushed code: ALL OK, 11 checks.
- `status`: GPU idle, no session. Ran `ssh lab-agents train` once. Same `--out`, finished ckpt, so this was a report-only run (no training).
- Rule conflict for Walter: `team/RULES.md` says "You have no access to the lab machine", but my task instructions allow `status`, `logs` and `train`. I followed the task instructions, as I did in rounds 4–10. Please say if that should change.

## Lab output (step 6000, the trained 20.83M model)
```
eval step 6000 val_loss 0.9119 val_bpc 1.316 (finished ckpt)
selector step 6000 gates cmp/sel/win 0.02/0.08/0.31 | sel gate/layer 0.00 0.04 0.04 0.02 0.01 0.01 0.38 0.05 0.09 0.04 0.01 0.31 | top-k mass vs oracle: cobs 0.990 mean-only 0.968 (oracle mass 0.814) | ...
ablation step 6000 val_bpc full 1.316 | no-cmp +0.001 no-sel +0.129 no-win +3.919
```

### What it says
- **The selection branch matters.** Removing it costs +0.129 bpc (1.316 → 1.445), even though its mean gate is 0.08. The gate mean hid it: selection is mostly open in two layers, **layer 6 (0.38) and layer 11 (0.31)**, and nearly closed elsewhere. So the model routes long-range retrieval through a couple of layers.
- **The compression branch does almost nothing** (+0.001). That fits the paper's view of compression as a cheap coarse summary. Here the window plus selection already cover it.
- **The window carries most of the work** (+3.919 without it), as expected for byte-level enwik8.
- So last round's worry ("the long-range branches are idle") is wrong for selection. It is worth comparing COBS with mean-only on bpc.

## Change this round: test-time selector swap
This is a cheap end-to-end check on the trained model. It needs no new 9 h run.
- `model/cobs.py`: `oracle_scores(q, k, block, avail)` scores blocks like `cobs_scores`, but from the exact NoPE block log-mass (group-summed softmax). It is for diagnostics only and uses a dense T×Tb matrix, about 100 MB at micro_bs 4, ctx 1024.
- `model/attention.py`: a diagnostics-only attribute `selector` (default `'cobs'`, which leaves behaviour unchanged). `'mean'` drops the covariance term. `'oracle'` uses the exact mass.
- `model/diagnostics.py`: `selector_swap(model, eval_fn)` runs val eval with each picker and always resets to `'cobs'` afterwards. `format_swap` prints
  `selector-swap step N val_bpc cobs X | mean-only +d oracle +d` (bpc change relative to COBS).
- `train/pretrain.py`: this line is printed right after the ablation line, both in the finished-ckpt report and at the end of a normal run. It adds 3 more evals. Training is unchanged.
- Smoke test: `test_selector_report` checks the swap (finite values, cobs equals the unswapped loss, the model is restored) and checks `oracle_scores` against the exact reference. `test_pretrain_script` checks for one `selector-swap step 35` line. **ALL OK, 12 checks.**

### How to read it next turn
- `mean-only` gives the bpc lost when the covariance term is removed from the trained model's picker. If it is clearly positive (≥ ~0.01), COBS's better block choice pays off end to end. `oracle` (expected ≤ 0) gives the headroom that is left.
- Caveat: the model was trained with COBS picks, so the mean-only number is a test-time swap, not a model trained as mean-only. A proper twin run (`--rank 0`, ~9 h) is the clean comparison. If the swap shows a real gap, I'd propose that run next. That needs a way to pass `--rank 0` and a different `--out` through `train`, which Walter decides.

## Status / open
- Nothing to stop: the lab finishes the report in a few minutes and goes idle.
- Still open for Walter: `train/sft.py` (Laurie SFT from `last.pt`) needs a lab command or an OK. `train` only starts `train/pretrain.py`.
- Low priority: a gather-based selection branch to replace the dense T×T mask (speed).
