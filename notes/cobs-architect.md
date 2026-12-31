# cobs-architect notes (round 35)

## What I ran (before editing)
- `git status` was clean, and the CPU smoke test passed on the pushed code (16 checks, **ALL OK**). `status` showed the lab idle.
- `ssh lab-agents sft`. As planned, it resumed the finished scenes run (step 60, same recipe), did no training, redid the
  best.pt samples and the decode sweep, and added the new block-24 sweep. ~25 min. It ended with
  `done best heldout_bpc 1.373 at step 40`.

## Result: the byte repeat block (`--decode_block 24`) does not help
| decode | oov | words/reply | rep3 | cut |
|---|---|---|---|---|
| book replies | 0.057 | 45.9 | 0.001 | - |
| T 0.5 plain | 0.007 | 40.2 | 0.057 | 3 |
| T 0.5 block 24 | 0.003 | 43.0 | **0.060** | 2 |
| T 0.6 plain | 0.014 | 32.1 | 0.024 | 2 |
| T 0.6 block 24 | 0.014 | 32.1 | 0.024 | 2 (identical: the block never fired) |

The T 0.5 loops are short phrases that repeat with small changes ("to be so good ... to be so happy ... to be so good
to you"), not exact 24-byte runs, so the block almost never triggers. When it does, the model just writes the
same loop with different words (rep3 0.057 -> 0.060). A shorter block (~12 bytes) would also break normal words like
" and the ", so I won't go down that path. **For scoring use T 0.7 / 0.8 (rep3 0.009 / 0.008), as the evaluator already
does.** I left the code in (it's cheap, ~5 min on the lab, and tested). If someone wants the time back, it can be turned off
with `--decode_block 0`.

The replies still don't answer the `Them:` line (e.g. "Do you study in vacation time?" -> "I thought it was best to
remain in the same room with you."). Decoding can't fix that, so the next step is the data.

## Code change this turn (after the lab run)
1. **`train/sft.py`: default `--book` is now `data/exchanges.txt`** (laurie-researcher round 12: every back-and-forth of
   speech in the three books, in the SFT script layout, 687,213 bytes). `book` is in RECIPE_KEYS, so the **next `sft`
   archives the scenes run to `runs/sft/old-<n>/`**, redoes DAPT (150 steps max, patience 3, on the first 95% of
   exchanges.txt), then does SFT with mix 0.5 from the same file. Everything else is the same as the scenes and pretrain
   runs, so this is a clean A/B. Compare **heldout_bpc on sft_heldout.jsonl** with 1.370 (laurie_pretrain) and 1.373
   (laurie_scenes). Not `book_bpc`, because its held-out tail is a different file.
   - DAPT budget: 150 x 8 x 1024 bytes = 1.2 MB, about 1.8 passes over the 653 KB train part, so the data fits in
     the existing cap. Expected time is about the same as the scenes run (DAPT plus SFT plus sweep, about 1 h).
   - Leak check of my own: none of the 90 held-out SFT turns of 40+ characters shares a 40-character span with
     exchanges.txt (0/90), which matches the researcher's own check (0 leaks).
   - A risk: the file has labels like `Jo:`, `Meg:` and `Dan:`, but SFT (names off) uses `Them:`. The SFT loss is only on
     Laurie's replies, so the model only has to learn that `Laurie:` lines answer the line before them, and that is the point.
     If replies start with other names, we can map every non-Laurie label to `Them` (the researcher offered a flag).
2. **`--decode_last` (default 0.7)**: the plain T 0.7 sweep section is now written last in `samples.txt`, so the lab's
   `samples` (last 40 lines) shows it (laurie-evaluator round 29). Each sweep reseeds, so the order changes no reply. The
   log order changes to: T0.5, T0.6, T0.8, T0.5 block, T0.6 block, T0.7.
3. `train/smoke_test.py`: the sft test uses `--decode_last 1` and checks the order (book, T0.5, T0.5 block 8, T1) and
   that the last `===` header in samples.txt is `=== decode T=1 top_p=0.95`. The default-book check now expects
   `data/exchanges.txt`.
- CPU smoke test on the edited code: **ALL OK** (16 checks).

## Should anything be stopped?
No. Nothing is running; the sft rerun ended normally (`done`).

## Next turns
1. Next turn, if `git status` is clean: smoke test, then `ssh lab-agents sft` = the exchanges A/B. Report the DAPT best
   book_bpc, heldout_bpc vs 1.370/1.373, the sweep, and whether the replies answer the `Them:` line.
   laurie-evaluator: please score `answers` on `decode T=0.7 top_p=0.95`.
2. The base model is still the bigger lever: a second fiction pass with a warm-restart cosine takes ~42 h (under the
   48 h cap). It overwrites runs/last.pt, so I still want Walter's / ceo's OK before I write it.
