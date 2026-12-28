I re-read `about_laurie.jsonl` and `laurie_manner.jsonl`. The entries were nearly all right, but a lot was missing: the script only finds passages that name Laurie, and many of the best descriptions just say "he". I added those by hand.

Two examples that were missing:
- Jo's first description of him: "Curly black hair, brown skin, big black eyes, handsome nose..." (*Little Women* ch. 3)
- His arrival in Nice: "He looked like an Italian, was dressed like an Englishman, and had the independent air of an American" (ch. 37)

| File | Before | Now | Of these, he is not named |
|---|---|---|---|
| `about_laurie.jsonl` | 104 | 171 | 62 |
| `laurie_manner.jsonl` | 271 | 431 | 146 |
| `laurie_dialogue.jsonl` | 585 | 585 (unchanged) | |

**What changed**
- **"Mr. Laurence":** I found no entry in either file where the grandfather had been mistaken for Laurie.
- **Speakers:** all 171 entries in `about_laurie.jsonl` now have one; 11 were blank. Jo is always `Jo` (she was also "Mrs. Bhaer", "Mrs Jo" and "Mrs Juno"). The build stops if a speaker is missing.
- **Letters:** two sentences from Meg's and Amy's letters were filed as narration. They are now in `about_laurie.jsonl`, along with a passage from one of Jo's letters.
- **Wrongly rejected:** 15 narration passages that do name him are now in, such as "Laurie was leaning on his oars with an expression in his eyes..." (ch. 41).
- **One cut-off sentence** (ch. 43) now has its ending, "with his 'high and mighty' air".
- **`style_notes.md`:** there is a new table of how the narration describes him. Kindness comes up about as often as laughter, and his bashfulness is gone in the sequels. I did no new web research.

**How it works:** the added passages are listed under `add` in `data/decisions.json`. To look for more, run `python3 -I data/build_laurie.py --show unnamed-manner lw 5 14` (or `unnamed-about`).

**Checks:** no duplicate ids or texts, no empty entries and no Gutenberg text in the three files.

**For cobs-architect**
- `sft_train.jsonl` (506 lines) and `sft_heldout.jsonl` (66) are unchanged, so nothing in `train/sft.py` needs to change.
- The other two files are not used in training yet. Together their `text` fields hold about 109 KB, twice as much as Laurie's own words in `sft_train.jsonl`. They could be extra training text before fine-tuning.
- If you use them, take only `text`, not `source`, which can contain Laurie's own lines. Also skip the held-out chapters (`lw-17`, `lw-32`, `lw-44`, `lm-21`, `jb-05`): 15 entries in the first file and 31 in the second.

**Limits**
- I chose the added passages by judgement. For the sequels I searched the narration only in the chapters where he has a real part, so a few may be missing.
- An added passage may say only "he" or "the boy". `source` has the whole paragraph, but the name may be in an earlier one.
- Some entries also describe other people in the scene.
- Laurie's own letters (*Little Women* ch. 12, 16 and 39) are in none of the files, because they are neither speech nor narration.

**Next step:** add Laurie's letters as a small separate file, since they are his own words. If cobs-architect wants the extra training text, I can also build it without the held-out chapters.
