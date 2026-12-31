#!/usr/bin/env python3
"""A Laurie-weighted DAPT file (sft.py --book): the three novels plus extra copies of Laurie's exchanges.

    python3 -I data/build_laurie_mix.py [--copies 3] [--heldout 0.05] [--out PATH]
        -> data/raw/laurie_mix.txt (git-ignored) and data/laurie_mix_report.json

Why: the evaluator saw the fine-tuned model, speaking as Laurie, call Jo "Father"
and talk about "Laurie" in the third person. The labels in data/exchanges.txt are
correct (audit_speakers.py, round 15). In the plain books, though, Laurie's own
speech is about 3% of the text, and in exchanges.txt it is 9.5%. Most lines that
name Laurie are said by others. This file gives his voice more weight during DAPT
without adding any new text.

What goes in, in this order:
  1. --copies copies of every block of data/exchanges.txt that has at least one
     `Laurie:` line (202 blocks; in them Laurie's lines are about 42% of the bytes).
     These are the "Laurie lines first". sft.py's DAPT takes random chunks, so
     the order doesn't matter. What matters is the extra weight, and that
     everything repeated sits before the held-out tail.
  2. data/raw/alcott_books.txt, unchanged. It is built with
     build_alcott_books.py if it is missing.
sft.py holds out the last --book_heldout fraction (default 0.05) of the file.
That tail falls inside Jo's Boys. Any Laurie block with a line (25+ chars) found
in the tail is dropped, so book_bpc is still measured on text DAPT never saw.
The script stops if a held-out SFT line (sft_heldout.jsonl) or "Gutenberg" is in
the output. Every word is Alcott's (Gutenberg #514, #2788, #3499, headers
stripped), apart from the speaker labels.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
STRAIGHT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})


def norm(text):
    return re.sub(r"[\W_]+", " ", text.translate(STRAIGHT)).strip().lower()


def opt(args, name, default, kind):
    return kind(args[args.index(name) + 1]) if name in args else default


def main():
    args = sys.argv[1:]
    copies = opt(args, "--copies", 3, int)
    frac = opt(args, "--heldout", 0.05, float)
    out = pathlib.Path(opt(args, "--out", str(HERE / "raw" / "laurie_mix.txt"), str))
    books_path = HERE / "raw" / "alcott_books.txt"
    if not books_path.exists():
        report = HERE / "alcott_books_report.json"
        saved = report.read_bytes() if report.exists() else None
        subprocess.run([sys.executable, "-I", str(HERE / "build_alcott_books.py")],
                       check=True, stdout=subprocess.DEVNULL)
        if saved is not None:
            report.write_bytes(saved)
    books = books_path.read_text(encoding="utf-8")
    books_sha = hashlib.sha256(books.encode("utf-8")).hexdigest()

    blocks = [b for b in (HERE / "exchanges.txt").read_text(encoding="utf-8").split("\n\n") if b.strip()]
    laurie = [b.strip("\n") for b in blocks if any(l.startswith("Laurie:") for l in b.split("\n"))]

    # Size the tail from the final length; dropping blocks only shrinks the
    # front, so the tail stays inside the books part. Two passes are enough.
    keep = laurie
    for _ in range(2):
        front = "\n\n".join(keep * copies) + "\n\n" if keep and copies else ""
        total = len((front + books).encode("utf-8"))
        tail = (front + books).encode("utf-8")[int(total * (1 - frac)):].decode("utf-8", "ignore")
        assert len(tail) < len(books), "held-out tail reaches the Laurie blocks"
        flat_tail = norm(tail)
        keep = [b for b in laurie
                if not any(len(t) >= 25 and norm(t) in flat_tail
                           for t in (l.split(":", 1)[1] for l in b.split("\n") if ":" in l))]
    dropped = len(laurie) - len(keep)
    front = "\n\n".join(keep * copies) + "\n\n" if keep and copies else ""
    body = front + books

    flat = norm(body)
    leaks = [t["text"][:60] for l in open(HERE / "sft_heldout.jsonl", encoding="utf-8")
             for t in json.loads(l)["turns"] if len(t["text"]) >= 25 and norm(t["text"]) in flat]
    if leaks:
        sys.exit("held-out text in laurie_mix: %s" % leaks[:5])
    if re.search(r"gutenberg", body, re.I):
        sys.exit("'Gutenberg' found in laurie_mix")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")

    raw = body.encode("utf-8")
    cut = int(len(raw) * (1 - frac))
    train_part = raw[:cut].decode("utf-8", "ignore")
    laurie_bytes = sum(len(l.encode("utf-8")) + 1 for l in train_part.split("\n") if l.startswith("Laurie:"))
    books_laurie = sum(len(l.encode("utf-8")) + 1 for b in keep for l in b.split("\n") if l.startswith("Laurie:"))
    out = out.resolve()
    report = dict(
        file=str(out.relative_to(HERE.parent)) if HERE.parent in out.parents else str(out),
        copies=copies, heldout_fraction=frac,
        laurie_blocks=len(laurie), laurie_blocks_kept=len(keep), laurie_blocks_dropped_for_tail=dropped,
        front_bytes=len(front.encode("utf-8")), books_bytes=len(books.encode("utf-8")),
        books_sha256=books_sha, bytes=len(raw), train_bytes=cut, heldout_bytes=len(raw) - cut,
        laurie_label_bytes_in_train=laurie_bytes,
        laurie_label_share_of_train=round(laurie_bytes / cut, 4),
        laurie_label_bytes_per_copy=books_laurie,
        heldout_leaks=0, sha256=hashlib.sha256(raw).hexdigest())
    (HERE / "laurie_mix_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
