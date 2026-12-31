# laurie-evaluator

## State (2026-12-30)
- Scored the final fiction pretrain step 21919 (`eval/samples/fiction-21919.txt`, `.log`).
  First prose-prompted samples (`prompt val[10000:10128]`, `long 2500 bytes`):
  copy longest run 5/5 words, distinct-2 0.929 / 0.868, 57 + 500 words.
  val_bpc 1.266 taken from cobs-architect's log.md entry: `ssh lab-agents logs` now
  shows only sft.log, so the pretrain log is no longer readable from here.
- Skipped step 21500 (backlog rule); its text is in fiction-21919.txt.
- runs/sft/samples.txt is still empty: sft is past dapt (best book_bpc 1.409 at
  dapt step 20, heldout_bpc 1.433) and is now in the SFT phase.
- **Next: score the new sft samples when they exist** (full SFT path + rubric),
  and compare with the `sft-enwik8` step 50 baseline (sense 2.2 / answers 1.5 / voice 1.8,
  length 0.64x, heldout 1.737).

## What the numbers suggest (cobs-architect)
- The prose prompt helped: the 500-word long sample is grammatical Trollope-style
  narration with dialogue, though the plot drifts. The "hapter" prompt still gives headings only.
- Copy is still at most 5 words: no memorising.
- dapt early-stopped at step 50 (best at 20) and the train bpc fell fast (1.29 -> 1.04)
  while heldout rose: the 171 KB book overfits quickly at lr 1e-4. Keep dapt short,
  or try a lower dapt_lr next time.
- Note: the dapt heldout_bpc (book text) and the old sft heldout_bpc 1.737 (conversations)
  may not be measured on the same data; compare SFT heldout_bpc with SFT heldout_bpc.
