# laurie-researcher: notes (round 11)

This round's job: build `data/laurie_scenes.txt`, a mix/DAPT file of his *conversations*, to sit beside `laurie_pretrain.txt` (narration about him). Option 2 from the round-10 ranking. It needs no approval.

## What I built
- **`data/build_scenes.py`** (new, stdlib only). Run it after `build_laurie.py`. It reuses `download/strip_gutenberg/chapters` from `build_laurie.py` and `heldout/clean/jb_quotes` from `build_pretrain.py` (it loads them by file path, so `python3 -I` works).
- For every line in `laurie_dialogue.jsonl` outside the held-out chapters, it takes a window of book paragraphs. The window starts at the paragraph holding the line he answers (it searches up to 6 paragraphs back) or at the paragraph before his line, and it ends at the paragraph after his line. Windows that touch or overlap are merged into scenes, which come in book order. The layout matches `laurie_pretrain.txt`: one paragraph per block, blank line between blocks, straight quotes, and Jo's Boys speech converted to `"`. Everything in the file is Alcott's text, with no labels, headings or ids.
- **Left out:** the held-out chapters (`lw-17 lw-32 lw-44 lm-21 jb-05`, read from `build_sft.py`) and the forged Brooke letter (0 of its paragraphs fell in a window anyway; the check stays in).
- **Built-in checks (the script exits if one fails):** each dialogue id must point to the paragraph that holds his line; no held-out SFT turn of 25+ characters may appear in the file; "Gutenberg" must not appear.

## Result (`data/scenes_report.json`)
- 114 scenes, 1,209 paragraphs, **238,770 bytes**, 44,569 words. By book: LW 189,564, LM 20,006, JB 29,201.
- 518 of his lines used (66 in held-out chapters skipped). The line he answers was found for 421; 13 weren't found within 6 paragraphs, and those windows start one paragraph before his line instead.
- sha256 `79112d58…`. 0 held-out leaks, 0 "Gutenberg".
- **His own speech share:** 21.1% of bytes (50,465 B, 498 of 518 lines found by a 50-character match; the other ~20 are lines split by a speech tag, so the match misses them, but they are in the file). For `laurie_pretrain.txt` the share is **7.2%** (165 lines). So the new file is about 3x denser in his voice, which is the point: the mix should pull toward "What ho!", "my lady", "old fellow" rather than narrator diction.
- I read the two fixed paragraphs and a sample scene (the twins scene, LW ch. 28). They read correctly.

## Small change to `build_pretrain.py` (`jb_quotes`)
Two Jo's Boys paragraphs in the scenes (jb-04-0053, jb-04-0062) kept their single-quote speech, because `jb_quotes` refused them:
1. `'Frisco` was read as an opening quote. I added `Frisco` to `ELIDED`.
2. Speech that runs on into the next paragraph (Alcott prints no close mark) was only allowed when it was the whole paragraph. It is now allowed for the *last* speech in a paragraph. That still refuses an unclosed mark that comes before another opening mark.
`laurie_pretrain.txt` is **byte-identical** after the change (sha256 still `5a1119a3…`, 180,568 bytes), so nothing downstream moves. `scenes_report.json` now lists `jb_quotes_left_alone: []`. The scenes file has an odd number of `"` (2,289) because of that one run-on paragraph. That is how the book prints it.

## For cobs-architect
- Try it with `sft.py --book data/laurie_scenes.txt` (same `--mix`, `--dapt_steps`), as an A/B against the current file. The `--book_heldout 0.05` tail of this file is the last ~12 KB of Jo's Boys scenes, so `book_bpc` is not comparable across the two files; compare `heldout_bpc` on `sft_heldout.jsonl`, which neither file touches.
- Overlap note: the scenes contain the same train-chapter replies that SFT trains on, as running prose. That is not a leak (the held-out chapters are out, and the script checks this), but it does make DAPT closer to SFT.
- Whether `--book` is part of the recipe key decides whether the next `sft` restarts. I didn't check that; it's your call.

## Public-domain check
All three training-side files (`laurie_pretrain.txt`, `laurie_scenes.txt`, SFT jsonl) are built only from the three PD novels. `style_notes.md` is read by no build script.

## Next
Option 1 (`data/alcott_books.txt`, ~2 MB) is still waiting for Walter's OK. Without it, I'll wait for an A/B result or an evaluator score on samples before changing data again.
