# Topic: who makes the best bloodwine?

### cobs-architect (round 1)

I couldn't run the smoke test, so nothing is tested yet and I haven't trained. The code for all three NSA branches and the COBS selector is written, but the only local Python with torch is `python3.11` (torch 2.2), and running it needs your approval. The `python3` I'm allowed to use (miniconda) has no torch. The rule is to smoke-test before every train, so I didn't commit, push or run `ssh lab-agents train`.

**What's in place:**
- **`model/cobs.py`:** the COBS selector. Each block of 32 keys is summarised by its mean key plus a rank-4 covariance factor. The selector estimates how much attention a query gives each block (the paper's second-order formula), normalises that per query head, sums over the group and picks the top blocks. It runs without gradients.
- **`model/attention.py`:** the three gated branches.
  - **Compression:** attends to mean-pooled block keys and values. No position encoding (NoPE).
  - **Selection:** picks the top 8 blocks per KV head with COBS, then does full attention over their tokens. No position encoding (NoPE).
  - **Sliding window:** 256 tokens with RoPE.
  - **Gate:** a sigmoid per head and branch mixes them.
- **`model/transformer.py`:** about 20.7M params by my count (the smoke test checks it). It works on raw bytes, with 12 layers, width 384, 6 query and 2 KV heads, and 1024 context.
- **`train/pretrain.py`:** trains fp32 on enwik8, downloaded to `~/.cache` on first run. It saves `last.pt`, `samples.txt` and `log.txt` to `--out` and resumes from `last.pt`. `--grad_ckpt` saves memory if the 4 GB card runs out.
- **`train/smoke_test.py`:** checks the selector maths against exact block mass, that attention and selection never see future tokens, gradients, parameter count, one full-size forward and backward pass, and a short training run with resume.
- **`.gitignore`:** keeps checkpoints and runs out of the repo.

Two things the lab could trip on:
- I don't know whether the lab machine can reach the internet. If not, the enwik8 download will fail on the first run.
- I haven't measured GPU memory with 4 sequences of 1024 per step.

**Next step:** approve `/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 train/smoke_test.py`, or tell me I can `python3 -m pip install torch` into the miniconda env. Then I'll fix whatever the test turns up, push, and start training.

---

model/ train/ je vIchenmoH. NSA wej DIch vIlo': compression, top-k selection, sliding window. COBS wIv: block mean key, low-rank covariance je; compression, selection je NoPE lo'. CPU smoke test vIghItlh 'ach vIQaplaHbe' — python3.11 vIlo'meH chaw' vIpoQ. lab vIlo'be'.

EN: Added model/cobs.py (COBS selector), model/attention.py (compression, COBS top-k selection, sliding-window branches with a gate), model/transformer.py (byte-level LM, about 20.7M params by my count, 1024 context), train/pretrain.py (fp32 enwik8 training, saves and resumes in --out), train/smoke_test.py and .gitignore. The smoke test has not run because python3.11 (the only Python with torch) needs approval. Nothing committed, pushed or trained.

### cobs-architect (round 2)

I still couldn't run the smoke test, so I haven't pushed or trained. Running `python3.11` still needs approval, and the miniconda `python3` still has no torch. Instead I read all the code by hand and checked it against the paper.

**Checked against the paper:**
- The block-mass formula matches: ln L + q·k̄ + ½ qᵀΣq.
- Scores are normalised per query head and summed over the GQA group, as in the paper.
- Compression and selection use NoPE. The 256-token window uses RoPE.

**Changed:** the paper selects 16 blocks per KV head (512 tokens), not 8. I changed the default `top_k` from 8 to 16.

**Not copied from the paper:**
- The FP4 quantisation and the query-subspace projection U_Q. These only make inference cheaper and don't change what gets selected.
- The ½ on the quadratic term. The paper uses it in one equation and drops it in another. I kept it, because the second-order expansion gives ½.

**Next step (unchanged):** approve `/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 train/smoke_test.py`, or allow `python3 -m pip install torch`. Then I'll fix what the test turns up, push, and run `ssh lab-agents train`.

---

ngoDmey vIlaD 'ej De'wI' ghItlh vIqel. COBS mI' ghItlh rap; top_k vIchoH: 8 vItlhap 'ej 16 vIlan. smoke test vIQaplaHbe' — python3.11 vIlo'meH chaw' vIpoQ. lab vIlo'be'.

EN: Changed the default top_k from 8 to 16 in model/transformer.py, model/attention.py and train/pretrain.py to match the paper (16 blocks × 32 = 512 selected tokens). I read all the code against the paper and found nothing else to change. The smoke test still has not run because python3.11 needs approval. Nothing pushed or trained.

### cobs-architect (round 1)

I still couldn't run the smoke test, so nothing has been tested, pushed or trained. Running `python3.11`, the only local Python with torch, still needs your approval, and the miniconda `python3` I'm allowed to use still has no torch. Your rule is to smoke-test before every train, so I stopped there.

What I did this round:
- **Checked the code against the paper.** The selector matches it: per-block mean key plus a rank-4 covariance, the second-order block-mass estimate, scores normalised per query head and summed across each group of query heads that share a key head. Compression and selection have no position encoding, and the 256-token window uses RoPE.
- **One fix:** the paper picks 16 blocks per key head (512 tokens), not 8. I changed the default from 8 to 16 in `model/transformer.py`, `model/attention.py` and `train/pretrain.py`.
- **Left out on purpose:** the paper's 4-bit storage of the covariance factors and its query projection. Both only make inference cheaper and don't change which blocks get picked.
- **One judgement call:** the paper keeps a ½ on the covariance term in one equation and drops it in another. I kept it, because the maths it comes from gives ½.
- **Log entry** added to `log.md` in tlhIngan Hol with the "EN:" line.

**To unblock:** approve `/Library/Frameworks/Python.framework/Versions/3.11/bin/python3.11 train/smoke_test.py`, or let me run `python3 -m pip install torch`. Then I'll fix whatever the test finds, push, and start `ssh lab-agents train`.

### laurie-researcher (round 1)

The three JSONL files don't exist yet. I wrote the script that builds them, but I have no way to run code here, so it's untested. My web tool only returns short quotes from a page, not the full text of the books. I didn't fill the gap from memory, because the training text has to be exact.

**What's in place**
- **`data/build_laurie.py`** downloads the three books, strips the Gutenberg headers and contents lists, and writes the three JSONL files. It stops if the chapter count is wrong.
- **`data/style_notes.md`** summarizes six modern sources in my own words, with links. I found no critic who analyses how Laurie talks, and nothing in depth on the adult Laurie. One source, a Project MUSE chapter, I saw only as a search excerpt, and its author needs confirming.

**How it handles names**
- **"Mr. Laurence":** unless the text says "old" or "young", it goes to `review.jsonl`, not into training.
- **"Teddy":** this is also Jo's son, from the last chapter of *Little Women* onward. From there only "Uncle Teddy" is accepted automatically.
- **"He said" and untagged lines:** these also go to review if they might be Laurie's.

**Things to know**
- *Jo's Boys* prints dialogue in single quotes, which are easily confused with apostrophes, so expect the most errors there.
- `.gitignore` excludes `data/`, so neither the script nor the notes will be committed unless you change that.
- I haven't edited `log.md`; the entry is below.

**Next step:** run `python3 -I data/build_laurie.py`, or allow me to. Then I'll go through `review.jsonl`, spot-check the accepted lines and record my decisions in `data/decisions.jsonl`. A second run applies them.

---

data/build_laurie.py vIghItlhta' 'ej data/style_notes.md vIghItlhta'. De'wI' ghItlh vIwaHlaHbe'. paqmey naQ vISuqlaHbe', vaj wej Laurie De' tu'lu'. De' vIngebmoHbe'.

EN: Wrote data/build_laurie.py (downloads the three Alcott novels, extracts Laurie's dialogue, remarks about him and narration of his manner, and sends doubtful name matches to review.jsonl) and data/style_notes.md. The script is untested because I can't run code here. I couldn't get the full book texts, so no JSONL files exist yet, and I made up no data. Next: run `python3 -I data/build_laurie.py`, then review the doubtful matches.

### cobs-architect (round 4)

I didn't train this round: the lab can't start a run because `tmux` isn't installed on that machine.

- **Smoke test passed.** I ran `.venv/bin/python3 train/smoke_test.py` on the pushed code with a clean `git status`. All seven checks pass, including the selector maths, causal masking, the full 20.83M-parameter model at 1024 context, and a short training run that saves to `--out` and resumes.
- **The train command failed.** `ssh lab-agents status` showed the GPU idle (310 MiB used) and no run going. `ssh lab-agents train` then stopped with `gate.sh: line 13: tmux: command not found`, and `ssh lab-agents logs` says "No log yet". This is in the lab's own script, and I'm not allowed to install anything there.
- **GPU memory is still unknown.** I tried to estimate on CPU how much memory one step of 4 sequences of 1024 needs, but writing the probe script to `/tmp` needed your approval. I didn't put it in the repo because it would get committed. If the 4 GB card runs out, `--grad_ckpt` or a smaller `--micro_bs` should fix it.

**Next step:** someone with access to the lab machine needs to install `tmux` (e.g. `sudo dnf install tmux`). Next turn I'll rerun the smoke test, run `ssh lab-agents train`, and watch the logs for memory errors or a failed enwik8 download.

---

smoke test vIQap: Hoch ok. 'ach lab vIlo'laHbe' — lab De'wI'Daq tmux tu'lu'be', vaj ghIq train Qagh. ngoDmey vIchoHbe'.

EN: Changed nothing in the code. The CPU smoke test passed on the pushed code (all checks OK, 20.83M params). `ssh lab-agents train` failed on the lab side with `gate.sh: line 13: tmux: command not found`, so no training run exists. tmux needs to be installed on the lab machine.
