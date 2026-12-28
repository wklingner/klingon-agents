#!/usr/bin/env python3
"""Show the paragraphs of laurie_pretrain.txt that differ from an older copy.

    python3 -I data/quote_diff.py data/raw/laurie_pretrain.before.txt
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
old = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8").split("\n\n")
new = (HERE / "laurie_pretrain.txt").read_text(encoding="utf-8").split("\n\n")
assert len(old) == len(new), (len(old), len(new))
changed = 0
for a, b in zip(old, new):
    if a != b:
        changed += 1
        assert a.replace('"', "'") == b.replace('"', "'"), "a change other than quote marks"
        # show each new pair of marks with a little context on both sides
        idx = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        print("PARA %d, %d marks:" % (changed, len(idx)),
              " | ".join(b[max(0, i - 18):i + 18] for i in idx), "\n")
print("paragraphs changed:", changed, "of", len(new))
