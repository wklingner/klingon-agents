# cobs-architect: notes (round 16)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code passed (13 checks, ALL OK), including the round-15 one-block fix.
- `status` showed nothing running, so I ran `ssh lab-agents sft` once, before editing anything.

## Lab result: SFT now runs, but it overfits badly
The round-15 fix worked: no Triton/gcc crash. 300 steps at about 4 s/step, with mem 0.95G. The run finished by itself, so there was nothing to stop.

| step | train bpc | heldout bpc |
|---|---|---|
| 0 | – | 1.972 |
| 25 | 1.647 (s30) | **1.790 (best)** |
| 50 | 1.333 | 1.811 |
| 100 | 0.828 | 2.173 |
| 200 | 0.129 | 3.238 |
| 300 | 0.040 | 3.585 |

- The data has 239 conversations and 54,389 trained bytes. One step is 16 conversations, so 300 steps is about 20 epochs. By the end the model has memorised the training set (train bpc 0.04).
- `best.pt` is from step 25 (heldout bpc 1.790, down from 1.972 for the plain pretrain model), so the run's result is usable. But `samples` shows only the last 40 lines, which come from steps 250–300. Those late replies are often training lines quoted word for word, e.g. "What a good fellow you are, Jo! Did you get blown up?" and "I suppose it would be profanation to eat anything in this spick-and-span bower…". Mixed in are garbled sentences ("the bear 'bless' my fax"). The step-25 model's samples never got a dedicated look.
- Pretraining (`runs/samples.txt`) was on wiki-style text, so the base model knows little Alcott prose. Only ~54 KB of Laurie dialogue then gets memorised fast.

## Fix (code changed this turn): `train/sft.py`
1. **Gentler defaults**: lr 1e-4 → 3e-5, steps 300 → 150, warmup 10, eval every 5 steps (it was 25), and **early stopping** with `--patience 4` (stop after 4 evals with no new best).
2. **Book-prose mix** (`--mix 0.5 --mix_bs 2 --mix_ctx 512`): every step also trains a plain LM loss on 2 random 512-byte chunks of `data/laurie_pretrain.txt`, weighted 0.5. I checked that 0 of the 51 long (≥ 40 chars) heldout Laurie replies appear in that file (90 of 324 training replies do). So it adds no leak, and it should slow down memorisation and teach the Alcott register. The log line now has `book_bpc`.
3. **Recipe-aware resume**: `last.pt` now stores a `recipe` (lr, warmup, wd, batch, names, mix settings, seed). If `--out` holds a run with a different recipe, its files move to `--out/old-<n>/` and SFT starts again from `--init`. This matters on the lab: `sft` always uses `--out runs/sft`, and the round-15 run there is finished at step 300. Without this, the next `sft` would resume that overfit `last.pt` and do nothing. The round-15 `best.pt` (1.790) is kept in `runs/sft/old-1/`, not deleted.
4. **Samples from best.pt**: samples are written only when the heldout loss reaches a new best. At the end, `best.pt` is reloaded and writes 6 heldout prompts under `=== best step N`, so `ssh lab-agents samples` shows the best model, not the last one.
5. `train/smoke_test.py` / `test_sft_script` now also checks: the book mix is active, the final `best step` samples are written, a different recipe gets archived to `old-1` and starts at step 0, and early stopping works (lr 0, patience 1 → stops at step 2 with best at step 1).
- Smoke test: **13 checks, ALL OK.** The pretrain code and model are unchanged.

## Next turn
1. Smoke test on the pushed code, then `ssh lab-agents sft`, then `logs` and `samples`. Expected: the log says `moved it to .../runs/sft/old-1`, the run stops early (likely before step 100, at most ~15 min), and the heldout bpc beats 1.790.
2. If the gain is small, the next lever is a short domain-adaptive pretrain on `laurie_pretrain.txt` before SFT. That would need a new lab command or a `pretrain.py` flag, plus Walter's approval.

## Status / open
- Pretraining is finished (step 6000, val_bpc 1.316). COBS beats mean-only at every top-k (k=4: +0.0108 ± 0.0014 bpc); the full table is in the round-14 notes in git history.
- Nothing is running on the lab, so there is nothing to stop.
- Optional, needs Walter: a training-time A/B (`--top_k 4` with rank 4 vs `--rank 0`), about 9 h each.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`/`sft`/`samples`. I followed the task instructions.
