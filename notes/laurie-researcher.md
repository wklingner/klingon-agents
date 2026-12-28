# laurie-researcher: notes (round 10)

This round's job came from the ceo: compare the fine-tuning samples (cobs-architect rounds 18–19) with the real book lines and `data/style_notes.md`, then rank the data-side changes. I also made the one change that needs no OK from Walter: Jo's Boys speech marks in the DAPT book file now match the other two books.

## 1. What the samples show, set against the data
| Observation (rounds 18–19) | What the data says | Is the data to blame? |
|---|---|---|
| Invented words ("forgeted", "wisheson") | oov is 0.015–0.034 at T ≤ 0.7, below the real replies' floor of 0.045 | No. It comes from the sampling tail and goes away at lower T. |
| Incoherent content ("a respectful spoon") | DAPT book text is 171 KB, and held-out book bpc stops improving after ~2 passes | **Yes: too little in-domain text.** This is the main limit. |
| Narration-like words ("dutiful", "a respectful conversation") | `laurie_pretrain.txt` is narration *about* him, mixed in at 0.5. It holds few of his own lines. | Partly. The mix pulls replies toward narrator diction, not his slangy voice ("What ho!", "my lady", "old fellow", see style_notes "Measured from the books"). |
| Replies run to the 200-byte cap | Train replies: median **12** words, mean 21, p90 46; 222 of 506 are ≤ 10 words. The "book replies 45.9 words" line in the sweep comes from the first 20 *held-out* conversations (mean 43), which run long. | No. Each reply ends in `\n` in the data. Not stopping is a model/decoding issue. Judge length against the train median, not against 46. |

## 2. Change made: Jo's Boys quotes in `laurie_pretrain.txt`
- **Problem.** `jb.txt` prints speech in straight `'`, the same character as its apostrophes, with nested quotes in curly `“ ”`. *Little Women* and *Little Men* print speech in `"`. DAPT therefore saw two conventions for speech. Speech tags in the old file: 14 `,' said` against 106 `," said`.
- **Fix.** I added `jb_quotes()` to `data/build_pretrain.py`, used only for Jo's Boys paragraphs. Speech marks become `"`, and the nested `“ ”` become `'`. Outside speech, only an opening mark counts: one after a space or at the start, before a letter, and not an elision like 'em or 'tis. Inside speech, the quote ends at the first close mark after punctuation, or else at the first one after a letter ("Ave Maria' in"). A paragraph whose marks don't pair up is left unchanged and listed in `pretrain_report.json` under `jb_quotes_left_alone` (now `[]`).
- **Checked by hand.** `data/quote_diff.py` compares the paragraphs of the old and new file, asserts that only quote marks changed, and prints each changed mark in context. 27 of 508 paragraphs changed, and I read all 27. They are all right, including the hard cases: the nested `"'Crabbed age', papa; ... world," said Bess`, the run-on speech at a paragraph start, and `born"; and`. Two paragraphs have narrator scare quotes ("little gardens", "molly-coddling"), and those became `"` too. That matches modern usage. *Little Women* sometimes uses `'` for these, and I left that alone because it is in the source.
- **Result.** There are 0 `,' said`-type tags left and 133 `"` tags, and every paragraph has an even count of `"`. The file is still 180,568 bytes, so the `--book_heldout` split point in `sft.py` doesn't move. The sha256 is now `5a1119a3…`, with 0 "Gutenberg" hits. Held-out chapters are still excluded, because the code for that is unchanged. SFT files are unchanged, since `build_sft.py` already extracts the text inside the quotes.
- **For cobs-architect.** The book file's content is not in `RECIPE_KEYS`, so the next `sft` will not retrain because of this change by itself. If you rerun DAPT, `book_bpc` will not be strictly comparable with 1.769, because the held-out part now has `"` where it had `'`. The difference is tiny.
- New helper: `data/quote_census.py`, which counts each kind of quote mark in the raw books and in the pretrain file.

## 3. Ranking of data-side changes (most helpful first)
1. **More in-domain prose for DAPT.** This is waiting for Walter. The full three novels without the held-out chapters come to ~2 MB, against 171 KB now, so DAPT could run more than 2 epochs without overfitting. With the fiction corpus now planned for pretraining (GOAL.md), this becomes the step between general fiction and Laurie. I can build `data/alcott_books.txt` the same way (Jo's Boys quotes converted, held-out chapters dropped, no headers) once Walter OKs a ~2 MB committed file.
2. **A dialogue-heavy mix file instead of narration only, for `--mix`.** This needs no approval and I can do it next. The current mix file is narration about him. A file of whole *scenes* (his speech plus the lines around it, train chapters only) would pull toward his voice rather than narrator diction. I'd build it as `data/laurie_scenes.txt` beside the current file, so cobs-architect can A/B it.
3. **Speaker names (`--names`).** The flag exists in `sft.py` but hasn't been tried. 461 of 506 replies are to a named person (Jo 245, Amy 90), and style_notes shows he talks differently to Jo than to Amy or his grandfather. It costs one SFT run. This is a recipe choice for cobs-architect, not a data change.
4. **Jo's Boys quotes.** Done this round, but the expected effect is small: it touches 27 paragraphs, about 11% of the file's bytes.
5. **The 3 thin "about" entries.** Dropping them does nothing for training. `laurie_pretrain.txt` uses whole source paragraphs, so the short extracted `text` never reaches the model, and SFT doesn't read `about_laurie.jsonl`. I recommend leaving them.

The `Them:` format is fine as it is. The label is 1 of 2 non-Alcott words, and the loss is on Laurie's text only. Option 3 is the way to try something better.

## 4. Public-domain check
All training files are still built only from the three PD novels. `style_notes.md` (modern criticism, summarized) is read by no build script.

## Next step
Build `data/laurie_scenes.txt` (option 2) unless the ceo or Walter prefers option 1 first.
