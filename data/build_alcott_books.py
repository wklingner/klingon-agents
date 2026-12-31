#!/usr/bin/env python3
"""The full text of the three novels, for DAPT (sft.py --book), without the held-out chapters.

    python3 -I data/build_alcott_books.py     -> data/raw/alcott_books.txt (git-ignored)

It downloads the three books into data/raw/ itself if they are missing (as
build_laurie.download does), so it needs nothing that is not in the repo. That
means the lab can build the file the way pretrain.py builds the fiction corpus,
and no ~2 MB file has to be committed. --out PATH writes somewhere else.

Always writes data/alcott_books_report.json (small; it goes in the repo). It
records the sha256 of each raw download and of the output, so a build on the lab
can be checked against this one.

Why: DAPT carries most of the SFT gain (heldout_bpc 1.737 -> 1.355), but every
DAPT file so far is 0.17-0.69 MB of Laurie-centred text, and DAPT stops improving
after about 2 passes over it. The three books together are about 2 MB of Alcott.

What goes in: every chapter of Little Women (#514), Little Men (#2788) and Jo's
Boys (#3499), in book order, with the Gutenberg header and licence stripped
(build_laurie.strip_gutenberg) and the table of contents skipped. Paragraphs are
separated by a blank line, line breaks become spaces, quotes are made straight
(build_pretrain.clean), and Jo's Boys speech marks are swapped to double quotes
(build_pretrain.jb_quotes) so all three books mark speech the same way.
Paragraphs printed all in capitals (headings, signatures) are dropped, as
build_laurie.paragraphs does everywhere else.
What stays out: the held-out chapters read from build_sft.py, chapter headings,
and every word not by Alcott. The script stops if any held-out SFT line (25+
chars) or the word "Gutenberg" is found in the output.
"""
import collections
import hashlib
import importlib.util
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent


def module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bl = module("build_laurie")
bp = module("build_pretrain")


def norm(text):
    return re.sub(r"[\W_]+", " ", text.translate(bp.STRAIGHT)).strip().lower()


def main():
    args = sys.argv[1:]
    out = pathlib.Path(args[args.index("--out") + 1]) if "--out" in args else HERE / "raw" / "alcott_books.txt"
    held = bp.heldout()
    stats = collections.Counter()
    per_book, parts, raw_sha = collections.Counter(), [], {}
    for book in bl.BOOKS:
        text, sha = bl.download(book)
        raw_sha[book["key"]] = sha
        chaps = bl.chapters(bl.strip_gutenberg(text))
        if len(chaps) != book["chapters"]:
            sys.exit("%s: %d chapters, expected %d" % (book["title"], len(chaps), book["chapters"]))
        for n, paras in enumerate(chaps, 1):
            if "%s-%02d" % (book["key"], n) in held:
                stats["held-out chapters skipped"] += 1
                continue
            for p in paras:
                if book["key"] == "jb":
                    p, ok = bp.jb_quotes(p)
                    stats["jb paragraphs with quotes left alone"] += not ok
                p = bp.clean(p)
                if p:
                    parts.append(p)
                    per_book[book["title"]] += len(p.encode("utf-8")) + 2
            stats["chapters kept"] += 1
    body = "\n\n".join(parts) + "\n"

    flat = norm(body)
    leaks = [t["text"][:60] for l in open(HERE / "sft_heldout.jsonl", encoding="utf-8")
             for t in json.loads(l)["turns"] if len(t["text"]) >= 25 and norm(t["text"]) in flat]
    if leaks:
        sys.exit("held-out text in alcott_books: %s" % leaks[:5])
    if re.search(r"gutenberg", body, re.I):
        sys.exit("'Gutenberg' found in alcott_books")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")
    out = out.resolve()
    report = dict(file=str(out.relative_to(HERE.parent)) if HERE.parent in out.parents else str(out),
                  raw_sha256=raw_sha, heldout_chapters=sorted(held), counts=dict(stats), paragraphs=len(parts),
                  bytes=len(body.encode("utf-8")), words=len(body.split()),
                  bytes_by_book=dict(per_book), heldout_leaks=0,
                  sha256=hashlib.sha256(body.encode("utf-8")).hexdigest())
    (HERE / "alcott_books_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
