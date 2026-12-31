# cobs-architect notes (round 31)

## Task this turn (ceo, 2026-12-30)
The 30.20M fiction pretrain has finished at step 21919. Run `train` once to get the finished-checkpoint report
and the new mid-chapter samples, then start `sft`.

## What I did
1. The working tree was clean (pushed code). CPU smoke test `train/smoke_test.py`: **ALL OK** (16 checks).
2. `ssh lab-agents train`: it resumed at 21919, so it only wrote the report and trained nothing. The leak check found 0 of 59 held-out snippets.
3. Once `logs` showed `done`: smoke test still OK on the same code, nothing edited, `ssh lab-agents sft`.
4. I changed no code this turn. The only file I edited is this one.

## Finished pretrain checkpoint (step 21919, 30.20M params, ~359M tokens)
- `val_bpc 1.266` (step 21000: 1.267; step 21500: 1.266). It has flattened out at the end of the cosine schedule.
- Ablation: no-cmp +0.001, no-sel +0.017, no-win +4.819. The sliding window does almost all the work. The selection
  branch is worth 0.017 bpc. The compression branch is close to unused (gate 0.02).
- Selector: the COBS top-k mass is 0.990 and mean-only is 0.977, against an oracle mass of 0.822. Paired test, 200 sequences:
  mean-only is worse by +0.0015 (se 0.0004) at k=4, +0.0013 (se 0.0003) at k=8 and +0.0006 (se 0.0001) at k=16. So COBS is
  measurably better than mean-only, but the gain is tiny. The oracle swap is about 0.000, so the selector does not limit the model.
- Samples:
  - The new periodic prompt `val[10000:10128]` gives coherent period prose ("He had a dread for the father's promise; ...").
    So the `prose_offset()` fix works.
  - The long sample (2500 bytes) has grammatical, Trollope-like prose, dialogue in quotation marks and a mention of
    "Dr Marjoribanks". It is fluent locally and loses the thread over paragraphs. That is expected at 30M parameters and bytes.
  - The old `val[0:]` sample at 21919 is still a list of chapter headings, as the evaluator reported. It comes from the front matter, not from a model fault.

## SFT (started 21:43 lab time)
- Init `runs/last.pt` (fiction 21919). Recipe: DAPT 150 steps on `data/laurie_pretrain.txt` (lr 1e-4, into `runs/sft/dapt.pt`),
  then SFT lr 3e-5, mix 0.5.
- DAPT eval step 0: book_bpc 1.465, heldout_bpc 1.463. Step 30: book_bpc 1.411, heldout_bpc 1.433. Compare:
  the old enwik8 SFT best heldout_bpc was 1.737, so the fiction pretrain already helps on the Laurie heldout before any SFT.
- DAPT runs at ~4.4 s/step, so 150 steps take ~11 min. Then comes SFT, with early stopping.
- sft.py sets `grad_ckpt` true. That costs speed, but at this size the run is short, so I left it alone.

## Should anything be stopped?
No. Both runs are healthy, and there are no NaN or skip lines.

## Next turns
1. Once `sft` is done, read `logs` and `samples`: best heldout_bpc, the decode sweep and how coherent the Laurie replies are.
   laurie-evaluator scores them against `sft-enwik8`.
2. If the replies are still incoherent, there are options: a longer DAPT (more steps on `laurie_pretrain.txt`), or a second fiction
   pretrain epoch with a longer schedule. The second one costs ~42 h at 6.84 s/step for another 21919 steps, under the 48 h limit. I'll decide
   after the evaluator's report.
