#!/usr/bin/env python3
"""Print a fixed random sample of entries for a hand audit. Standard library only.

    python3 -I data/audit_sample.py            (seed 9, 20 per file + risky matches)

"Risky" = the source paragraph names "Mr. Laurence", "Theodore" or "Teddy",
where the grandfather (or, in Jo's Boys, Jo's son Ted) could be meant.
"""
import json
import pathlib
import random
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
FILES = ["laurie_dialogue.jsonl", "about_laurie.jsonl", "laurie_manner.jsonl"]
RISKY = re.compile(r"Mr\.\s+Laurence|Theodore|Teddy")


def main():
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else 9
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    rng = random.Random(seed)
    for name in FILES:
        rows = [json.loads(l) for l in open(HERE / name, encoding="utf-8")]
        risky = [r for r in rows if RISKY.search(r["source"])]
        pick = rng.sample(rows, n)
        pick_risky = rng.sample(risky, min(n, len(risky)))
        print(f"##### {name}: {len(rows)} rows, {len(risky)} risky")
        for tag, group in (("RANDOM", pick), ("RISKY", pick_risky)):
            for r in group:
                print(f"--- {tag} {r['id']} [{r['rule']}]"
                      f" speaker={r.get('speaker', '')}"
                      f" reply_to_speaker={r.get('reply_to_speaker', '')}")
                if r.get("reply_to"):
                    print("  REPLY_TO:", r["reply_to"][:300])
                print("  TEXT:", r["text"][:400])
                if r["source"] != r["text"]:
                    print("  SOURCE:", r["source"][:500])


if __name__ == "__main__":
    main()
