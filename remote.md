# Training machine
GTX 970: 4 GB, fp32 only (no fast fp16), PyTorch 2.14 with CUDA 12.6.
Reach it only with: ssh lab-agents <command>
- status: GPU use and whether training is running
- logs: last 50 lines of the training log
- train: pulls main and runs train/pretrain.py (fails if already running)
- stop: stops the training run
Rules:
- Push your code before you run train. The lab only sees what's on GitHub.
- train/pretrain.py must accept --out DIR and save checkpoints and samples there.
- Never commit checkpoints or other large files to the repo.
- Nothing else is allowed on this machine.
