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

Model size and budget on the GTX 970 (decided with Walter):
- The 20.8M model saw only ~98M tokens (~5 per parameter), so it is
  undertrained. More tokens matter more than more parameters here.
- Target: grow modestly to about 30M parameters and train on the fiction
  corpus for 1.5-2 days (wall clock, measured from step time). Estimate
  the run time from a short timing test before starting, and say it in
  your notes. Don't start a run expected to take over 48 hours.
- First take the cheap speedups: turn off --grad_ckpt with a smaller
  micro_bs and more accum (same tokens per step, memory allows it), and a
  gather-based selection branch instead of dense TxT masks if the smoke
  test shows it is faster and gives the same results.
- The lab's `train` writes to ~/laurie/runs and resumes from
  runs/last.pt. Walter is moving the finished enwik8 run (and runs/sft)
  into runs/enwik8/, so the next `train` starts fresh and the next `sft`
  starts from the new model. Check with `ssh lab-agents logs` that the
  old run is gone before training a different-sized model.

Keep COBS attention: the architecture is part of the experiment. Never
put held-out chapters (see data/sft_report.json) into any training data.
