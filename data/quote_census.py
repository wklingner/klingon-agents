#!/usr/bin/env python3
"""Count quote marks in data/raw/*.txt and data/laurie_pretrain.txt.

    python3 -I data/quote_census.py
"""
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
MARKS = ["\u2018", "\u2019", "\u201c", "\u201d", '"', "'"]
for path in [HERE / "raw" / "lw.txt", HERE / "raw" / "lm.txt", HERE / "raw" / "jb.txt",
             HERE / "laurie_pretrain.txt"]:
    text = path.read_text(encoding="utf-8")
    print(path.name, " ".join("U+%04X=%d" % (ord(m), text.count(m)) for m in MARKS))
