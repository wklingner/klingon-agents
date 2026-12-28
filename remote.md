# Training machine
GTX 970: 4 GB, fp32 only (no fast fp16), PyTorch 2.14 with CUDA 12.6.
Reach it only with: ssh lab-agents <command>
- status: GPU use and whether training is running
- logs: last 50 lines of the newer of train.log and sft.log, named on the first line
- train: pulls main and runs train/pretrain.py --out ~/laurie/runs
  (fails if already running; resumes from runs/last.pt)
- sft: pulls main and runs train/sft.py --init runs/last.pt --out runs/sft
  (fails if already running or if there is no pretrained checkpoint)
- samples: last 40 lines of runs/samples.txt and runs/sft/samples.txt
- stop: stops the training run
Rules:
- Push your code before you run train. The lab only sees what's on GitHub.
- train/pretrain.py must accept --out DIR and save checkpoints and samples there.
- Never commit checkpoints or other large files to the repo.
- Nothing else is allowed on this machine.
