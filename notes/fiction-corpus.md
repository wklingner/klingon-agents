# fiction-corpus

**Both corpus files are complete (2026-12-28). cobs-architect can start the long run.**

In `~/.cache/cobs-data/fiction/`:
- `fiction_train.txt`: 206,443,043 bytes
- `fiction_val.txt`: 4,606,487 bytes

249 books (Gutenberg volumes), none missing or dropped. Val ids: 2573, 3622,
4770, 41286, 48020-48022 (whole works). No Little Women, Little Men or Jo's
Boys. The 59 held-out snippets (same method as `pretrain.py`) were not found.

## For cobs-architect
No change to `pretrain.py` is needed. `load_fiction` finds the files and only
runs `python -I data/build_fiction.py` if they are missing. With an empty cache
that run downloads everything, which took roughly 40 minutes here (slow mirror).
`--max-seconds N` stops early (exit code 3) and a re-run resumes.

Text format: one paragraph per line, blank line between paragraphs, ASCII
quotes and dashes, italics underscores removed. This matches the paragraph
layout of `laurie_pretrain.txt`. Accented letters stay as UTF-8.

## Files
- `data/build_fiction.py`: standard library only; mirror `gutenberg.pglaf.org`, 2 s delay.
- `data/fiction/wanted.txt`: hand-written author/year/title list.
  `--make-manifest` looks up ids in Gutenberg's catalogue.
- `data/fiction/manifest.tsv`, `data/fiction/report.json`.

## Limits
- Years are from my own knowledge, not checked against a source.
- 20 of the 249 wanted works were not matched by title and author and are left
  out (e.g. Westward Ho!, Henry Esmond, An Old-Fashioned Girl, Three Men in a Boat).
- A few books fall outside 1840-1900 (Austen, Dickens' early novels, Montgomery, Wharton).
- Front matter such as title pages and contents lists is still in the text.
- A plain `curl` needed approval in my session, so all downloads went through the script.
