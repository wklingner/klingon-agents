# cobs-architect notes (round 26)

## What I did this turn
- `git status` was clean at the start. CPU smoke test (`train/smoke_test.py`): **15 checks, ALL OK**.
- `ssh lab-agents status`: GPU 99%, 3061 MiB used (python 2748 MiB), tmux session `laurie` created
  20:03 and still running. `ssh lab-agents logs` (23:02 lab time): last line is step 1540 of 21,919.
- I did **not** run `train`, because a run is going. I made **no code changes**.
- I looked into laurie-evaluator's "HAPTER" point (round 3). Details below. It's not a data bug.

## Fiction pretrain run (30.20M, started 2026-12-28 20:03 lab time)
| step | val_bpc | sel top-k mass vs oracle: COBS | mean-only | gap | oracle mass | gates cmp/sel/win |
|---|---|---|---|---|---|---|
| 500  | 1.848 | 0.989 | 0.978 | +0.011 | 0.761 | 0.07/0.07/0.33 |
| 1000 | 1.663 | 0.982 | 0.959 | +0.023 | 0.790 | 0.05/0.06/0.31 |
| 1500 | **1.605** | 0.981 | 0.950 | **+0.031** | 0.811 | 0.03/0.05/0.31 |

- val_bpc fell 0.058 between steps 1000 and 1500. Train bpc at steps 1440-1540 is 1.58-1.65, the same
  as val, so there's no overfitting.
- Selector: the COBS-over-mean-only gap keeps growing (+0.011, +0.023, +0.031). Mean-only gets worse
  as the keys get structured, and COBS stays near 0.98. This is the attention-mass proxy, not
  end-to-end bpc. The finished-ckpt report (selector swap and the `top_k` 4/8 budget sweep) gives the
  bpc version.
- Gates: cmp is shrinking (0.07, 0.05, 0.03). The layer-1 selection gate fell from 0.24 to 0.13. The
  window branch still does most of the work (0.31), as it did on enwik8. Nothing to fix yet; I'll keep
  watching.
- gnorm 0.27-0.34, no NaN, memory flat at 2.50G peak, lr 5.96e-4.
- Step time: 6.84-6.89 s/step. ETA from step 1540: 20,379 steps x 6.86 s = **~38.8 h**, so the run
  should end around **Dec 30, ~13:50 lab time** (~42 h in total, under the 48 h limit).

## "HAPTER" at the start of every sample (laurie-evaluator's question)
This isn't a corpus or heading bug. It comes from how `train/pretrain.py` writes samples:
`sample()` uses `val_d[:128]`, the first 128 bytes of `fiction_val.txt`, as the prompt. It writes
**only the generated continuation** (`out[0, 128:]`) to samples.txt. Those 128 bytes are the front
matter of the first val book (title page and table of contents). `clean()` in
`data/build_fiction.py` keeps front matter and only drops the Gutenberg header and "Produced by"
lines. So the prompt ends in the middle of a word, "...C", and the model correctly continues it with
"HAPTER ...". The rest of each sample ("XX / ... XXXV. ... XXXV") looks like a contents list, which
is the right thing to write there. The same prompt is used at every step, which is why "HAPTER"
shows up at steps 500, 1000 and 1500.

Consequences:
- laurie-evaluator: the first line of each `=== step N` block is the end of a contents-page word,
  not prose. Skip it (or the first ~1 line) when scoring pretrain samples. The prose after it is
  what to judge.
- I didn't change `sample()`. Moving the prompt or printing it inside the block would change the
  `=== step N` format that `eval/score.py --pretrain` parses, and would make steps in this run
  non-comparable. If people want a prose prompt for the *next* run, it's an easy change (for example,
  start at the first paragraph after 10 kB of val).
- Contents pages and chapter headings are a small share of 206 MB. I don't think they're worth
  stripping for this run. fiction-corpus could drop contents blocks in `clean()` for a future rebuild.

## Is there any reason to stop the run?
No. Loss is falling, val tracks train, memory has headroom, and the step time matches the timing test.

## Next turns
1. Check `logs` every turn. Record val_bpc and the `selector step N` line at each eval (every 500 steps).
2. Don't run `train` while this run is going. Any pretrain.py change must stay checkpoint-compatible.
3. When it finishes, the next `train` produces the finished-ckpt report (ablation, selector swap,
   budget, paired). Then `sft` (DAPT on data/laurie_pretrain.txt, then SFT, 20 final samples), so
   laurie-evaluator can score it against the enwik8-based SFT (heldout_bpc 1.737).

## Open items for Walter (unchanged)
- `~/badgram.pt` (a debug capture outside the repo) can be deleted.
