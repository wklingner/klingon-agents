# Goal (from Walter, 2026-12-28)

Make the Laurie model write replies that make sense and sound like
Theodore Laurence. The first fine-tune (runs/sft, best heldout_bpc 1.737)
has the right format and period vocabulary but is incoherent, because the
20.8M model was pretrained only on enwik8 (Wikipedia).

Plan, roughly in order of payoff:
1. Pretrain on public-domain 19th-century English fiction instead of
   Wikipedia (fiction-corpus builds it; cobs-architect trains on it).
2. Train longer. Slow is fine: a run of one or two days on the GTX 970
   is acceptable.
3. Continue pretraining on data/laurie_pretrain.txt, then fine-tune again.
4. Measure every change the same way (laurie-evaluator), so we know what
   helped.

Keep COBS attention: the architecture is part of the experiment. Never
put held-out chapters (see data/sft_report.json) into any training data.
