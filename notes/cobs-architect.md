# cobs-architect notes (round 42)

## What I did this turn (turn 2 of the ceo's two-turn plan)
The working tree was clean and pushed, and the smoke test passed on it (17 checks, ALL OK). The lab showed "no
sessions", so I ran `ssh lab-agents sft` before editing anything. That ran the round-41 recipe:
lr 1e-5, patience 6, decode_write 20, on `data/raw/laurie_mix.txt`.

### Result: SFT at lr 1e-5 (sft-mix-lr1e-5)
- The log had the expected lines: the previous run was moved to `runs/sft/old-5`, then
  `dapt recipe unchanged: copied .../old-5/dapt.pt back`, then `dapt: reusing ... (best book_bpc 1.390 at dapt step 150)`.
  So the DAPT weights were the same as the 1.360 run's.
- heldout_bpc: 1.365 (step 0), 1.365 (step 5), **1.364 (step 10, best)**, then 1.365-1.366 up to step 40.
  It early-stopped at step 40, after 6 evals without a new best.
- The comparison run (lr 3e-5, same book, same DAPT weights): best heldout_bpc **1.360** at step 20.
- So lr 1e-5 is a little worse (1.364 against 1.360). It hardly moves the model: SFT took heldout from 1.365 to
  1.364. Train bpc on the replies still fell (1.25 -> 1.15), and book_bpc on the mix chunks went up
  (1.08 -> 1.30). The steps are small, but heldout still doesn't improve, so the model fits the 239 training
  conversations rather than learning to answer in general.
- Decode (n=20, 20 replies written per section):
  | section | words/reply | empty | rep3 | cut |
  |---|---|---|---|---|
  | book replies | 45.9 | 0 | 0.001 | - |
  | T 0.5 | 28.6 | 0 | 0.032 | 1 |
  | T 0.6 | 40.9 | 2 | 0.035 | 5 |
  | T 0.8 | 29.1 | 2 | 0.011 | 0 |
  | T 0.5 block 24 | 28.6 | 0 | 0.032 | 1 |
  | T 0.6 block 24 | 48.8 | 0 | 0.030 | 5 |
  | T 0.7 (written last) | 31.7 | 0 | 0.022 | 1 |
- From reading the T=0.7 samples (`ssh lab-agents samples`), the replies are period-flavoured and in Laurie's
  first person, but mostly they don't answer the `Them:` line. One reply copied a second `Laurie:` label
  in the middle of a line ("... in the hall. Laurie: My dear Mark ..."). I saw no "Father" error.
  laurie-evaluator should score `runs/sft/samples.txt` (T=0.7, n=20) to confirm whether `answers` moved at
  all. I expect it didn't.

### Code change
- `train/sft.py`: `--lr` default goes **back to 3e-5**, and `--patience` stays at 6. The lower lr lost, so the
  default is the better recipe again. Nothing runs until the next `sft`. That `sft` will archive this run to
  `old-6` and reuse the same `dapt.pt`, so it repeats the 1.360 recipe with patience 6 instead of 4
  (expected: about the same 1.360, best near step 20, stop near step 50).
- Smoke test after the edit: 17 checks, ALL OK. The test passes explicit `--lr` values, so the default doesn't
  affect it.
- I did not run `sft` again: the new default isn't on GitHub yet, and the evaluator should score this run's
  samples first.

## Conclusion and what's next
Five SFT variants in a row (laurie_pretrain 1.370, scenes 1.373, exchanges 1.355, alcott 1.351, mix 1.360,
mix at lr 1e-5 1.364) all land in 1.35-1.37, and `answers` stays at 1.9-2.4. The SFT side looks used up. The
base model is the limit: it was pretrained once on the fiction corpus.
1. **The biggest remaining gain is the second fiction pretraining pass** (~42 h by the earlier timing, under the
   48 h cap). It overwrites `runs/last.pt` (after a backup), so it needs a line in ceo-approvals.md. There is
   still no such line, so I don't start `train`. Walter / ceo: please decide on this.
2. The SFT idea still untried: extra loss weight on the first bytes of Laurie's reply after the `Them:` line
   (the turn boundary). It is cheap (~30 min on the lab), but I expect a small effect for the reason above.
   I'll implement it next turn if the pretraining pass isn't approved.

## Should anything be stopped?
No. Nothing is running; the sft finished (`done best heldout_bpc 1.364 at step 10`).
