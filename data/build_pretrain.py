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
become spaces, as in build_sft.py; a letter keeps one paragraph per line. Jo's Boys
speech marks are first swapped to double quotes (jb_quotes), so all three books
mark speech the same way.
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


# Jo's Boys (jb.txt) prints speech in straight single quotes, the same character
# as its apostrophes, and nested speech in curly double quotes. The other two
# books print speech in double quotes. Left alone, the model would learn two
# conventions for speech. jb_quotes() swaps them to the Little Women convention:
# the speech marks become ", and a nested quote becomes '.
ELIDED = re.compile(r"'(em|tis|twas|twill|twould|cause|nough|ud|ll|re|s|t|d|Frisco)\b", re.I)
OPEN = re.compile(r"(?:(?<=^)|(?<=[\s(\u2014-]))'(?=[A-Za-z0-9_\u2014\u2018-])")
# a close mark ends a word and is followed by a space, punctuation or the end.
# "Strong" ones come right after punctuation (",' said"); "weak" ones after a
# letter ("'Ave Maria' in"), which can also be a possessive ("boys'").
CLOSE = re.compile(r"(?<=\S)'(?=\s|$|[\u2014),;:.!?-])")
STRONG = ",.!?;:\u2014\u2019-"


def jb_quotes(raw):
    """Return (converted text, True), or (raw, False) if the marks don't pair up.

    Outside speech only open marks count. Inside, speech ends at the first
    strong close mark before the next open mark, or else at the first weak one.
    """
    text = raw.replace("\u201c", "\u2018").replace("\u201d", "\u2019")
    if "''" in text:                     # a quote inside a quote: too ambiguous
        return raw, False
    opens = [m.start() for m in OPEN.finditer(text) if not ELIDED.match(text, m.start())]
    closes = [m.start() for m in CLOSE.finditer(text)]
    pairs, pos = [], 0
    while True:
        start = next((o for o in opens if o >= pos), None)
        if start is None:
            break
        nxt = next((o for o in opens if o > start), len(text))
        cands = [c for c in closes if start < c < nxt]
        strong = [c for c in cands if text[c - 1] in STRONG]
        end = (strong or cands or [None])[0]
        if end is None:
            if nxt != len(text):
                return raw, False        # unclosed speech before another open mark
            pairs.append((start, None))  # the last speech runs on into the next
            break                        # paragraph, as printed
        pairs.append((start, end))
        pos = end + 1
    out = list(text)
    for a, b in pairs:
        out[a] = "\u201c"
        if b is not None:
            out[b] = "\u201d"
    return "".join(out), True


def load(name):
    return [json.loads(l) for l in open(HERE / name, encoding="utf-8")]


def main():
    held = heldout()
    pieces = {}                 # (book, chapter, paragraph) -> (kind, text)
    used = collections.Counter()
    unpaired = []               # Jo's Boys paragraphs whose quotes were left alone
    for name in ("about_laurie.jsonl", "laurie_manner.jsonl"):
        for r in load(name):
            key = (BOOKS[r["book"]], r["chapter"], int(r["id"][6:10]))
            if r["id"][:5] in held:
                used["held out"] += 1
                continue
            src = r["source"].replace("\n", " ")
            if r["book"] == "Jo's Boys":
                src, ok = jb_quotes(src)
                if not ok and key not in pieces:
                    unpaired.append(r["id"])
            text = clean(src)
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
        jb_quotes_left_alone=unpaired,
        sha256=hashlib.sha256(body.encode("utf-8")).hexdigest())
    (HERE / "pretrain_report.json").write_text(json.dumps(report, indent=2) + "\n",
                                               encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
