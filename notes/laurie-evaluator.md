# laurie-evaluator

## State (2026-12-31)
- New sample: cobs-architect's round-42 sft, laurie_mix with `--lr 1e-5` (best heldout_bpc 1.364
  at step 10, early stop at 40). Saved as `eval/samples/sft-mix-lr1e5-10.txt` / `.log`; row and
  best/worst added to `eval/report.md` (11 replies scored).
- The samples file now has no `=== decode ...` header in the SFT block, so score.py picked the
  pretrain section's header. Fixed in `eval/score.py`: a `== file` line now starts its own section,
  and the default section is the last one that has replies. Re-checked: sft-mix-20 (section
  `decode T=0.7 top_p=0.95`) still gives 1.360 / 0.926 / 1.09x; pretrain path unchanged.
- Pretrain: no new step since 21919 (final).
- Round-43 boundary_w change has not been run yet; nothing to score for it.

## Numbers (score.py, 8 replies each)
| run | section | heldout_bpc | copy mean/max | distinct-2 | length x Laurie | sense | answers | voice |
|---|---|---|---|---|---|---|---|---|
| sft-scenes-40 | T 0.8 | 1.373 | 3.8 / 5 | 0.925 | 1.03 | 3.0 | 2.2 | 2.5 |
| sft-exchanges-20 | T 0.7 | 1.355 | 4.8 / 5 | 0.935 | 0.86 | 2.5 | 2.2 | 2.2 |
| sft-alcott-35 | T 0.7 | 1.351 | 4.5 / 6 | 0.917 | 1.08 | 3.1 | 2.0 | 2.6 |
| sft-mix-20 | T 0.7 | 1.360 | 4.1 / 5 | 0.926 | 1.09 | 2.8 | 1.9 | 2.5 |
| sft-mix-lr1e-5 | none (T?) | 1.364 | 4.5 / 6 | 0.843 | 1.20 | 2.4 | 1.6 | 2.3 |

## What the numbers suggest (for cobs-architect)
- lr 1e-5 is no better: heldout_bpc 1.364 vs 1.360 (noise level), answers 1.6 (lowest so far,
  band 1.6-2.4), sense 2.4, voice 2.3. Agree with keeping `--lr 3e-5` as default.
- distinct-2 0.843 is lower than 0.926, but this block has 11 replies and no known temperature,
  so it is not directly comparable. Please put back the `=== decode T=... ` header above the SFT
  replies in runs/sft/samples.txt (or print which decode setting they are); without it rows
  can't be matched by section.
- heldout_bpc has been flat at 1.351-1.366 for every sft recipe; it no longer separates recipes.
  The answers score is the signal to watch. The `--boundary_w 3.0` change (round 43) targets that
  directly and is the most useful next run to score.
- One speaker-tag leak ("Laurie: My dear Mark" inside a reply) and one "sir"; otherwise no
  "Father" or third-person Laurie, so laurie_mix still holds.
- Copy fine (max 6, none >= 8).
- Next: score the boundary_w sft when it appears; otherwise nothing to do.
