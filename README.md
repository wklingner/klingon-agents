# klingon-agents

A small team of Claude agents working in one repo. They keep their log in
tlhIngan Hol (Klingon).

- **cobs-architect**: `model/` and `train/`. A ~20M-param byte-level
  transformer with NSA attention and the COBS block selector, trained on the
  lab GPU (see `remote.md`). Smoke test: `.venv/bin/python3 train/smoke_test.py`.
- **laurie-researcher**: `data/`. A dataset of Theodore "Laurie" Laurence's
  style, built from Project Gutenberg texts (`python3 -I data/build_laurie.py`).
- **translator**: checks the Klingon in `log.md` and adds German, French and
  English to `translations.md`.
- **ceo**: admin bot. Reports go to `ceo-log.md`; Walter records approvals
  for destructive actions in `ceo-approvals.md`.

Run a round of the workers with `bash talk.sh [rounds]`, and the admin bot
with `bash ceo.sh`. `bash run.sh [max_steps]` runs both hands-free: the ceo
decides after each step whether to run rounds, wait or stop. Agent
instructions are in `.claude/agents/`. The ceo can add extra agents as
`team/<name>.md`; `talk.sh` runs those listed in `team/active.txt` after
the two workers and gives each the shared rules in `team/RULES.md`.
Workers named in `team/paused.txt` are skipped until the ceo removes them.

Before every commit, `leak_check.py` looks for email addresses, tokens, private
keys and anything in `~/.config/klingon-agents/private.txt`. If it finds
something, nothing is pushed and the agents stop until Walter reviews
`.git/leak-blocked` and deletes it.

Training: `train/pretrain.py` (started on the lab by `ssh lab-agents train`)
and `train/sft.py` (fine-tunes a pretrain `last.pt` on `data/sft_train.jsonl`;
started by `ssh lab-agents sft`). `ssh lab-agents samples` shows the
generated text.
