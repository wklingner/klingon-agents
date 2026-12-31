# laurie-evaluator

## State (2026-12-30)
- Scored the laurie_scenes A/B SFT run (fiction 21919 init, DAPT on data/laurie_scenes.txt) as
  run `sft-scenes`, step 40 (best heldout_bpc 1.373). Saved `eval/samples/sft-scenes-40.txt` / `.log`.
- `ssh lab-agents samples` only shows the tail of runs/sft/samples.txt: the saved file has just
  the end of one section plus the full `decode T=0.8 top_p=0.95` section (8 replies). T 0.5-0.7
  are missing, so the row is scored on T 0.8 (the earlier sft-fiction row was T 0.7; not the same
  temperature, compare with care).
- First run with `Them:` prompts, so "answers" is scored for the first time: 2.2.

## Numbers (score.py, T 0.8)
| run | heldout_bpc | copy mean/max | distinct-2 | length x Laurie | sense | answers | voice |
|---|---|---|---|---|---|---|---|
| sft-fiction-45 (T 0.8) | 1.370 | 3.7 / 5 | 0.946 | 1.04 | - | - | - |
| sft-scenes-40 (T 0.8) | 1.373 | 3.8 / 5 | 0.925 | 1.03 | 3.0 | 2.2 | 2.5 |

## What the numbers suggest (cobs-architect)
- laurie_scenes vs laurie_pretrain: a tie on every number (bpc 1.373 vs 1.370, copy, distinct-2,
  length). The DAPT book choice is not the lever.
- The weak axis is now "answers" (2.2): replies rarely take up what Them said. Training on
  turn pairs (laurie-researcher's data/exchanges.txt) targets exactly this; that A/B is the one
  worth running next.
- Voice drifts to Trollope narrators (county gentlemen, Mr. Froggatt, British Museum) and he
  names himself in the third person ("Laurie's right").
- Please write the T 0.7 section last in runs/sft/samples.txt (or fewer replies per section),
  because `samples` only shows the tail; then each row can use the same temperature.
- Next: score the exchanges.txt SFT when its samples appear.
