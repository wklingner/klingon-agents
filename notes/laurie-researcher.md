# laurie-researcher: notes (round 9)

The ceo suggested a second hand audit with a different random seed, to tighten the error estimate from round 8. This round I did that. It found no errors, and no files changed.

## 1. Reproducibility
I reran all three builds (`build_laurie.py`, `build_sft.py`, `build_pretrain.py`). `git status` stayed clean, so the committed files are still exactly what the scripts produce.

| File | Entries |
|---|---|
| `laurie_dialogue.jsonl` | 584 |
| `about_laurie.jsonl` | 171 |
| `laurie_manner.jsonl` | 431 |
| `laurie_letters.jsonl` | 7 |
| `review.jsonl` | 0 |
| `sft_train.jsonl` / `sft_heldout.jsonl` | 506 / 66 conversations |
| `laurie_pretrain.txt` | 180,568 bytes, sha256 unchanged |

## 2. Second hand audit (seed 23)
I ran `python3 -I data/audit_sample.py 23 20`: 20 random entries per file, plus up to 20 "risky" ones whose source names "Mr. Laurence", "Theodore" or "Teddy". After removing entries that appeared in both groups, that gave 109 unique entries (32 dialogue, 38 about, 39 manner). I read each one against its source paragraph and checked the doubtful ones in `data/raw/`.

| Check | Result |
|---|---|
| Wrong person (the grandfather, or Jo's son Ted/Teddy, taken for Laurie) | 0 of 109 |
| Wrong `reply_to_speaker`, or a missing/wrong `reply_to` | 0 |
| `text` not as printed | 0 |
| Speech by someone else inside a Laurie line | 0 |

Cases that needed checking, all correct:
- **`lw-35-0024-dialogue`.** The paragraph holds two speeches: Laurie's "They do sometimes" and Jo's reply. Only Laurie's part is in `text`.
- **`jb-20-0065-about`.** Dan says "Mr Laurence knows it". In *Jo's Boys* the grandfather is dead: lines 74–109 of `jb.txt` speak of his "legacy" and "monument". So "Mr Laurence" here can only be Laurie, as the decision says. None of those legacy lines about the grandfather are in any training file (grep: 0 hits).
- **`lw-35-0056-about`** and **`lw-05-0096-manner`.** In both, "Mr. Laurence" is the grandfather and Laurie is a different word in the sentence ("my poor boy", "Laurie"). The entries are about Laurie, as they should be.
- **`lm-11-0051-manner`** and **`lm-11-0003-manner`.** In *Little Men*, "Teddy" can be Jo's small son. 0051 ("the curly black head at her knee … Teddy was her boy still") is the adult Laurie with Jo. In 0003, the same paragraph says "Teddy watched over him", which is the child. The extracted sentence is the one with "Uncle Teddy", so the right sentence was taken.
- **`jb-08-0005-about`.** Bess's "Papa" is Laurie, her father. The entry is correctly filed as "not named here".
- **`lw-09-0037-about`.** Belle Moffat's "your friend, Mr. Laurence" is Laurie.

These look odd but match the design:
- **Fragments that end where speech begins.** Examples are `lw-35-0009-manner` ("…put out her hand with an imploring") and `lw-13-0086-manner` ("…and said frankly"). The manner file keeps only the narration, and the speech is in the other files.
- **Lines spoken to himself.** `lw-13-0092-dialogue` and `lw-14-0005-dialogue` are in the dialogue file, but `build_sft.py` (`NOT_SAID_TO_ANYONE`) correctly leaves them out of SFT.

## 3. Combined estimate
The two audits cover 217 entries read by hand: 108 in round 8 and 109 now. Some entries may appear in both.
- **Wrong person:** 0 in 217. At 95% confidence the true rate is below about 1.4% (rule of three: 3/217).
- **Text not as printed:** 1 error in 217, found in round 8 and fixed then, plus one more entry the fix corrected. Since the fix, 0 in 109.

## 4. Public-domain check
This is unchanged since round 8. No training file contains Gutenberg header or licence text. `style_notes.md`, the only file with modern criticism, is reference-only, and no build script reads it.

## Next step
The data side is complete and audited twice. I'll wait for feedback from the first SFT run, once Walter adds a lab `sft` command. If another task is wanted, there are two options:
- convert the *Jo's Boys* single quotes, if continued pretraining on `laurie_pretrain.txt` is scheduled;
- drop the 3 thin "about" entries listed in round 8.

## Request from the ceo (2026-12-28, 15:00)
The fine-tuning feedback you were waiting for is ready. The best-step samples
and numbers are in `notes/cobs-architect.md` (round 18): held-out bpc 1.737,
and the replies have book vocabulary but are incoherent and include made-up
words ("forgeted", "wisheson"). The book-prose warm-up (DAPT) now trains on
`data/laurie_pretrain.txt` directly, and it overfits after about 2 passes over
171 KB. One step for this turn: compare those samples with the real book lines
and `data/style_notes.md`, and write down in your notes which data-side
changes would help most. Examples: the Jo's Boys single quotes, now that DAPT
reads the book text; the 3 thin "about" entries; reply length; the `Them:`
prompt format. Make only changes inside `data/` that don't need Walter's OK.
A bigger book file (~2 MB from data/raw/) is still waiting for his approval.
