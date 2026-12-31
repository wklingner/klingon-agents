#!/usr/bin/env python3
"""Every back-and-forth of speech in the three books, as a script, for sft.py --book.

    python3 -I data/build_laurie.py     (first: downloads data/raw/, writes the jsonl)
    python3 -I data/build_exchanges.py
    python3 -I data/build_exchanges.py --them   (variant: every label but Laurie -> Them)

Writes exchanges.txt and exchanges_report.json, or with --them
exchanges_them.txt and exchanges_them_report.json (the same lines; only the
labels differ, so it matches the plain SFT layout, --names off; "Them: " is
longer than "Jo: ", so a few blocks split differently: 1,135 vs 1,132).

Why: the scenes A/B (laurie_scenes.txt vs laurie_pretrain.txt for DAPT) tied at
heldout_bpc 1.373 vs 1.370, and the replies still do not answer the line before
them. Both DAPT files are prose. This one is laid out like the SFT data,
"Label: line" with one speaker per line and a blank line between exchanges, so
DAPT can teach "the next line answers the last one" in the layout SFT uses,
from ~10x more exchanges than Laurie's own.

How it is made:
  - A run is a series of paragraphs in one chapter that each hold speech. A
    paragraph with no speech, a speech that runs on into the next paragraph,
    or a thought of Laurie's ends the run. Runs of one line are dropped.
  - The line is the paragraph's speech with the narration taken out
    (build_laurie.segment/join_speech, the code that made laurie_dialogue.jsonl).
  - Label: "Laurie" only for the paragraphs in laurie_dialogue.jsonl (checked by
    hand there; his text is taken from that file). Otherwise the name from the
    speech tag if it is a person named 5+ times as a speaker; "Grandfather" for
    the old Mr. Laurence; "Them" when the tag is missing, a pronoun, or could be
    Laurie (a Laurie name on a paragraph that is not in laurie_dialogue.jsonl).
    So no one else's line is ever labelled Laurie.
  - Quotes are made straight, line breaks become spaces (build_sft.clean).

What stays out: the held-out chapters (read from build_sft.py), the forged
letter, and every word not by Alcott except the speaker labels.
"""
import collections
import hashlib
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
THEM = "--them" in sys.argv[1:]
OUT = "exchanges_them.txt" if THEM else "exchanges.txt"
MIN_SPEAKER = 5          # a name needs this many tagged lines to become a label
CTX = 1024               # a run is split so each block fits sft.py's context


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bl = module("build_laurie")
bp = module("build_pretrain")
bs = module("build_sft")

# names as tagged -> one label per person
SAME = {"Mrs. Bhaer": "Jo", "Mrs Jo": "Jo", "Mrs. Jo": "Jo", "Aunt Jo": "Jo",
        "Mother Bhaer": "Jo", "Mr. Bhaer": "Bhaer", "Professor": "Bhaer",
        "Father Bhaer": "Bhaer", "Uncle Fritz": "Bhaer", "Mr. Brooke": "John Brooke",
        "Mrs. Brooke": "Meg", "Aunt Meg": "Meg", "Mrs. Meg": "Meg", "Mrs Meg": "Meg",
        "Sally": "Sallie", "Tom": "Tommy",
        # "John" is Mr. Brooke in Little Women but Demi in Jo's Boys; "May" is unclear
        "John": "Them", "May": "Them",
        "Mrs. Laurence": "Amy", "Aunt Amy": "Amy", "Mr. March": "Father",
        "Marmee": "Mrs. March", "Mother": "Mrs. March", "Mamma": "Mrs. March"}


def norm(text):
    return re.sub(r"[\W_]+", " ", text.translate(bp.STRAIGHT)).strip().lower()


# a label whose own name is used as a vocative in the line is wrong (the tag
# found another person in the narration: "Beth hugged ..., Jo ... said,
# '... don't wail, Beth.'"), so it becomes Them. See data/audit_speakers.py.
OWN_NAME = {"Jo": "Jo", "Meg": "Meg", "Amy": "Amy", "Beth": "Beth", "Dan": "Dan",
            "Nat": "Nat", "Demi": "Demi", "Nan": "Nan", "Daisy": "Daisy",
            "Tommy": "Tommy|Tom", "Rob": "Rob|Robby", "Emil": "Emil", "Josie": "Josie",
            "Bhaer": "Fritz", "Ted": "Ted|Teddy"}


def names_self(lab, line):
    word = OWN_NAME.get(lab)
    return bool(word) and bool(re.search(
        r"(?:^|[,.!?;:\u2014-]\s*|\b(?:[Oo]h|[Dd]ear|[Mm]y|[Ww]ell|[Cc]ome|[Yy]es|[Nn]o) )"
        r"(?:%s)(?=\s*(?:[,.!?;:\u2014-]|$))" % word, line))


def label_for(who, name):
    if who != "other" or not name or name[0].islower():
        return "Them"
    name = re.sub(r"^(?:old|young|poor|little|Old|Young|Poor|Little) ", "", name)
    return SAME.get(name, name)


def main():
    held = bp.heldout()
    forged = [l for r in bp.load("laurie_letters.jsonl") if r["form"] == "forgery"
              for l in r["text"].split("\n")]
    laurie = {r["id"][:10]: r for r in bp.load("laurie_dialogue.jsonl")}
    stats = collections.Counter()
    runs = []                                   # [(book, [(label, text)])]
    for book in bl.BOOKS:
        text, _ = bl.download(book)
        chaps = bl.chapters(bl.strip_gutenberg(text))
        names = bl.find_names(chaps)
        for n, paras in enumerate(chaps, 1):
            ck = "%s-%02d" % (book["key"], n)
            if ck in held:
                stats["held-out chapters skipped"] += 1
                continue
            run, carry = [], False
            for i, p in enumerate(paras):
                pid = "%s-%04d" % (ck, i)
                segs, still_open = bl.segment(p, book["quotes"])
                speech = carry is False and any(k == "q" for k, _ in segs)
                bad = (still_open or pid in bs.NOT_SAID_TO_ANYONE
                       or any(l[:40] and bp.clean(l[:40]) in bp.clean(p) for l in forged))
                if not speech or bad:
                    if len(run) > 1:
                        runs.append((book["title"], run))
                    run, carry = [], still_open
                    if bad:
                        stats["paragraphs that end a run (run-on/thought/forgery)"] += 1
                    continue
                if pid in laurie:
                    lab, line = "Laurie", laurie[pid]["text"]
                else:
                    who, name = bl.speaker(segs, book["key"], n, names)
                    if book["key"] == "lw" and who in ("other", "ambiguous") and name \
                            and "Laurence" in name and re.search(r"[Oo]ld", name):
                        lab = "Grandfather"
                    elif name and bl.LAURIE_FORM.fullmatch(name):
                        lab = "Them"            # could be him; his lines come from the jsonl
                    else:
                        lab = label_for(who, name)
                    line = bl.join_speech(segs)
                line = bs.clean(line)
                if lab != "Laurie" and names_self(lab, line):
                    lab = "Them"
                    stats["labels that name themselves -> Them"] += 1
                if line:
                    run.append((lab, line))
            if len(run) > 1:
                runs.append((book["title"], run))

    # rare labels become Them
    count = collections.Counter(l for _, r in runs for l, _ in r)
    keep = {l for l, c in count.items() if c >= MIN_SPEAKER} | {"Laurie", "Them"}
    blocks, per_book = [], collections.Counter()
    for title, run in runs:
        run = [(l if l in keep and (l == "Laurie" or not THEM) else "Them", t)
               for l, t in run]
        cur = []
        for lab, t in run:
            line = "%s: %s\n" % (lab, t)
            if len(line.encode("utf-8")) > CTX:
                stats["lines over CTX dropped"] += 1
                if len(cur) > 1:
                    blocks.append((title, cur))
                cur = []
                continue
            if cur and len("".join(cur + [line]).encode("utf-8")) > CTX:
                if len(cur) > 1:
                    blocks.append((title, cur))
                cur = cur[-1:]          # keep the line being answered
            cur.append(line)
        if len(cur) > 1:
            blocks.append((title, cur))
    body = "\n".join("".join(b) for _, b in blocks)
    for title, b in blocks:
        per_book[title] += len(("".join(b) + "\n").encode("utf-8"))

    flat = norm(body)
    leaks = [t["text"][:60] for l in open(HERE / "sft_heldout.jsonl", encoding="utf-8")
             for t in json.loads(l)["turns"] if len(t["text"]) >= 25 and norm(t["text"]) in flat]
    if leaks:
        sys.exit("held-out text in exchanges: %s" % leaks[:5])
    if re.search(r"gutenberg", body, re.I):
        sys.exit("'Gutenberg' found in exchanges")
    lines = [l for _, b in blocks for l in b]
    labels = collections.Counter(l.split(":", 1)[0] for l in lines)
    laurie_lines = labels["Laurie"]
    (HERE / OUT).write_text(body, encoding="utf-8")
    report = dict(file=OUT, heldout_chapters=sorted(held), blocks=len(blocks),
                  lines=len(lines), counts=dict(stats), bytes=len(body.encode("utf-8")),
                  words=len(body.split()), bytes_by_book=dict(per_book),
                  labels=dict(labels.most_common()),
                  laurie_line_share=round(laurie_lines / len(lines), 3),
                  heldout_leaks=0,
                  sha256=hashlib.sha256(body.encode("utf-8")).hexdigest())
    (HERE / OUT.replace(".txt", "_report.json")).write_text(json.dumps(report, indent=2) + "\n",
                                                encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
