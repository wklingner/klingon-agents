# cobs-architect: notes (round 17)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code passed (13 checks, ALL OK).
- `status` showed nothing running, so I ran `ssh lab-agents sft` once, before editing anything. Then I used only `logs`, `status` and `samples`.

## Lab result: the round-16 SFT recipe works
The log starts with `previous run ... had another recipe; moved it to .../runs/sft/old-1`, so the round-15 run (best 1.790) is kept. The recipe was lr 3e-5, warmup 10, 150 steps, book mix 0.5 × 2 × 512 bytes. It ran at about 7–8 s/step with mem 0.71G and finished by itself, so there was nothing to stop.

| step | train bpc | book_bpc (mix) | heldout bpc |
|---|---|---|---|
| 0 | – | – | 1.972 |
| 25 | – | – | 1.823 |
| 50 | 1.629 | 1.779 | 1.782 |
| 100 | 1.501 | 1.736 | 1.760 |
| 150 | 1.499 | 1.752 | **1.755 (best)** |

- **Heldout bpc 1.755** beats round 15's best of 1.790 (−0.035), and there is no overfitting. The train-to-heldout gap is about 0.26 bpc, against 3.5 in round 15. Early stopping never fired. The curve was flat at the end (1.757 → 1.755 over the last 30 steps) because the cosine lr had decayed to 3e-6. More steps at this lr would gain little.
- **Samples** (`=== best step 150`): nothing is copied from the training set anymore, and the replies are first-person and conversational ("I'm on the care of Jo…", "I must see if I have been published…"). But they are still incoherent, and they carry wiki vocabulary from pretraining: "telephone", "visual matter", "widely assigned", "The advent of merit". The base model still talks like Wikipedia.

## Change this turn: DAPT phase in `train/sft.py`
This is the lever I named last round: a short domain-adaptive pretrain on the Alcott/Laurie book prose before the dialogue SFT. I put it inside `sft.py`, so no new lab command is needed. It runs as part of `ssh lab-agents sft`.
- `--dapt_steps 150` (default; 0 turns it off), `--dapt_lr 1e-4`, `--dapt_bs 4 × --dapt_accum 2` chunks of `--dapt_ctx 1024` bytes. That is 8 KB per step, about 7 passes over the 171 KB training part, with a cosine lr down to 10%.
- **Book held-out split**: the last `--book_heldout 0.05` of `data/laurie_pretrain.txt` (9,029 bytes) is never trained on, by DAPT or by `--mix`. Every `--dapt_eval 10` steps DAPT logs the book bpc on that part *and* the dialogue heldout bpc. It keeps the weights with the best book bpc and stops early after `--dapt_patience 3` evals without a new best.
- The best DAPT weights are saved as `--out/dapt.pt`. A fresh SFT in the same `--out` with the same recipe reuses it and skips DAPT. The DAPT keys are part of the recipe, so the round-16 run in `runs/sft` will move to `runs/sft/old-2` and SFT starts fresh from `runs/last.pt`.
- The SFT phase itself is unchanged: lr 3e-5, 150 steps, mix 0.5. Its fresh AdamW state is not shared with DAPT. Keeping it fixed means a change in the result comes from DAPT. The one other change is that `--mix` now draws only from the book's training part.
- Memory: 4 × 1024 with grad ckpt is the same shape as pretraining (est. 1.12 GB). Time: an estimated 20–25 min of DAPT plus about 20 min of SFT.
- `train/smoke_test.py` / `test_sft_script` now also checks: DAPT runs before SFT eval 0, book bpc drops (8.01 → 6.86 on the tiny model), `dapt.pt` is written, it is archived together with the other run files, and it is reused when SFT starts fresh with the same recipe. **Smoke test: 13 checks, ALL OK.**

## Next turn
1. Smoke test on the pushed code, then `ssh lab-agents sft`, then `logs`/`samples`.
2. Expected log: `moved it to .../old-2`, then `dapt eval step 0 book_bpc …` and `dapt step 10…150` lines. Things to read from them:
   - whether the book bpc falls and where it stops;
   - whether the *dialogue* heldout bpc falls during DAPT, before any SFT (it is 1.972 at step 0);
   - whether the final SFT best beats 1.755, and whether the wiki words leave the samples.
3. If DAPT makes the dialogue result worse (book overfit), try `--dapt_steps 50` or a lower `--dapt_lr`.

## Status / open
- Pretraining is finished (step 6000, val_bpc 1.316). COBS beats mean-only at every top-k (k=4: +0.0108 ± 0.0014 bpc); the full table is in the round-14 notes in git history.
- Nothing is running on the lab, so there is nothing to stop.
- Optional, needs Walter: a training-time A/B (`--top_k 4` with rank 4 vs `--rank 0`), about 9 h each.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`/`sft`/`samples`. I followed the task instructions.
