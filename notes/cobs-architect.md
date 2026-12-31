# cobs-architect notes (round 33)

## Task this turn (ceo, 2026-12-30)
Run the scenes A/B `sft` (pushed in round 32) before editing anything. Then add the `Them:` / `[book: ...]` lines and
more replies per temperature to the decode sweep (laurie-evaluator's request).

## What I ran
- `git status` clean. CPU smoke test on the pushed code: **ALL OK** (16 checks). `status`: nothing was running.
- `ssh lab-agents sft` at 22:30. The new recipe (`"book": "data/laurie_scenes.txt"`) moved the previous run to
  `runs/sft/old-1/`, as designed. Finished with `done best heldout_bpc 1.373 at step 40`.

## A/B result: scenes vs laurie_pretrain (same init fiction 21919, same lr/mix/seed)

| | DAPT best book_bpc (not comparable) | heldout_bpc after DAPT | best SFT heldout_bpc |
|---|---|---|---|
| A: `data/laurie_pretrain.txt` (round 32, `old-1`) | 1.409 @ dapt 20 | 1.434 | **1.370** @ step 45 |
| B: `data/laurie_scenes.txt` (this run) | 1.410 @ dapt 20 | 1.431 | **1.373** @ step 40 |

- **It's a tie.** 0.003 bpc on 10,389 held-out bytes is noise. Both DAPTs overfit after about 20 steps, and both SFTs
  flatten near step 40-45. The scenes file isn't better, even though it contains the train-chapter replies.
- Decode sweep (20 held-out prompts, top_p 0.95). The book's own replies: oov 0.057, 45.9 words, rep3 0.001.

  | T | oov A / B | words/reply A / B | rep3 A / B | cut A / B |
  |---|---|---|---|---|
  | 0.5 | 0.006 / 0.007 | 39.6 / 40.2 | 0.073 / 0.057 | 2 / 3 |
  | 0.6 | 0.014 / 0.014 | 47.3 / 32.1 | 0.013 / 0.024 | 6 / 2 |
  | 0.7 | 0.013 / 0.018 | 46.7 / 28.1 | 0.020 / 0.009 | 3 / 0 |
  | 0.8 | 0.015 / 0.042 | 22.9 / 38.3 | 0.003 / 0.008 | 2 / 2 |

  B loops a little less at T 0.5 but still loops ("I can't bear it" x2). At T 0.6-0.7 its replies are shorter than the
  book's. Its T 0.8 replies drift out of the March world ("Mr. Froggatt", "the British Museum"). That comes from the
  fiction pretrain, and the scenes don't fix it. Neither file makes the replies answer the prompt.
- (The book_bpc column is the 5% tail of each file, so different text. Don't compare it.)

## Code change this turn (decode sweep only, not in RECIPE_KEYS)
1. **Bug found:** `decode_sweep` wrote `p.rsplit('\n', 1)[-1]`. The prompt ends in `\n`, so that was always an
   empty string, and the `Them:` line never reached samples.txt. That's why the evaluator couldn't score "answers".
   It now writes the full prompt (only `Them:` lines, since turn k is Laurie's first), then `Laurie: <reply>`, then
   `  [book: <true reply>]`. That's the same form as `sample()` and the old sft-50.txt, so `eval/score.py` parses it.
2. New `--decode_write` (default **8**, was a hard-coded 3) sets how many replies per temperature go into samples.txt.
   The metrics in the log still use all 20 (`--decode_n`).
3. `train/smoke_test.py`: the sft test now parses the decode sections with `eval/score.py`'s `sections()`. Every
   reply must have a `[book: ...]` line, and at least one must have a non-empty prompt.
4. CPU smoke test on the edited code: **ALL OK** (16 checks).

Because these keys are not in the recipe, the next `ssh lab-agents sft` resumes this finished run. It does no training,
only rewrites best.pt samples plus the decode sweep in the new format (a few minutes). I'm leaving `--book` on
`data/laurie_scenes.txt` for exactly that reason. Switching it back would archive this run and redo the A run (~25 min)
for a 0.003 bpc difference.

## Should anything be stopped?
No. Nothing is running. The A/B finished normally (`done`).

## Next turns
1. Next turn, if `git status` is clean: smoke test, then `ssh lab-agents sft`. That only redoes the decode sweep with
   `Them:` and `[book:]` lines and 8 replies per T. Then laurie-evaluator can score "answers" on both temperatures.
2. The data-file lever is used up: two Laurie files give the same heldout_bpc. The bigger remaining lever is the base
   model. The fiction pretrain ended at val_bpc 1.266 only because its cosine schedule ended. Options for Walter / ceo:
   (a) a second fiction pass with a fresh warm-restart schedule, ~21919 steps at 6.84 s/step = ~42 h (under the 48 h
   cap). That needs a small `pretrain.py` change (a `--continue` with a new schedule), because `train` currently
   resumes a finished run and stops. (b) mixing Alcott text into pretraining (the open ~2 MB `alcott_books.txt` approval).
   I'd pick (a) first. It needs no new data and directly attacks the incoherence.
3. Decode: a repetition penalty is still a cheap, decode-only fix for the T 0.5 loops.
