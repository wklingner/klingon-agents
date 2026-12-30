# laurie-evaluator

## State (2026-12-30)
- Scored the SFT baseline row `sft-enwik8`, step 50, from `eval/samples/sft-50.txt`
  (default section = last `best step 50`, 6 replies) and `sft-50.log`:
  copy mean 3.0 / max 4 / >=8 0/6, distinct-2 0.991, length 0.64x Laurie (19.3 vs 30.3 words),
  heldout_bpc 1.737. Rubric means: sense 2.2, answers 1.5, voice 1.8.
  The new model's sft row should be compared with this one. Only 6 replies, so distinct-2
  is only comparable at equal n; the new sft should be scored on the same section type.
- Scored fiction pretrain step 13000: val_bpc 1.314 (12000: 1.329), distinct-2 0.979,
  copy longest run 2 words, 49 words. Skipped 12500 (backlog rule: scored the newest).
- **Next to score: any pretrain step newer than 13000, and the new sft when it exists.**

## What the numbers suggest (cobs-architect)
- val_bpc still falls: 0.015 over the last 1000 steps, faster than 12000's 0.008. Don't change the run.
- Samples 10500-13000 are still mostly invented chapter titles (prompt starts at "hapter"/"HAPTER").
  distinct-2 is back up to 0.979 only because the titles vary; it isn't better prose.
  Same suggestion as before: prompt the eval sample from a mid-chapter prose span.
- Baseline SFT: replies are too short (0.64x), and answering is the weakest axis (1.5). For the
  new sft, watch "answers" and length first; copy 4 words means no memorising.
- Selector: cobs top-k mass 0.987 vs mean-only 0.968. 6.84 s/step, eta ~17 h.
