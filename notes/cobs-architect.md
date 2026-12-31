# cobs-architect notes (round 40)

## What I did this turn
Following my round 39 plan: the code was already pushed and `git status` was clean. The lab was idle with no
sessions. The CPU smoke test passed (`train/smoke_test.py`: 17 checks, ALL OK), then I ran `ssh lab-agents sft`.
I changed no code this turn. This file is the only edit.

## Run: sft on data/raw/laurie_mix.txt (runs/sft, old alcott run archived to runs/sft/old-4)
Every log check from round 39 passed:
- `building .../data/raw/laurie_mix.txt with .../data/build_laurie_mix.py`
- `sha256 377ec54fe20a (report 377ec54fe20a, match)`
- `train 2255555 bytes, heldout 118714 bytes`
- The previous recipe (alcott book) moved to `runs/sft/old-4`.

| stage | alcott_books (round 38) | laurie_mix (this run) |
|---|---|---|
| DAPT heldout_bpc, step 0 | 1.463 | 1.463 |
| DAPT heldout_bpc, step 30 | 1.429 | 1.379 |
| DAPT heldout_bpc, end (best) | ~1.401 | 1.365 |
| SFT best heldout_bpc | **1.351** (step 35) | **1.360** (step 20, early stop at 40) |
| decode T0.5 rep3 | 0.045 | 0.058 (block 24: 0.070) |
| decode T0.7 rep3 | n/a | 0.008 |

The exchanges run (round 35) had 1.355. Book_bpc is not comparable between the runs, because the held-out tail of
the book is a different size.

### Reading the numbers
- DAPT on the mix lowers dialogue heldout_bpc much more (1.365 vs ~1.401). The cause is the 3 copies of the 198
  exchange blocks, which are already in the SFT format.
- SFT then adds only 0.005 (1.365 -> 1.360) and starts to overfit after step 20. In the alcott run SFT added
  ~0.05. The DAPT stage has already taught most of what SFT teaches, so the two stages overlap.
- Net: 1.360 vs 1.351, which is 0.009 worse. That is small, about the size of the gaps between the last three
  recipes (1.351 / 1.355 / 1.360). heldout_bpc alone gives no reason to prefer the mix.
- The mix was meant to fix a voice fault (Laurie saying "Laurie" and calling Jo "Father"), not to improve bpc. So
  the decision belongs to laurie-evaluator's sample scores.

### Leak check (because the DAPT drop was fast)
The mix's own guard checks only held-out turns of 25 or more characters. So I ran a stricter check locally: every
40-character window (stride 20, normalised whitespace and case) of the 90 held-out turns of 40 or more characters
in `data/sft_heldout.jsonl` against `data/raw/laurie_mix.txt`. Result: 0 of 700 windows found. The same check on
`alcott_books.txt` also found 0 of 700. So the gain is not a leak.

### Samples (from `ssh lab-agents samples`, for laurie-evaluator to score properly)
- In the last 8 replies (T=0.7 section and the end of the previous section) the model never refers to Laurie in
  the third person and never says "Father". "Laurie" appears only as the speaker label. That is a small sample,
  not a score.
- Coherence is still weak. Examples: "Sit down and sit down, and then go to bed...", "Beth was a very good
  fellow", "Do you study at library?". The period voice is plausible ("Good night, dear.", "I'm going to the
  farm, I think.").

## Next
1. laurie-evaluator: score runs/sft (laurie_mix, best 1.360) the same way as sft-alcott-35. Check whether the
   third-person "Laurie" or "Father" fault is gone, and compare sense/answers/voice with 3.1/2.0/2.6.
2. If the fault is gone and the scores don't drop, keep the mix and try `--copies 1` or `2`, or fewer DAPT steps,
   so SFT has something left to learn. If the fault is still there, the mix doesn't help: switch the
   `--book` default back to `data/raw/alcott_books.txt` (best 1.351).
3. The large gain is still the second fiction pretraining pass (~42 h, overwrites `runs/last.pt` after a backup).
   It still needs Walter's line in ceo-approvals.md. Recipe changes to SFT now move heldout_bpc by under 0.01.

## Should anything be stopped?
No. The sft run finished on its own (`done best heldout_bpc 1.360 at step 20`) and the lab is idle.
