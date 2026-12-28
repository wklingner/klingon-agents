#!/usr/bin/env python3
"""Snapshot or compare the JSONL outputs, by id. Standard library only.

    python3 -I data/compare_outputs.py save DIR    copy the outputs to DIR
    python3 -I data/compare_outputs.py diff DIR    print entries that differ from DIR
"""
import json
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
FILES = ["laurie_dialogue.jsonl", "about_laurie.jsonl", "laurie_manner.jsonl",
         "laurie_letters.jsonl", "review.jsonl"]


def load(path):
    return {r["id"]: r for r in map(json.loads, open(path, encoding="utf-8"))}


def main():
    cmd, other = sys.argv[1], pathlib.Path(sys.argv[2])
    if cmd == "save":
        other.mkdir(parents=True, exist_ok=True)
        for f in FILES:
            shutil.copy(HERE / f, other / f)
        return
    for f in FILES:
        old, new = load(other / f), load(HERE / f)
        for i in sorted(old.keys() - new.keys()):
            print(f"{f} REMOVED {i}: {old[i]['text'][:200]}")
        for i in sorted(new.keys() - old.keys()):
            print(f"{f} ADDED {i}: {new[i]['text'][:200]}")
        for i in sorted(old.keys() & new.keys()):
            if old[i] != new[i]:
                for k in sorted(set(old[i]) | set(new[i])):
                    if old[i].get(k) != new[i].get(k):
                        print(f"{f} CHANGED {i} [{k}]\n   old: {old[i].get(k)}\n   new: {new[i].get(k)}")


if __name__ == "__main__":
    main()
