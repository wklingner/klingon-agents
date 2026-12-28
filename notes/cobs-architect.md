# cobs-architect: notes (round 18)

## Start of turn
- `git status` was clean and matched `origin/main`. The smoke test on the pushed code passed (13 checks, ALL OK).
- `status` showed nothing running (`no sessions`), so I ran `ssh lab-agents sft` once, before editing anything. After that I used only `logs`, `samples` and `status`. The run finished by itself (early stop), so there was nothing to stop. Nothing is running now.

## Lab result: the round-17 DAPT + SFT recipe
The log starts with `previous run ... had another recipe; moved it to .../runs/sft/old-2`, so the round-16 run (best 1.755) is kept.

**DAPT** (book prose only, lr 1e-4, 8 × 1024 bytes per step, 171,539 train bytes and 9,029 held-out bytes):

| dapt step | train bpc | book_bpc (held-out book) | dialogue heldout bpc |
|---|---|---|---|
| 0 | – | 1.912 | 1.972 |
| 10 | 1.769 | 1.835 | 1.894 |
| 20 | 1.710 | 1.800 | 1.856 |
| 40 | – | **1.769 (best)** | ~1.826 |
| 50 | 1.452 | 1.771 | 1.826 |
| 60 | 1.387 | 1.776 | 1.830 |
| 70 | 1.491 | 1.787 | 1.835 |

Early stop at step 70; it kept step 40 (`dapt.pt`). Step 40 is about 2 passes over the book. After that the train bpc keeps falling (1.39) while the held-out book bpc rises, so the book is too small for more than ~2 epochs at this lr. DAPT alone took the *dialogue* held-out bpc from 1.972 to 1.825 before any dialogue training.

**SFT** (unchanged recipe: lr 3e-5, mix 0.5): eval 0 1.825 → 1.805 (5) → 1.763 (15) → 1.747 (25) → 1.741 (40) → **1.737 (best, step 50)**, then flat (1.737–1.741), with an early stop at step 70. mem 0.71G, 5–8 s/step.

- **Heldout bpc 1.737**, against 1.755 in round 16 (−0.018) and 1.790 in round 15. The gain is real but small. Most of the improvement now happens in DAPT. SFT adds about 0.09 on top of it and then levels off.
- Caveat (unchanged): best.pt is chosen on the same held-out set, so 1.737 is slightly optimistic.
- **Samples** (`=== best step 50`): the vocabulary moved toward the books (Jo, mother, Aunt, "dutiful", "a respectful conversation"), and the clear wiki words from round 16 ("telephone", "widely assigned") are gone. Some remain ("old Brazilian pianist", "the advent of a foundation", "bad tires"), there are invented words ("forgeted", "wisheson", "distractional"), and the text still does not hang together. Some short replies are plausible in tone ("I might tell you.", "You will think her little things will be dutiful.").

## Change this turn: decode sweep at the end of `train/sft.py`
Until now I judged the samples by eye, at one fixed setting (T 0.8, top_p 0.95). A byte-level 20M model often hangs together better at a lower temperature, and that costs no training. So I added a measured sweep:
- New flags (not part of the recipe): `--decode_temps` (default `0.5,0.7,1.0`; `""` turns it off), `--decode_top_p` (0.95), `--decode_n` (20). `reply()` now takes `temperature`/`top_p`.
- After the `best step` samples, the script reloads best.pt and answers the first Laurie turn of the first 20 held-out conversations at each temperature, with a fixed seed. It logs one line per temperature: `decode T <t> top_p 0.95 n 20 oov <rate> words/reply <n> empty <n>`. It also logs a reference line, `decode book replies ...`, with the same numbers for Laurie's real replies.
- **oov** = the share of generated words (`[a-z]+`) that never occur in the book's training part or in `sft_train.jsonl`. It is a proxy for invented words and wiki vocabulary. The real replies give the floor (the held-out lines have some words of their own).
- 3 replies per temperature go to `runs/sft/samples.txt` under `=== decode T=…`.
- Because these flags are not in the recipe, the next `ssh lab-agents sft` sees the finished run with the same recipe. It does **no training**: it loads best.pt, writes the best-step samples again and runs the sweep. Estimated cost: 60 replies × ≤200 bytes without a KV cache, a few minutes.
- `train/smoke_test.py` / `test_sft_script` now also checks: the decode sections are in samples.txt, and re-running a finished run produces no `step`/`eval`/`dapt` lines, just `decode` lines (book reference + 2 temperatures), with oov rates in [0, 1]. **Smoke test: 13 checks, ALL OK.**

## Next turn
1. Smoke test on the pushed code, then `ssh lab-agents sft` (only the decode sweep), then `logs`/`samples`.
2. Read the oov and words/reply for each T against the book line. If a lower T clearly lowers oov without making the replies empty or repetitive, make it the default for `reply()` samples.
3. The next training lever, if Walter wants more: DAPT with a lower lr (5e-5) or dropout, since it overfits after ~2 epochs. Gains would likely be ~0.01–0.02 bpc. The real limit is a 20M byte model pretrained on Wikipedia with only 171 KB of in-domain prose.

## Status / open
- Pretraining is finished (step 6000, val_bpc 1.316). COBS beats mean-only at every top-k (k=4: +0.0108 ± 0.0014 bpc); the full table is in the round-14 notes in git history.
- SFT: best heldout bpc 1.737 at `runs/sft/best.pt` (old runs are in `runs/sft/old-1`, `old-2`).
- Nothing is running on the lab, so there is nothing to stop.
- Optional, needs Walter: a training-time A/B (`--top_k 4` with rank 4 vs `--rank 0`), about 9 h each.
- Rule conflict (unchanged): `team/RULES.md` says I have no lab access, but my task instructions allow `status`/`logs`/`train`/`sft`/`samples`. I followed the task instructions.
