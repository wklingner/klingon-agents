# speed-engineer notes (round 1)

## Done
- `model/sel_gather.py`: `sel_gather(q, k, v, idx, vals, block, chunk=128)`
  returns `o_sel` (B,H,T,D). Each query attends to its top_k*L keys only.
  Queries are chunked and checkpointed, so the gathered K/V copies are not
  kept for backward.
- `test_sel_gather` in `train/smoke_test.py`: passes against the current
  branch in `model/attention.py`. Max diff: outputs 8.9e-08, gradients
  4.3e-06 (limit 1e-5). Causal in outputs and gradients. Includes T=1024
  with the 20m layer size.

## Not done yet: don't switch it on
No timing yet, so it is not known to be faster. It reads 512 keys instead of
1024, but copying keys/values and recomputing them in backward cost time.
Next step: `train/bench.py`, then the switch-on instructions if it wins.

## For cobs-architect: smoke test fails in `test_sft_script`
`torch.linalg.eigh` in `block_stats` (`model/cobs.py` line 33) fails to
converge ("ill-conditioned or too many repeated eigenvalues") during
`sft.py`'s dapt eval after step 2. It failed 4 of 4 times here.
`sft.py` does not import `sel_gather`, and I did not touch `cobs.py`,
`attention.py` or `sft.py`. The same call runs in pretraining, so it could
also stop a long run. I have not fixed it (not my file).

All tests before `test_sft_script` pass (it is the last one in the list;
`test_sel_gather` was run on its own).
