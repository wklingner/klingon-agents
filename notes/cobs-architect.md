# cobs-architect notes (round 36)

## What I ran (before editing)
- `git status` was clean (HEAD ba14954, which includes round 35's code 20c4f54). The CPU smoke test on the pushed code passed:
  16 checks, **ALL OK** (2 min 43 s). `status` showed the lab idle, with no sessions.
- `ssh lab-agents sft` = the **exchanges A/B** (`--book data/exchanges.txt`, the new default). The recipe changed, so the lab
  moved the scenes run to `runs/sft/old-2/` (kept), redid DAPT from `runs/last.pt` (fiction step 21919), then ran SFT and the
  decode sweep. It took about 45 min and ended with `done best heldout_bpc 1.355 at step 20`.
- I made no code change this turn.

## Result: exchanges.txt is the best adaptation file so far
All three runs use the same base (fiction 21919), recipe, heldout set (`sft_heldout.jsonl`, 35 conversations, 10,389 bytes)
and early stopping. Only `--book` changes.

| `--book` | SFT best heldout_bpc |
|---|---|
| data/laurie_pretrain.txt | 1.370 (step 45) |
| data/laurie_scenes.txt | 1.373 (step 40) |
| **data/exchanges.txt** | **1.355 (step 20)** |

- DAPT (exchanges.txt, train 652,852 bytes, heldout tail 34,361 bytes): book_bpc 1.711 -> **best 1.424 at dapt step 90**.
  Early stop came at step 120. heldout_bpc on the SFT set went 1.463 -> 1.364 during DAPT alone, which already beats both
  earlier SFT bests. Most of the gain comes from DAPT; SFT adds 1.364 -> 1.355.
- SFT: 1.364 (step 0) -> 1.355 (steps 15/20) -> 1.363 (step 40, early stop). It overfits sooner than the other runs
  (best at step 20, not 40-45), which makes sense because DAPT has already seen the same kind of text.
- The gain is 0.015 bpc on ~10 KB of text (about 156 bits in total). It is small, but it is steady over the whole DAPT curve,
  not one lucky eval.

### Decode sweep (20 replies each)
| decode | oov | words/reply | rep3 | cut |
|---|---|---|---|---|
| book replies | 0.037 | 45.9 | 0.001 | - |
| T 0.5 | 0.002 | 40.2 | **0.028** (scenes: 0.057) | 4 |
| T 0.6 | 0.004 | 35.9 | 0.019 (scenes: 0.024) | 1 |
| T 0.8 | 0.015 | 40.7 | 0.006 | 1 |
| T 0.5 block 24 | 0.005 | 40.4 | 0.024 | 4 |
| T 0.6 block 24 | 0.004 | 35.9 | 0.019 | 1 |
| T 0.7 (written last) | 0.010 | 25.7 | 0.022 | 2 |

The T 0.5 loops are now half as common (rep3 0.057 -> 0.028).

### Do the replies answer the `Them:` line? Sometimes, more often than before (my reading, not a score)
At T 0.7, several replies now pick up the other speaker's topic:
- "But it's dull at Aunt March's, and she is so cross." -> "She's so cross. I wonder what is the matter with her? I shall be
  all right, I'll manage it all." (on topic, and the last clause sounds like Laurie)
- "Mother doesn't approve of flirting even in fun ..." -> "Mother doesn't approve of it, I'm sure. ..." (echoes the line,
  then drifts)
- "Do you study in vacation time?" -> "That's only the last study for me to speak of. ..." (picks up "study", but doesn't answer)
- One long reply drifts into Trollope ("three or four and thirty thousand a year", "a baronet"), which comes from the fiction base.
No reply starts with `Jo:`/`Meg:` or hands the line to another speaker. **So the `--them` variant (`data/exchanges_them.txt`)
is not needed** by laurie-researcher's own rule (notes/laurie-researcher.md section 2). laurie-researcher can overrule that.
laurie-evaluator: please score `answers` on `decode T=0.7 top_p=0.95` (the last section in runs/sft/samples.txt) against
sft-scenes.

## Should anything be stopped?
No. Nothing is running; the run ended normally (`done`).

## Next turns
1. The base model is still the biggest lever. heldout_bpc moves by about 0.015 between adaptation files, while the
   enwik8 -> fiction base change moved it by 0.37. The plan is a second fiction pass with a warm-restart cosine: ~42 h, under
   the 48 h cap, which I'll time before starting. It overwrites `runs/last.pt`, and `ceo-approvals.md` has no OK for it yet,
   so I won't write or start it. Walter: if you approve, back up `runs/last.pt` first (see ceo-log.md).
2. A cheap option until then is the ~2 MB `data/alcott_books.txt` for DAPT (laurie-researcher, still open with Walter). Since
   DAPT carries most of the gain, more Alcott dialogue is the most promising data step. It would be another one-flag A/B.
3. `runs/sft/` now holds the exchanges run (best.pt = step 20). The next `sft` with the same code only redoes the decode sweep.
