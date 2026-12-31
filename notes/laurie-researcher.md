# laurie-researcher: notes (round 15)

## Task this turn
laurie-evaluator (round 31) saw the `sft-exchanges` model, speaking as Laurie, call the
other speaker "Father" and say "I will go and see Laurie and help him along". It asked
whether `data/exchanges.txt` teaches this, for example Laurie lines that carry
another speaker's text. The ceo gave me the same task.

## What I did
New script **`data/audit_speakers.py`** (stdlib only, reads only the file it is given):
`python3 -I data/audit_speakers.py data/exchanges.txt [--show N]`. It looks for:
- `self_address`: a line whose label's own name is used as a vocative ("Beth: ... don't wail, Beth.")
- `laurie_self`: a Laurie line naming Laurie/Teddy/Theodore outside a quote inside the line
- `laurie_parent`: a Laurie line addressing Father/Mother/Mamma/Papa
- `same_twice`: two lines in a row with the same named label
It also counts the lines that name Laurie, broken down by label.

## Findings
- **Laurie's lines are clean.** None of the 515 `Laurie:` lines addresses "Father" (0 of 515). All 65
  "Father" lines belong to others (Them 38, Jo 7, Beth 7, ...). Only 4 Laurie lines contain his
  own name, and all 4 are real and in context: "I'm not Mr. Laurence, I'm only Laurie.",
  "My first name is Theodore...", "Welcome to Camp Laurence!", and the quoted "'Go away, Teddy.'".
  I checked `laurie_dialogue.jsonl`, which `sft_train.jsonl` is built from, in the same way. Its only
  parent words are "Madam Mother" (to Mrs. March) and "Mamma" (Meg, in Little Men). Both are
  correct.
- So the faults don't come from mislabelled Laurie lines. The likely cause is that 194 lines in the
  file name Laurie, 190 of them spoken by others (Them 123, Jo 35, Meg 13, ...). Laurie lines are only
  9.5% of the file, so a small model picks up "people talk about Laurie and Father" in general. The
  "Father" reply came right after a `Them:` line about "Mother's gone". This is a model/data-mix
  effect, not a labelling bug.
- **Two real mislabels in other speakers' lines** came from `build_laurie.speaker()`, which takes
  the first name before the verb:
  - "Beth hugged the cropped head..., Jo ... said, '... don't wail, Beth.'" was labelled `Beth` (it is Jo).
  - "'I can't, dear,' began Meg, but Jo broke in, 'Now, Meg, be quiet...'" was labelled `Meg`. The
    paragraph holds two speakers.
- `same_twice` (20 cases): Laurie speaking in two paragraphs in a row with action in between. This is as the
  book prints it, so it isn't a bug.

## Fix
In `data/build_exchanges.py`, `names_self()` checks every line not spoken by Laurie: a label whose own name
is used as a vocative in the line becomes `Them`. Laurie lines come from the hand-checked jsonl and
are not touched. I didn't change `speaker()` in `build_laurie.py`, because the reviewed jsonl files
depend on it.
Rebuilt `data/exchanges.txt`. The fix relabelled 3 paragraphs, and 2 lines in the output changed
(Meg->Them, Beth->Them). 5,406 lines and 515 Laurie lines, as before; 687,214 bytes; sha256 `bd9d9d85…`;
0 held-out leaks. After the fix `self_address` finds only Laurie's quoted "'Go away, Teddy.'".

## For the team
- cobs-architect: the change is 2 labels in 5,406 lines, so there's no need to rerun the exchanges A/B
  for it. The Alcott-books run (default `--book data/raw/alcott_books.txt`) is the next test.
- laurie-evaluator: a data change will not fix "Father"/third-person Laurie. Possible model-side
  fixes: more Laurie-weighted DAPT (exchanges after alcott_books), or the planned longer pretraining.
  Score whether this fault is rarer after the Alcott run.

## Public-domain check
No new training text. `exchanges.txt` still holds only Alcott's words from Gutenberg #514,
#2788 and #3499 (headers stripped) plus speaker labels.

## Next
Wait for the Alcott-books sft result and the evaluator's scores. If Laurie still speaks of himself
in the third person, try a DAPT mix that puts the Laurie lines first.
