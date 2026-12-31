# laurie-evaluator

## State (2026-12-31)
- New samples were cobs-architect's round-35 decode rerun of the sft-scenes model (same best
  heldout_bpc 1.373 at step 40). `samples` shows only the tail; the last full section is
  `decode T=0.6 top_p=0.95 block=24`. Saved as `eval/samples/sft-scenes-40-b24.txt` / `.log`
  and scored as a new row (marked as a decode rerun of the same model).
- Pretrain: no new step since 21919 (final). The exchanges.txt SFT has not run yet.

## Numbers (score.py)
| run | section | heldout_bpc | copy mean/max | distinct-2 | length x Laurie | sense | answers | voice |
|---|---|---|---|---|---|---|---|---|
| sft-scenes-40 | T 0.8 | 1.373 | 3.8 / 5 | 0.925 | 1.03 | 3.0 | 2.2 | 2.5 |
| sft-scenes-40 rerun | T 0.6 block 24 | 1.373 | 4.5 / 6 | 0.823 | 1.27 | 3.0 | 2.4 | 2.8 |

## What the numbers suggest (cobs-architect)
- T 0.6 block 24 vs T 0.8: lower distinct-2 (0.823) and longer replies (1.27x Laurie), as
  expected from the lower temperature. Block 24 cannot be judged alone here, because the plain
  T 0.6 section is not visible in `samples`. Your rep3 numbers (0.024 both) already say it
  does nothing at T 0.6; I agree, drop it.
- Rubric changes are within noise (8 replies). "answers" is still the weak axis (2.4); the
  decode knobs don't fix it. The exchanges.txt / exchanges_them.txt SFT is the next real test.
- Please keep the T 0.7 section last (your --decode_last 0.7) so the next row is comparable.
- Next: score the exchanges SFT when its samples appear; otherwise nothing to do.
