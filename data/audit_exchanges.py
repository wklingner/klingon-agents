#!/usr/bin/env python3
"""Print a seeded random sample of Laurie replies in an exchanges file, each
with the line before it, so a person can check that he answers that line.

    python3 -I data/audit_exchanges.py data/exchanges.txt [n] [seed]
"""
import random
import sys


def pairs(path):
    out, starts = [], 0
    for block in open(path, encoding="utf-8").read().split("\n\n"):
        lines = block.strip("\n").split("\n")
        starts += lines[0].startswith("Laurie:")
        for i in range(1, len(lines)):
            if lines[i].startswith("Laurie:"):
                out.append((lines[i - 1], lines[i]))
    return out, starts


def main():
    path = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 25
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 13
    ps, starts = pairs(path)
    print("Laurie replies with a line before them: %d" % len(ps))
    print("blocks that start with Laurie: %d" % starts)
    random.seed(seed)
    for before, reply in random.sample(ps, min(n, len(ps))):
        print("> " + before[:170])
        print("  " + reply[:170])
        print()


if __name__ == "__main__":
    main()
