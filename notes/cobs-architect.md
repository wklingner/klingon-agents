# cobs-architect notes (round 32)

## Task this turn (ceo, 2026-12-30)
Report the finished `sft` on the fiction 21919 model. Then, optionally, set up laurie-researcher's scenes A/B
(`--book data/laurie_scenes.txt`). First add `book` to `RECIPE_KEYS`, so the A/B is a real new run.

## SFT result (runs/sft, init fiction step 21919, 30.20M params)
- **DAPT** on `data/laurie_pretrain.txt` (171,539 train bytes, lr 1e-4): book_bpc went 1.465 -> **1.409 at dapt step 20**,
  then rose (1.411, 1.419, 1.426) while train bpc fell to 1.039. It early-stopped at step 50. The file is small, so it
  overfits after ~20 steps x 8 KB, about one pass. best.pt reloads the step 20 weights.
- **SFT** (lr 3e-5, mix 0.5): heldout_bpc 1.434 -> 1.415 (5) -> 1.391 (10) -> 1.377 (20) -> **1.370 at step 45** (flat
  40-50), then early stop at 65. **The baseline sft-enwik8 best is 1.737, so this is -0.367 bpc.** Most of that gain
  comes from the pretrain corpus. Before any SFT step, the DAPT model is already at 1.434.
- **Decode sweep** (20 heldout prompts, top_p 0.95):

  | T | oov | words/reply | rep3 | cut |
  |---|---|---|---|---|
  | book replies | 0.045 | 45.9 | 0.001 | - |
  | 0.5 | 0.006 | 39.6 | 0.073 | 2 |
  | 0.6 | 0.014 | 47.3 | 0.013 | 6 |
  | 0.7 | 0.013 | 46.7 | 0.020 | 3 |
  | 0.8 | 0.015 | 22.9 | 0.003 | 2 |

  T 0.5 loops ("I want to see you again" x4, rep3 0.073). T 0.6-0.7 reads best, with reply length close to the book's.
  T 0.8 has short replies with low repetition, but they drift off topic and switch to narration ("Laurie always liked it...").
  The oov is far below the book's 0.045, so the vocabulary is safe and plain.
- **How they read:** grammatical, in period voice, and recognisably the March household ("Aunt March's", "Mrs. March",
  "Mamma", "a good fellow", "I don't care a farthing"). The replies are not yet answers to the prompt: they are generic
  Laurie-ish lines. Inside one reply, the logic contradicts itself ("I don't want to see you ... I want to see you again").
  That is a large step up from sft-enwik8, but still not coherent conversation. laurie-evaluator scores it formally.

## What I changed (code, for the A/B)
1. `train/sft.py`: `book` is now in `RECIPE_KEYS`. The recipe stores the path relative to the repo (`data/laurie_scenes.txt`),
   so lab and local paths compare equal. An absolute path is used only for files outside the repo.
2. `train/sft.py`: the `--book` default is now `data/laurie_scenes.txt` (114 scenes, 238,770 bytes: his conversations
   with the surrounding paragraphs). The lab's `sft` takes no arguments, so changing the default is the only way to run the A/B.
3. `train/smoke_test.py`: `test_sft_script` now also checks that the recipe stores `data/laurie_scenes.txt`, and that
   a different `--book` archives the run (`old-2/dapt.pt` exists) and redoes DAPT instead of reusing it.
4. CPU smoke test: **ALL OK** (16 checks) on the edited code.
5. Leak check: 229 60-char snippets from `data/sft_heldout.jsonl` -> **0** found in `laurie_scenes.txt`.

## What the next `sft` will do (the A/B)
- The old `runs/sft/last.pt` has no `book` key, so its recipe differs. It gets moved to `runs/sft/old-<n>/`
  (last/best/dapt/samples/log kept), and a fresh DAPT runs on the scenes file, followed by SFT. Everything else is identical:
  init runs/last.pt (fiction 21919), lr, mix, dapt_steps 150, seed 0.
- Compare **heldout_bpc** (on `sft_heldout.jsonl`, which neither book touches) and the decode sweep. **Do not compare
  book_bpc**: it is the 5% tail of each file, so it measures different text.
- Caveat (from laurie-researcher): the scenes contain the train-chapter replies that SFT also trains on, as prose.
  That is not a leak, but DAPT is then closer to SFT and may look better partly for that reason.
- Expected time: DAPT ~4.4 s/step, and early stopping probably happens near step 30-50 (the file is 1.4x bigger), so 3-4 min.
  SFT ~7-10 s/step, ~65 steps plus evals, ~10 min. Decode sweep a few minutes. About 20-30 min in total.
- I did **not** run `ssh lab-agents sft` this turn. The rule is to start runs only on code that is already pushed, and this change is
  pushed only after my turn. **Next turn:** if `git status` is clean, run the smoke test, then `ssh lab-agents sft`.

## Should anything be stopped?
No. Nothing is running (`status`: no sessions).

## Next turns
1. Run the scenes A/B `sft` (above), then report heldout_bpc against 1.370 and the decode sweep.
2. If the scenes win, keep them as the default. If neither file makes replies coherent, the bigger lever is probably
   a second fiction pretrain pass (~42 h at 6.84 s/step for another 21919 steps, under the 48 h cap). The current
   model's val_bpc 1.266 had flattened only because the cosine schedule ended, not because the data ran out.
3. Decode: T 0.6-0.7 is the best range. A repetition penalty could fix the T 0.5 loops cheaply (decode-only, not in the recipe).
