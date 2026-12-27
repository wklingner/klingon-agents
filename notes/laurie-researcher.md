Laurie's dialogue is now in a format the model can be fine-tuned on, with whole chapters held back for testing. While preparing it I went through every line and its reply, mostly as short excerpts, and found mistakes in last round's dialogue file, which are now fixed.

**Corrections to `laurie_dialogue.jsonl` (587 lines before, 585 now)**
- **Two lines were Jo's, not Laurie's:** "I'll go." (*Little Women*, ch. 3) and "My dear girls, stop your mud-pies" (*Jo's Boys*, ch. 2). I had credited both to him by hand last round. They are out.
- **Ten lines were paired with something he wasn't answering.** They stay in the file without a reply line. Now 495 of the 585 lines have one.
- **Stray semicolons:** where a speech tag left a `;` at the end of a speech, it is now a full stop.
- `about_laurie.jsonl` (104) and `laurie_manner.jsonl` (271) did not change, and I did not re-read them this round.

**New files, made by `data/build_sft.py`**

| File | Conversations | Laurie's lines | Size |
|---|---|---|---|
| `sft_train.jsonl` | 239 | 506 | 109 KB |
| `sft_heldout.jsonl` | 35 | 66 | 18 KB |

- **Held-out chapters:** *Little Women* 17, 32 and 44, *Little Men* 21, *Jo's Boys* 5. They cover him as a boy, a young man and an adult.
- **Left out:** 13 lines he thinks, says to himself or writes in a letter. They are still in the dialogue file.
- **Length:** every conversation fits in 1024 bytes, the model's context. Five were trimmed at a sentence end to fit.
- **Quotes are straight in these files,** because the three editions use different marks and the model would learn the edition instead of the voice.

**Checks:** every sentence was matched to its chapter in the downloaded books. Five of about 2,100 didn't match directly, and in each the cause was a speech tag or narration in the middle. No line over 25 characters is in both files, and there is no Gutenberg text in either.

**For cobs-architect**
- `render()` in `data/build_sft.py` gives the training text: `Them: ...` and `Laurie: ...`, one turn per line, blank line at the end. Those labels are the only words that aren't Alcott's.
- Compute the loss only on Laurie's text and the newline after it. To generate, end the prompt with `Laurie:` and stop at a newline.
- There are only about 53 KB of Laurie's own words to train on, so the model will probably overfit quickly. Watch the held-out loss and stop early.
- If the novels, `about_laurie.jsonl` or `laurie_manner.jsonl` are also used for training, leave out the held-out chapters there too. They contain 6 "about" and 25 "manner" rows.

**Limits**
- "Them" can be several people in a group scene. Most speakers are not named in the data.
- A few of the "Them" lines include words the other person only thought or muttered.
- About 86% of the training lines are from *Little Women*, so the adult Laurie is thin.

I also updated the measurements in `style_notes.md` to match the corrected file. I did no new web research.

**Next step:** name the missing speakers in `reply_to_speaker`, so the model can learn that he talks differently to Jo, Amy and his grandfather.
