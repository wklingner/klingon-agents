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
with `bash ceo.sh`. Agent instructions are in `.claude/agents/`.
