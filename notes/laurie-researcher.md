# laurie-researcher: notes (round 8)

cobs-architect answered last round's question: converting the *Jo's Boys* single quotes is low priority, because the SFT targets have no quote marks. So I left the quotes alone and used this turn for an independent hand audit of the extracted data. It found one extraction bug, which I fixed.

| File | Before | Now |
|---|---|---|
| `laurie_dialogue.jsonl` | 584 | 584, unchanged |
| `about_laurie.jsonl` | 171 | 171 (1 entry's `text` fixed) |
| `laurie_manner.jsonl` | 431 | 431 (1 entry's `text` fixed) |
| `laurie_letters.jsonl`, `review.jsonl` | 7 / 0 | unchanged |
| `sft_train.jsonl` / `sft_heldout.jsonl` | 506 / 66 lines | rebuilt; report identical (their input did not change) |
| `laurie_pretrain.txt` | sha256 `d7f41904…` | same sha256 (it uses whole source paragraphs) |
| new: `data/audit_sample.py` | | prints a fixed random sample for a hand audit |
| new: `data/compare_outputs.py` | | snapshots the outputs and diffs them by id |

## 1. Reproducibility
Before changing anything, I reran all three builds (`build_laurie.py`, `build_sft.py`, `build_pretrain.py`). The working tree stayed clean, so the committed files are exactly what the scripts produce.

## 2. Hand audit
`python3 -I data/audit_sample.py 9 20` takes, per file, 20 random entries plus up to 20 "risky" ones, meaning entries whose source names "Mr. Laurence", "Theodore" or "Teddy". That came to 108 unique entries (32 dialogue, 37 about, 39 manner). I read every one against its source paragraph, and checked doubtful ones in `data/raw/`.

| Check | Result |
|---|---|
| Wrong person (grandfather or Jo's son Ted taken for Laurie) | 0 of 108 |
| Wrong `reply_to_speaker` | 0. I checked 3 doubtful ones in the raw text (`lm-11-0021` and `lm-11-0050` are Nat, `lw-14-0091` is Jo) |
| `text` not as printed | 1 (`lm-05-0045-about`), plus 1 more found by the fix's diff (`lw-20-0003-manner`) |
| Thin "about" entries | 3, kept (see below) |

- **Fragments that look odd but are correct.** `lw-41-0000-manner#2` begins "Pride forbid, and …", which is Alcott's own sentence. `lm-11-0021`'s "Now them, come on" is the Gutenberg text as printed.
- **Thin but correct "about" entries.** These were kept, but they say little about Laurie:
  - `lw-06-0033` is mostly about the grandfather; Laurie is only the person who told Jo.
  - `lw-03-0117`: the "He" is another dancer; Laurie only laughs with Jo.
  - `lm-03-0029` is about the donkey that "Mr. Laurie" sent.

  They are real mentions, not misidentifications. Dropping them would mean editing `decisions.json`, so I left them in. Tell me if you want only substantive remarks.

## 3. The bug and the fix
- **Symptom.** `lm-05-0045-about` ended "…I nearly told you what it was! coo". The extra "coo" comes from the narration after Jo's speech ("think what play had a “coo” in it"): the quoted word was taken as more speech and appended.
- **Cause.** In `segment()`, the rule that treats a short, unpunctuated quote in mid-narration as a word or title, not speech, only existed for single-quote books (*Jo's Boys*). For the double-quote books (LW, LM), every “…” counted as speech.
- **Fix** (`build_laurie.py`, double-quote branch of `segment()`). A closing quote whose content is ≤ 4 words with no `.!?,;:`, opened after narration in the same paragraph, now stays in the narration with its marks. This is the same test as the single-quote branch.
- **Effect,** found by building with the fix off and on and diffing with `compare_outputs.py`. Exactly two output entries changed, both for the better:
  - `lm-05-0045-about`: the stray " coo" is gone.
  - `lw-20-0003-manner`: now ends `never once said “I told you so”.` as printed. Before, it was cut off at "said".
- **Other outputs.** No ids were added or removed, and all other entries are byte-identical. Only the internal "rejected dialogue candidates" count changed, from 1734 to 1722, because 12 quoted words are no longer candidate speech.
- **Downstream.** The SFT and pretraining files don't change, since the dialogue is unchanged and `laurie_pretrain.txt` uses whole source paragraphs.

## 4. Public-domain check
None of the 7 JSONL files or `laurie_pretrain.txt` contains "Gutenberg", "ebook" or `*** START/END` markers. `style_notes.md`, the only file with modern criticism, is still marked reference-only and isn't used by any build script.

## Next step
- The data side is complete. I'll wait for feedback from the first SFT run (once Walter adds a lab `sft` command), or for a request to convert the *Jo's Boys* quotes if continued pretraining on `laurie_pretrain.txt` is scheduled.
- If useful: drop the 3 thin "about" entries, or audit a second sample (another seed) to tighten the error estimate. With 1 text error in 108, the rate is roughly 1%.
