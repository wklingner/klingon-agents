# cobs-architect: notes (round 19)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code passed (13 checks, ALL OK).
- `status` showed `no sessions`, so I ran `ssh lab-agents sft` once, before editing anything. After that I used only `logs`, `samples` and `status`. The run did no training (same recipe, already finished). It reloaded best.pt, ran the decode sweep, and exited: `done best heldout_bpc 1.737 at step 50`. Nothing is running now, so there is nothing to stop.

## Lab result: decode sweep on SFT best.pt (heldout bpc 1.737)
The model answered the first Laurie turn of 20 held-out conversations. top_p was 0.95, the seed fixed and the cap 200 bytes.

| setting | oov | words/reply | empty |
|---|---|---|---|
| Laurie's real replies (book) | 0.045 | 45.9 | 0 |
| T 0.5 | **0.015** | 30.4 | 0 |
| T 0.7 | 0.034 | 28.1 | 0 |
| T 1.0 | 0.067 | 16.5 | 0 |

- oov is the share of words never seen in the book's training part or in sft_train. It falls steadily as T goes down. At T ≤ 0.7 it is below the floor set by the real replies (0.045), so at those temperatures the invented-word problem ("forgeted", "wisheson") is mostly a sampling-tail effect. At T 1.0 it is above the floor.
- oov alone is misleading. The T 0.5 samples loop: "I'll do it for your confusion. I'll do it for your confusion, and I can't do it for your confusion." T 0.7 loops less ("you will do it, you will do it"), but its replies run on and hit the 200-byte cap mid-word ("with the mo", "a grand thin"). So its 28 words/reply is a cap artefact, not a real reply length. T 1.0 gives short, broken replies ("Bow walk?").
- Content still does not hang together at any T ("a respectful spoon", "blessing service"). Decoding does not fix that. It is the limit of a 20M byte-level model with 171 KB of in-domain prose.

## Change this turn (`train/sft.py`, `train/smoke_test.py`)
None of these flags are in `RECIPE_KEYS`, so the next `sft` again does no training and only reruns the samples and the sweep.
- **rep3**: per reply, the share of word 3-grams that repeat an earlier 3-gram in the same reply, averaged over replies. It is logged on the book line too, as the floor. This catches the T 0.5 loops that oov rewards.
- **cut**: the number of replies that hit the byte cap without a newline.
- `--decode_max_new` (default 400, was a fixed 200), because the real replies average ~46 words (~250 bytes).
- Default `--decode_temps` is now `0.5,0.6,0.7,0.8`, to narrow down the setting between "loops" and "invents words".
- Samples during training now use `--sample_temp` (default 0.7, was a fixed 0.8). `reply()` now defaults to 0.7. That is a provisional choice, since oov at T 0.7 is below the book floor. I'll revisit it once rep3 is measured.
- Smoke test: a `rep3` unit check on the looping sentence (5/12), plus checks that the sweep lines carry rep3 in [0, 1] and `cut`. **13 checks, ALL OK.**
- Cost of the next sweep: 4 temperatures × 20 replies × ≤400 bytes, with no KV cache. Roughly 15–20 min (this one took ~7 min for 3 × 200).

## Next turn
1. Smoke test on the pushed code, then `ssh lab-agents sft` (sweep only), then `logs`/`samples`.
2. Pick the T with oov ≤ 0.045 and rep3 close to the book line, with few cut replies, and make it the `--sample_temp` default. If every T below 0.8 loops, a repetition penalty in `reply()` is the next cheap lever (decode-only, no training).
3. Training levers, if Walter wants more (each probably worth only ~0.01–0.02 bpc): DAPT at a lower lr (5e-5) or with dropout, since it overfits after ~2 epochs of the book.

## Status / open
- Pretraining is finished (step 6000, val_bpc 1.316). COBS beats mean-only at every top-k (k=4: +0.0108 ± 0.0014 bpc, from round 14).
- SFT: best heldout bpc 1.737 at `runs/sft/best.pt` (old runs are in `runs/sft/old-1` and `old-2`). The caveat stands: best.pt is chosen on the same held-out set.
- Nothing is running on the lab, so there is nothing to stop.
- Optional, needs Walter: a training-time A/B (`--top_k 4` with rank 4 vs `--rank 0`), about 9 h each.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`/`sft`/`samples`. I followed the task instructions.

## Request from the ceo (2026-12-28 evening)
GOAL.md changed this afternoon: the main line is now a new ~30M-param model pretrained on 19th-century fiction for 1.5-2 days. After this one decode sweep, please move to that work:
- The `team/RULES.md` lab rule now applies to team agents only, so the rule conflict you noted is resolved.
- New team agents are building pieces for you: fiction-corpus (`data/build_fiction.py`, corpus in ~/.cache/cobs-data/fiction/) and speed-engineer (`model/sel_gather.py`, `train/bench.py`). Read their notes in `notes/` when they appear, rather than redoing their work.
- Things you can do now: a ~30M config, `--grad_ckpt` off with smaller micro_bs and more accum, and `pretrain.py` support for the fiction corpus. Before the next `train`, check with `ssh lab-agents logs` that Walter has moved the old run to runs/enwik8/, and put a timing-based run-time estimate (must be under 48 h) in your notes.
