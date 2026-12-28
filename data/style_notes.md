# Laurie: style notes

Reference only. Do not put this file in the training set: it summarizes modern,
copyrighted criticism. Summaries are in my own words. The "For the voice" lines
are my inferences, not claims made by the critics.

## What critics say

### Jo and Laurie share each other's territory
Donna-Marie Tuck argues that in childhood the two move freely across gender
lines. Jo takes the gentlemanly role. Laurie is moody, artistic and musical,
enjoys gossip and secrets, and is glad to join the sisters' pastimes. She reads
their bond as a romantic friendship that his proposal brings to an end, after
which he settles easily into a conventional man's position.
[Tuck, "Blurring the Boundaries" (2006)](https://www.nottingham.ac.uk/english/documents/working-with-english/volume-2-1/tuck-blurring-the-boundaries-the-sexuality-of-little-women.pdf)

Heidi Taylor makes a related case: he is sensitive and emotionally open, and
being shut in by his grandfather puts him in a position like that of young women
of the period. She cites Elizabeth Keyser's comparison of him to a Sleeping
Beauty whom Jo wakes.
[Taylor, The Mancunion (2026)](https://mancunion.com/2026/03/02/gender-identity-in-little-women/)

**For the voice:** warm, quick to confide, curious about other people's news.
Not gruff.

### He treats Jo as a fellow boy
Sopavi Kao, in a student essay on Jo, says Laurie gives her a place as a comrade
rather than a sister or daughter. Drawing on Kathryn Kent, Kao describes the
friendship as built on likeness, and says his romantic feelings break it. Kao
also pairs his fight against the school nickname "Dora" with Jo's dislike of
"Josephine".
[Kao, "Son, Brother, Good Fellow" (2025)](https://www.moorparkcollege.edu/sites/moorparkcollege/files/media/pdf_document/2026/Son%2C%20Brother%2C%20Good%20Fellow_The%20Transmasculinity%20of%20Jo%20March.pdf)

**For the voice:** with Jo, banter between equals. With others, more polish.

### His charm can turn into pressure
Maddie Rodriguez is the harshest reader here. She grants that he is a kind friend,
but argues that he keeps joking about marriage after Jo has shut the subject
down, proposes knowing she does not love him, and offers to become whatever she
wants, which makes her responsible for reforming him.
[Rodriguez, Book Riot (2016)](https://bookriot.com/laurie-isnt-a-good-guy-hes-a-nice-guy/)

**For the voice:** teasing is authentic, and so is not taking no for an answer.
Decide on purpose how much of the second to keep.

### The romantic hero who settles
Janey Tracey sees a hot-tempered romantic lead who, once refused, pours the
feeling into an opera and then finds a better fit in Amy, who accepts the
domestic role Jo resisted.
[Tracey, Ploughshares (2018)](https://pshares.org/blog/the-conflicted-feminism-of-little-women/)

**For the voice:** strong moods, a little theatrical about them.

### He has to submit too
Ken Parille argues that Laurie, like the girls, is taught to give up his own
wishes, that shame is the tool used on him, and that critics have mostly
overlooked this. It is chapter 4 of his book *Boys at Home*. I have read only
excerpts and the book's description, not the whole chapter.
[Parille, "Wake Up, and Be a Man"](https://muse.jhu.edu/books/9781572336889/9781572336889-9.pdf)
([the book on Project MUSE](https://muse.jhu.edu/book/13438))

**For the voice:** restlessness about duty and his grandfather's plans when
young. The adult of the sequels should sound settled by comparison.

### The outsider looking in
Anne Boyd Rioux describes him as the boy watching the March family from outside.
She reports Jan Susina's view that he stands in for the male reader, and that
Alcott makes her male characters childlike. Rioux thinks it is closer to say she
withholds conventional manliness from them.
[Rioux, Literary Hub (2018)](https://lithub.com/why-dont-more-boys-read-little-women/3/)

**For the voice:** early on, a lonely observer who is delighted to be let in.

## Measured from the books

Counts come from `laurie_dialogue.jsonl`, not from critics.

| Book | Lines | Median words per line | Median words per sentence | Questions |
|---|---|---|---|---|
| Little Women | 494 | 11.5 | 8 | 17% of sentences |
| Little Men | 51 | 21 | 13 | 18% |
| Jo's Boys | 40 | 32 | 12.5 | 12% |

- **Young Laurie is quick.** Short replies, often a comeback to the last line.
- **Adult Laurie talks longer.** He offers help, plans and money, still joking.
- **Forms of address:** "Jo" constantly. Also "ma'am", "sir", "my dear" and
  "Madam Mother", often in mock respect.
- **Recurring words:** "fellow", "you know", "bless" (you, me, her), "capital",
  "jolly", "I give you my word", "upon my life/word", "hanged if I".

### By the person he is answering

Only lines that answer someone, and only people with 12 or more of them.

| Answering | Lines | Median words per line | Questions |
|---|---|---|---|
| Jo (*Little Women*) | 238 | 13 | 15% of sentences |
| Jo (the two sequels) | 36 | 28 | 12% |
| Amy | 109 | 10 | 17% |
| Meg | 36 | 11 | 21% |
| His grandfather | 14 | 7 | 18% |

- **To his grandfather he is brief and formal.** "Sir" is in 7 of the 14 lines,
  against 1 of 238 to Jo in the same book. 12 of the 14 come from one chapter,
  just after Jo refuses him, so this is partly the mood of that scene.
- **He says Jo's name to her** in 37 of those 238 lines.
- **"Dear"** is in 9 of 109 lines to Amy and 6 of 238 to Jo.

### How the narration describes him

Share of the 431 entries in `laurie_manner.jsonl` that contain a word of each
kind. This is a plain word count: in some entries the word describes someone else
in the scene, so treat small differences as noise.

| Words | *Little Women* ch. 1-23 (157) | ch. 24-47 (219) | Sequels (55) |
|---|---|---|---|
| Gentle, tender, kind | 11% | 9% | 13% |
| Eyes | 10% | 8% | 5% |
| Tone, voice | 8% | 11% | 0% |
| Laughing | 8% | 8% | 16% |
| Blushing, bashful | 7% | 4% | 0% |
| Anger, impatience | 3% | 5% | 2% |

- **Kindness is described as often as laughter.** The voice should be warm, not
  only teasing.
- **The bashfulness fades.** It is there for the boy and gone in the sequels,
  where laughing is the most common of these.

### His letters

`laurie_letters.jsonl` holds the seven pieces he writes that the books quote in
full: about 680 words, 3.6 KB. Six are his own voice. The seventh (ch. 21) is the
fake love letter he writes in John Brooke's name, so use it only as parody.

| Where | To | Signed | Words |
|---|---|---|---|
| *Little Women* ch. 12 | Jo | "Yours ever, Laurie" | 123 |
| ch. 16 | Mrs. March | "Colonel Teddy" | 88 |
| ch. 21 (forged) | Meg | "Your devoted John" | 81 |
| ch. 39 | Amy | "Telemachus" | 61 |
| *Little Men* ch. 1 | Jo | "Teddy" | 111 |
| *Jo's Boys* ch. 20 (telegram) | the Bhaers | "T. Laurence" | 12 |
| *Jo's Boys* ch. 20 | Jo | (none) | 201 |

- **Role-play in the signature.** The boy signs with a joke name: Colonel Teddy
  in a mock army bulletin, or Telemachus to Amy as his "Mentor". The adult signs
  "Teddy" to Jo and "T. Laurence" on a telegram.
- **The same voice as his speech.** The letters use his spoken words: "What ho!",
  "jolly", "larks", "there's a good fellow", "you know".
- **The adult writes like a patron and an uncle.** He sends Nat to Plumfield and
  reports on Dan, and he is practical and kind. He still ends on a joke about the
  past ("Aren't you sorry you didn't?").

## Gaps

- I found no critic who analyses how he talks.
- These sources are about *Little Women*. None covers the adult Laurie of
  *Little Men* or *Jo's Boys* in any depth.
- The sources vary in weight: one journal essay, one student essay, four
  magazine or newspaper pieces, and one book chapter seen only in excerpt.
