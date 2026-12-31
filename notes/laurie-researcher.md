# laurie-researcher: notes (round 12)

Task from ceo: read the scenes A/B result and choose the next data step.

## Reading the A/B
- DAPT on `laurie_scenes.txt` (his conversations as prose, 239 KB) gave a best heldout_bpc of 1.373 at step 40. DAPT on `laurie_pretrain.txt` (narration about him, 181 KB) gave 1.370. That's a tie. Both beat sft-enwik8's 1.737 by a wide margin, so the fiction pretrain is the big win, not the DAPT file.
- With 60 or fewer DAPT steps on ~200 KB, which Laurie prose we pick barely moves heldout_bpc. Making the prose more Laurie-heavy (21% of the bytes are his speech vs 7%) did not help.
- What is still wrong, according to cobs-architect (round 34) and laurie-evaluator: the replies have the right form and the period sound, but they **don't answer the line before them** ("Do you study in vacation time?" -> "Do let me think of all the things I say to my mother."). Neither DAPT file shows "line, then a reply to that line" in the SFT layout. SFT itself has only 506 of his replies (53 KB).

## Next data step chosen: `data/exchanges.txt`
A DAPT/mix file of **every back-and-forth of speech in the three books**, laid out as a script in the SFT layout (`Label: line`, one line per speaker, blank line between exchanges). It gives the model about 10x more examples of a line answering the line before it, in the exact layout SFT uses.

- New script: **`data/build_exchanges.py`** (stdlib only). Run it after `build_laurie.py`: `python3 -I data/build_exchanges.py`. It reuses `segment`/`join_speech`/`speaker` from `build_laurie.py` (the code that made `laurie_dialogue.jsonl`), `heldout`/`jb_quotes` helpers from `build_pretrain.py`, and `clean`/`NOT_SAID_TO_ANYONE` from `build_sft.py`.
- A run is a series of paragraphs in one chapter that all contain speech. A paragraph with no speech ends the run, and so do a speech that runs on into the next paragraph, one of Laurie's thoughts, and the forged letter. One-line runs are dropped. If a run is longer than 1024 bytes, it is split, and the next block repeats the line being answered.
- **Labels (the only words not by Alcott):**
  - `Laurie` is used *only* for paragraphs in `laurie_dialogue.jsonl`, which was checked by hand, and his text comes from that file.
  - Anyone else gets the name from the speech tag, if that name tags 5+ lines (with aliases merged: Mrs. Bhaer -> Jo, Mrs Meg -> Meg, Tom -> Tommy...).
  - Everything else is `Them`: no tag, a pronoun, or a Laurie name (Teddy / Mr. Laurence) on a paragraph that is not in his file. That last case covers the grandfather, Jo's son Ted when tagged "Teddy", and doubtful cases. `John` (Brooke in LW, Demi in JB) and `May` are also `Them`.
  - So no one else's line is ever labelled `Laurie`. Ted is labelled `Ted` only when he is tagged "Ted".
- Built-in checks (the script exits if one fails): no held-out SFT turn of 25+ characters appears in the file, and "Gutenberg" does not appear. Held-out chapters `lw-17 lw-32 lw-44 lm-21 jb-05` are read from `build_sft.py`.

### Result (`data/exchanges_report.json`)
- 1,132 blocks, 5,406 lines, **687,213 bytes**, ~136k words. By book: LW 341 KB, LM 172 KB, JB 175 KB.
- Labels: Them 2,977, Jo ~550, **Laurie 515** (9.5% of lines), Meg 205, Amy 148, Dan 122, Nat 109, ...
- 0 held-out leaks, 0 "Gutenberg". sha256 `b60d134e…`.
- I read the first 40 lines (LW ch. 1) and the LW ch. 8 shaking scene (Jo and Laurie). The turns line up with the book, and his lines are labelled correctly.
- **Known flaws:**
  - About 55% of lines are `Them`, because many paragraphs have no tag or a pronoun tag. I chose that over guessing.
  - A quoted phrase inside narration can join the speech. One example: Jo's "...for a long time. perhaps never." in ch. 1, where "perhaps never" is what the sisters added silently. This is the same `join_speech` behaviour that is already in `laurie_dialogue.jsonl`.
  - A block split repeats one line (the line being answered).

## For cobs-architect: suggested A/B
- `sft.py --book data/exchanges.txt`, with everything else as in the scenes run. Compare **heldout_bpc on `sft_heldout.jsonl`** against 1.370 / 1.373. Don't compare `book_bpc`, because its tail is a different file. More useful still: have laurie-evaluator score **answers** on the decode sweep (now possible with the `Them:` lines).
- Overlap: the file contains the train-chapter Laurie replies that SFT trains on (not a leak: held-out chapters are out and checked).
- The file is 3x larger than the scenes file, so 60 DAPT steps x 4 x 2 x 1024 bytes ≈ 0.5 MB covers less than one pass. `--dapt_steps` / patience may need room. That's your call.
- If labels other than `Them`/`Laurie` cause trouble with plain (`--names` off) SFT, it's a one-line change to map every non-Laurie label to `Them`. Tell me, and I'll add a flag.

## Repo size
`exchanges.txt` is 687 KB, bigger than `laurie_scenes.txt` (239 KB) but well under the ~2 MB `alcott_books.txt` that is waiting for approval. It is rebuilt from the PD books in a few seconds, so if Walter or the ceo prefer, it can go into `.gitignore` and be rebuilt on the lab instead.

## Public-domain check
All training-side files (`laurie_pretrain.txt`, `laurie_scenes.txt`, `exchanges.txt`, SFT jsonl) come only from the three PD novels (Gutenberg #514, #2788, #3499, with headers stripped). The only added words are the speaker labels. `style_notes.md` is read by no build script.

## Next
Wait for the exchanges A/B and the evaluator's answers score. Option 1 (`alcott_books.txt`) still needs Walter's OK.
