#!/usr/bin/env python3
"""Plain-text pretraining file about Laurie, from the files build_laurie.py writes.

    python3 -I data/build_laurie.py     (first)
    python3 -I data/build_pretrain.py

Writes laurie_pretrain.txt and pretrain_report.json.

What goes in, in book order (Little Women, Little Men, Jo's Boys):
  - the whole paragraph ("source") of every entry in about_laurie.jsonl and
    laurie_manner.jsonl. Whole paragraphs read as prose; the extracted "text"
    fields are fragments. A paragraph used by several entries appears once.
  - his letters from laurie_letters.jsonl, at the place they occur, except the
    forged love letter in Brooke's name (form "forgery").
What stays out:
  - the held-out chapters of build_sft.py, so the SFT test set stays unseen;
  - every word not by Alcott: no headings, labels or ids.
Paragraphs are separated by a blank line. Quotes are made straight and line breaks
become spaces, as in build_sft.py; a letter keeps one paragraph per line.
"""
import collections
import hashlib
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
OUT = "laurie_pretrain.txt"
BOOKS = {"Little Women": 0, "Little Men": 1, "Jo's Boys": 2}
STRAIGHT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def heldout():
    """The held-out chapters, read from build_sft.py so the two cannot disagree."""
    src = (HERE / "build_sft.py").read_text(encoding="utf-8")
    m = re.search(r"^HELDOUT = (\{[^}]*\})", src, re.M)
    if not m:
        raise SystemExit("HELDOUT not found in build_sft.py")
    return set(re.findall(r'"([a-z]{2}-\d\d)"', m.group(1)))


def clean(text):
    return re.sub(r"[ \t]+", " ", text.translate(STRAIGHT)).strip()


def load(name):
    return [json.loads(l) for l in open(HERE / name, encoding="utf-8")]


def main():
    held = heldout()
    pieces = {}                 # (book, chapter, paragraph) -> (kind, text)
    used = collections.Counter()
    for name in ("about_laurie.jsonl", "laurie_manner.jsonl"):
        for r in load(name):
            key = (BOOKS[r["book"]], r["chapter"], int(r["id"][6:10]))
            if r["id"][:5] in held:
                used["held out"] += 1
                continue
            text = clean(r["source"].replace("\n", " "))
            if key in pieces and pieces[key][1] != text:
                raise SystemExit("%s: two different paragraphs at one place" % r["id"])
            used["shared paragraph" if key in pieces else name] += 1
            pieces[key] = ("paragraph", text)
    letters = 0
    for r in load("laurie_letters.jsonl"):
        if r["id"][:5] in held or r["form"] == "forgery":
            used["letter left out"] += 1
            continue
        # just after the paragraph that introduces it; .5 sorts it there
        key = (BOOKS[r["book"]], r["chapter"], int(r["id"][6:10]) + 0.5)
        text = "\n".join(clean(p) for p in r["text"].split("\n"))
        for k, (_, para) in pieces.items():
            if text.split("\n")[0][:40] in para:
                raise SystemExit("letter %s is already in paragraph %s" % (r["id"], k))
        pieces[key] = ("letter", text)
        letters += 1

    order = sorted(pieces)
    body = "\n\n".join(pieces[k][1] for k in order) + "\n"
    (HERE / OUT).write_text(body, encoding="utf-8")
    per_book = collections.Counter()
    for k in order:
        per_book[list(BOOKS)[k[0]]] += len(pieces[k][1].encode("utf-8"))
    report = dict(
        file=OUT, heldout_chapters=sorted(held),
        paragraphs=sum(v[0] == "paragraph" for v in pieces.values()),
        letters=letters, entries_used=dict(used), bytes=len(body.encode("utf-8")),
        words=len(body.split()), bytes_by_book=dict(per_book),
        sha256=hashlib.sha256(body.encode("utf-8")).hexdigest())
    (HERE / "pretrain_report.json").write_text(json.dumps(report, indent=2) + "\n",
                                               encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
