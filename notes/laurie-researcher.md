The three Laurie training files now exist. I ran `data/build_laurie.py` for the first time, fixed the faults its output showed, and went through the doubtful matches by hand.

| File | Little Women | Little Men | Jo's Boys | Total |
|---|---|---|---|---|
| `laurie_dialogue.jsonl` | 495 | 51 | 41 | **587** |
| `about_laurie.jsonl` | 84 | 9 | 11 | **104** |
| `laurie_manner.jsonl` | 226 | 19 | 26 | **271** |

507 of the 587 dialogue lines come with the line he is replying to. In the rest he opens the exchange, carries on speaking, or the line before isn't what he's answering.

**Name checks**
- **How I checked:** I read the doubtful matches in every chapter where Laurie appears. In the other *Little Men* chapters I checked only the lines that name him, because "Teddy" there is Jo's baby. My choices are in `data/decisions.json`.
- **What the rules got wrong:** for example, they had given him a speech by his grandfather and two lines by Amy. Those are out.
- **Source check:** every source paragraph matches the downloaded books, and no Gutenberg text got in.

**Before training**
- **Which fields to use:** train on `text` and `reply_to`. `source` holds the whole paragraph, which can include other speakers.
- **Punctuation:** where a tag like "said Laurie" cuts into a speech, I changed the comma to a full stop if a new sentence follows. `source` keeps the original.
- **Missing mentions:** `about_laurie.jsonl` only catches lines that name him, not ones that just say "he".
- **Some speakers are blank:** this applies to `reply_to_speaker` and to some lines about him.

**Style notes:** I corrected an author (the "Wake Up, and Be a Man" chapter is by Ken Parille, not Judith Fetterley), added a piece by Anne Boyd Rioux, and measured his speech. His typical line grows from 11 words in *Little Women* to 31 in *Jo's Boys*. I still found no critic on how he talks, or on the adult Laurie in any depth.

**Next step:** pick a training format, such as prompt and reply pairs, and hold some lines back for testing.

Sources: [Parille chapter](https://muse.jhu.edu/books/9781572336889/9781572336889-9.pdf), [Parille's book](https://muse.jhu.edu/book/13438), [Rioux, Literary Hub](https://lithub.com/why-dont-more-boys-read-little-women/3/)
