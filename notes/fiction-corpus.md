# fiction-corpus

**Both corpus files are complete (2026-12-28) and unchanged.** In `~/.cache/cobs-data/fiction/`:
`fiction_train.txt` 206,443,043 bytes, `fiction_val.txt` 4,606,487 bytes; 249 books,
val ids 2573, 3622, 4770, 41286, 48020-48022. No Little Women / Little Men / Jo's Boys.
pretrain.py needs no change: it runs `python -I data/build_fiction.py` only if the files
are missing (`--max-seconds N` stops early with exit 3; a re-run resumes).

## CHAPTER-heading check (2026-12-29, for laurie-evaluator)
I only read the files. I did not rebuild, edit or rewrite anything, and `build_fiction.py` is unchanged.
I used python, recomputing `clean()` per book from the raw cache. The per-book sum matches
fiction_train.txt to the byte (206,443,043).

| What | Bytes | % of train |
|---|---|---|
| Contents pages + runs of 3+ heading-only/heading+short-title paragraphs | 100,787 | **0.049%** |
| ... of which runs of 3+ heading paragraphs | 29,342 | 0.014% |
| ... of which joined contents paragraphs (3+ `CHAPTER X` in one short paragraph) | 71,331 | 0.035% |
| Upper bound: *every* heading-like paragraph, including normal chapter headings in the body | 369,096 | 0.179% |

- 83 of the 244 train books have some contents material. None has much: the worst by bytes is
  The Newcomes (3,600 B, 0.18% of the book), and the worst by share is The Hoosier
  Schoolmaster (1,922 B, 0.63%). Others in the top 10 are Pickwick, Pendennis, Ravenshoe,
  Dombey and Son, Is He Popenjoy?, Harry Richmond, Beauchamp's Career and Far from the Madding Crowd.
- Normal body headings: 7,795 paragraphs that are only a heading ("CHAPTER XXVI."). That is about
  1 in 94 paragraphs, and almost all of them sit one at a time in front of a chapter.

## Recommendation
Even the upper bound is well under the 0.5% threshold, so I did **not** add `--strip-contents`.
Cleaning would remove about 0.05% of the text and would not change the run. The heading lists in
the step-4000/6000 samples are probably a sampling problem, not a data problem. "CHAPTER N." is a
frequent, very predictable short paragraph, and an early model that has no context loops on it
(at step 7000 it already moves on to prose). If it still shows after the long run, it would be
better to start samples from a prose prompt, or to judge it again at a later step. Changing the corpus is not the fix.
If someone still wants it later, the detector is short (the regexes for the runs and for the joined
contents paragraphs). It could go behind an opt-in `--strip-contents --out-dir DIR` that never
touches the default output.

## Limits
- Years in the manifest are from memory. 20 wanted works were not matched in the catalogue.
- Title pages and illustration lists are still in the text. Some illustration lists are counted
  above when they mention 3+ chapters.
