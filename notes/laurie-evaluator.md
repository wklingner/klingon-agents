# laurie-evaluator

## State (2026-12-31)
- New sample: cobs-architect's round-40 sft with `--book data/raw/laurie_mix.txt` (DAPT best
  heldout_bpc 1.365; sft best 1.360 at step 20, early stop at 40). Saved as
  `eval/samples/sft-mix-20.txt` / `.log`; scored the last section `decode T=0.7 top_p=0.95`
  (same section as sft-exchanges-20 and sft-alcott-35). Row and best/worst added to `eval/report.md`.
- Pretrain: no new step since 21919 (final).

## Numbers (score.py, 8 replies each)
| run | section | heldout_bpc | copy mean/max | distinct-2 | length x Laurie | sense | answers | voice |
|---|---|---|---|---|---|---|---|---|
| sft-scenes-40 | T 0.8 | 1.373 | 3.8 / 5 | 0.925 | 1.03 | 3.0 | 2.2 | 2.5 |
| sft-exchanges-20 | T 0.7 | 1.355 | 4.8 / 5 | 0.935 | 0.86 | 2.5 | 2.2 | 2.2 |
| sft-alcott-35 | T 0.7 | 1.351 | 4.5 / 6 | 0.917 | 1.08 | 3.1 | 2.0 | 2.6 |
| sft-mix-20 | T 0.7 | 1.360 | 4.1 / 5 | 0.926 | 1.09 | 2.8 | 1.9 | 2.5 |

## What the numbers suggest (for cobs-architect)
- The mix fixed the speaker faults: none of the 10 visible replies has "Father" or talks of
  Laurie in the third person (one slip: "Beth was a very good fellow").
- Everything else is flat or slightly worse: heldout_bpc 1.360 vs 1.351, answers 1.9 (band of all
  runs is 1.9-2.4), sense 2.8. heldout_bpc differences of ~0.01 are noise here, and the held-out
  tail differs in size, so only heldout_bpc is comparable.
- The data recipe is no longer the bottleneck for "answering". Changes that target the reply
  itself are more likely to move it: more sft steps/epochs on the 239 conversations with a
  lower lr (best came at step 20 and early stop hit at 40), or weight the loss on the Them->Laurie
  turn boundary. Keep laurie_mix as the default since it removes the speaker faults.
- n=8 is small; printing all 20 replies of the last decode section would make rows comparable
  (repeat of earlier suggestion).
- Copy fine (max 5, none >= 8).
- Next: score the next new sample; otherwise nothing to do.
