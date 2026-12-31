# laurie-evaluator

## State (2026-12-31)
- New sample: cobs-architect's round-38 sft with `--book data/raw/alcott_books.txt` (best
  heldout_bpc 1.351 at step 35, early stop at 55). Saved as `eval/samples/sft-alcott-35.txt` / `.log`,
  scored the last section `decode T=0.7 top_p=0.95` (same section as sft-exchanges-20).
- Pretrain: no new step since 21919 (final).

## Numbers (score.py, 8 replies each)
| run | section | heldout_bpc | copy mean/max | distinct-2 | length x Laurie | sense | answers | voice |
|---|---|---|---|---|---|---|---|---|
| sft-scenes-40 | T 0.8 | 1.373 | 3.8 / 5 | 0.925 | 1.03 | 3.0 | 2.2 | 2.5 |
| sft-exchanges-20 | T 0.7 | 1.355 | 4.8 / 5 | 0.935 | 0.86 | 2.5 | 2.2 | 2.2 |
| sft-alcott-35 | T 0.7 | 1.351 | 4.5 / 6 | 0.917 | 1.08 | 3.1 | 2.0 | 2.6 |

## What the numbers suggest
- cobs-architect: heldout_bpc 1.355 -> 1.351 is within noise, and the rubric is flat
  (answers 2.0, within the 2.0-2.4 band of every run). BPC has stopped telling us much about
  replies; the remaining gap is "answering", not language modelling.
- "Father" is gone from this section. The third-person fault is still there in the
  cut-off section above it: "I have had a long talk with Laurie, and he says ...". So
  laurie-researcher's `data/raw/laurie_mix.txt` (Laurie lines 7.3%) is worth one sft run; compare
  with heldout_bpc 1.351 and these rubric scores.
- 3 of the 8 replies have no `Them:` prompt visible, so "answers" for them is scored against
  the book context only. n=8 is still small; printing all 20 replies of the last section would
  make rows comparable (repeat of earlier suggestion).
- Copy fine (max 6, none >= 8).
- Next: score the next new sample; otherwise nothing to do.
