#!/usr/bin/env python3
"""Plain-text file of the scenes where Laurie speaks, for sft.py --book.

    python3 -I data/build_laurie.py     (first: downloads data/raw/, writes the jsonl)
    python3 -I data/build_scenes.py

Writes laurie_scenes.txt and scenes_report.json.

laurie_pretrain.txt is narration *about* him. This file is his conversations:
for every line in laurie_dialogue.jsonl it takes the paragraphs from the line he
answers (or the paragraph before his line, if he speaks first) to the paragraph
after his line, as printed in the book. Windows that touch or overlap are merged
into one scene. Scenes come in book order, one paragraph per line block,
separated by a blank line, the same layout as laurie_pretrain.txt.

What stays out:
  - the held-out chapters of build_sft.py (read from it, so they cannot disagree);
  - the paragraphs of the forged love letter in Brooke's name (lw-21);
  - every word not by Alcott: no headings, labels or ids.
Quotes are made straight and Jo's Boys speech marks become double quotes, with
the same code as build_pretrain.py.
"""
import collections
import hashlib
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
OUT = "laurie_scenes.txt"
LOOKBACK = 6        # how many paragraphs back to look for the line he answers


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bl = module("build_laurie")
bp = module("build_pretrain")


def norm(text):
    """Compare text with quotes and spacing ignored."""
    return re.sub(r"[\W_]+", " ", text.translate(bp.STRAIGHT)).strip().lower()


def main():
    held = bp.heldout()
    forged = [l for r in bp.load("laurie_letters.jsonl") if r["form"] == "forgery"
              for l in r["text"].split("\n")]
    rows = bp.load("laurie_dialogue.jsonl")
    stats = collections.Counter()
    body_parts, per_book, scenes = [], collections.Counter(), 0
    left_alone = []         # Jo's Boys paragraphs whose quote marks don't pair up
    for book in bl.BOOKS:
        text, _ = bl.download(book)
        chaps = bl.chapters(bl.strip_gutenberg(text))
        windows = collections.defaultdict(list)       # chapter -> [(a, b)]
        for r in rows:
            if r["id"][:2] != book["key"]:
                continue
            if r["id"][:5] in held:
                stats["lines in held-out chapters"] += 1
                continue
            n, idx = r["chapter"], int(r["id"][6:10])
            paras = chaps[n - 1]
            if norm(r["source"])[:60] not in norm(paras[idx]):
                sys.exit("%s: his line is not in paragraph %d" % (r["id"], idx))
            start = max(idx - 1, 0)
            if r["reply_to"]:
                key = norm(r["reply_to"])[:30]
                hit = next((i for i in range(idx, max(idx - LOOKBACK, 0) - 1, -1)
                            if key in norm(paras[i])), None)
                if hit is None:
                    stats["reply not found nearby"] += 1
                else:
                    start = min(start, hit)
                    stats["reply found"] += 1
            windows[n].append((start, min(idx + 1, len(paras) - 1)))
            stats["lines used"] += 1
        for n in sorted(windows):
            merged = []
            for a, b in sorted(windows[n]):
                if merged and a <= merged[-1][1] + 1:
                    merged[-1][1] = max(merged[-1][1], b)
                else:
                    merged.append([a, b])
            for a, b in merged:
                out = []
                for i, p in enumerate(chaps[n - 1][a:b + 1], a):
                    if any(l[:40] and bp.clean(l[:40]) in bp.clean(p) for l in forged):
                        stats["forged-letter paragraphs left out"] += 1
                        continue
                    if book["key"] == "jb":
                        p, ok = bp.jb_quotes(p)
                        if not ok:
                            left_alone.append("jb-%02d-%04d" % (n, i))
                    out.append(bp.clean(p))
                if out:
                    scenes += 1
                    stats["paragraphs"] += len(out)
                    body_parts += out
                    per_book[book["title"]] += sum(len(p.encode("utf-8")) + 2 for p in out)
    body = "\n\n".join(body_parts) + "\n"

    # leak check: no held-out reply of 25+ characters may appear in the file
    flat = norm(body)
    leaks = []
    for l in open(HERE / "sft_heldout.jsonl", encoding="utf-8"):
        for t in json.loads(l)["turns"]:
            if len(t["text"]) >= 25 and norm(t["text"]) in flat:
                leaks.append(t["text"][:60])
    if leaks:
        sys.exit("held-out text in the scenes: %s" % leaks[:5])
    if re.search(r"gutenberg", body, re.I):
        sys.exit("'Gutenberg' found in the scenes")

    (HERE / OUT).write_text(body, encoding="utf-8")
    report = dict(file=OUT, heldout_chapters=sorted(held), scenes=scenes,
                  counts=dict(stats), bytes=len(body.encode("utf-8")),
                  words=len(body.split()), bytes_by_book=dict(per_book),
                  quote_marks=body.count('"'), jb_quotes_left_alone=left_alone,
                  heldout_leaks=0,
                  sha256=hashlib.sha256(body.encode("utf-8")).hexdigest())
    (HERE / "scenes_report.json").write_text(json.dumps(report, indent=2) + "\n",
                                             encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
