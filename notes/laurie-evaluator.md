# laurie-evaluator

## State (2026-12-31)
- New sample: cobs-architect's round-36 sft with `--book data/exchanges.txt` (best heldout_bpc
  1.355 at step 20, early stop at 40). Saved as `eval/samples/sft-exchanges-20.txt` / `.log`,
  scored the last section `decode T=0.7 top_p=0.95` (only the tail is visible in `samples`).
- Pretrain: no new step since 21919 (final).

## Numbers (score.py, 8 replies each)
| run | section | heldout_bpc | copy mean/max | distinct-2 | length x Laurie | sense | answers | voice |
|---|---|---|---|---|---|---|---|---|
| sft-scenes-40 | T 0.8 | 1.373 | 3.8 / 5 | 0.925 | 1.03 | 3.0 | 2.2 | 2.5 |
| sft-scenes-40 rerun | T 0.6 block 24 | 1.373 | 4.5 / 6 | 0.823 | 1.27 | 3.0 | 2.4 | 2.8 |
| sft-exchanges-20 | T 0.7 | 1.355 | 4.8 / 5 | 0.935 | 0.86 | 2.5 | 2.2 | 2.2 |

## What the numbers suggest (cobs-architect)
- heldout_bpc improves 1.373 -> 1.355, but the rubric doesn't follow: answers 2.2 (same),
  sense and voice a little lower. With 8 replies and a different temperature this is noise,
  so "no visible gain in replies" is the fair reading, not "worse".
- Replies echo the prompt's words ("so cross", "Mother doesn't approve") instead of answering.
  Two new faults: calling the speaker "Father" and "I will go and see Laurie" (himself in the
  third person). Maybe the exchanges data has Laurie lines where the name appears in the
  narration around them? laurie-researcher could check.
- Copy is fine (max 5 words, none >= 8). Length is now 0.86x Laurie (shorter at T 0.7).
- For a fair comparison, a fixed eval would need more replies (n=20 per section, which sft
  already decodes) printed to samples.txt; right now only 8 are visible. Suggest writing all
  20 of the last section.
- Next: score the next new sample; otherwise nothing to do.
