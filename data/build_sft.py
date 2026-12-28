#!/usr/bin/env python3
"""Turn laurie_dialogue.jsonl into conversations for fine-tuning the byte LM.

    python3 -I data/build_laurie.py     (first)
    python3 -I data/build_sft.py

Writes sft_train.jsonl, sft_heldout.jsonl and sft_report.json. Each row is one
conversation, in book order:

    {"id", "book", "chapter", "trimmed", "bytes",
     "turns": [{"who": "them", "name": "Jo", "text": ...},
               {"who": "laurie", "text": ...}, ...]}

"name" is the speaker as recorded in laurie_dialogue.jsonl, or null where the
book does not say.

render() below is the plain-text form to train on, "Them: ...\\nLaurie: ...\\n"
with a blank line at the end. The two labels are the only words not by Alcott.
render(turns, names=True) puts the speaker's name in place of "Them" for the people
in LABELS, so the model can learn that he talks differently to each. Everyone else
stays "Them": they have too few lines to learn a label from.
Compute the loss on Laurie's text and the newline that ends it, not on "Them".
To generate, feed the turns so far plus "Laurie:" and stop at a newline.

How conversations are made:
  - Two exchanges are joined only when the paragraphs strictly alternate, so no
    speech is missing in between. "Them" can be several people in a group scene.
  - A conversation longer than CTX bytes is split between exchanges. If a single
    exchange is too long, the other person's line loses sentences from its start,
    and as a last resort Laurie's loses sentences from its end ("trimmed": true).
  - Quotes are made straight, because the three source editions use different
    marks and the model would learn the edition. Line breaks become spaces.
  - Lines he thinks or says to himself are left out. His letters are not in
    laurie_dialogue.jsonl at all; they are in laurie_letters.jsonl.

Whole chapters are held out, so no scene is split between training and testing.
"""
import collections
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
CTX = 1024
HELDOUT = {"lw-17", "lw-32", "lw-44", "lm-21", "jb-05"}
NOT_SAID_TO_ANYONE = {
    "lw-13-0001", "lw-13-0002", "lw-13-0004", "lw-13-0092", "lw-14-0005",
    "lw-41-0003", "lw-41-0005", "lw-41-0006", "lw-41-0011", "lw-41-0012",
    "lw-41-0014", "lw-41-0020"}
STRAIGHT = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
SENTENCE = re.compile(r"(?<=[.!?;])(?<!Mr\.)(?<!Mrs\.)(?<!Dr\.)(?<!St\.) ")


def clean(text):
    return re.sub(r"\s+", " ", text.translate(STRAIGHT)).strip()


LABELS = {"Jo": "Jo", "Amy": "Amy", "Meg": "Meg", "Beth": "Beth",
          "Mrs. March": "Mrs. March", "Mr. Laurence (grandfather)": "Grandfather"}


def label(turn, names):
    if turn["who"] == "laurie":
        return "Laurie"
    return LABELS.get(turn["name"], "Them") if names else "Them"


def render(turns, names=False):
    return "".join("%s: %s\n" % (label(t, names), t["text"]) for t in turns) + "\n"


def size(turns):
    """Bytes of the longer of the two forms, so that both fit."""
    return max(len(render(turns, n).encode("utf-8")) for n in (False, True))


def fit(exchange):
    """Shorten one exchange to CTX bytes at sentence ends. Returns True if cut."""
    cut = False
    for turn, drop in ((exchange[0], 0), (exchange[-1], -1)):
        if turn["who"] != ("them" if drop == 0 else "laurie"):
            continue
        parts = SENTENCE.split(turn["text"])
        while size(exchange) > CTX and len(parts) > 1:
            parts.pop(drop)
            turn["text"] = " ".join(parts)
            cut = True
    if size(exchange) > CTX:
        raise SystemExit("still too long: %r" % exchange)
    return cut


def main():
    rows = [json.loads(l) for l in open(HERE / "laurie_dialogue.jsonl", encoding="utf-8")]
    ids = {r["id"][:10] for r in rows}
    if NOT_SAID_TO_ANYONE - ids:
        raise SystemExit("unknown ids: %s" % sorted(NOT_SAID_TO_ANYONE - ids))

    talks, last = [], None              # last = (chapter key, paragraph number)
    for r in rows:
        key, idx = r["id"][:5], int(r["id"][6:10])
        if r["id"][:10] in NOT_SAID_TO_ANYONE:
            last = None
            continue
        exchange = [dict(who="laurie", text=clean(r["text"]))]
        if r["reply_to"]:
            exchange.insert(0, dict(who="them", name=r["reply_to_speaker"],
                                    text=clean(r["reply_to"])))
        cut = fit(exchange)
        if (r["reply_to"] and last == (key, idx - 2)
                and size(talks[-1]["turns"] + exchange) <= CTX):
            talks[-1]["turns"] += exchange
            talks[-1]["trimmed"] |= cut
        else:
            talks.append(dict(id=r["id"][:10], book=r["book"], chapter=r["chapter"],
                              trimmed=cut, turns=exchange))
        last = (key, idx)

    report = {"ctx": CTX, "heldout_chapters": sorted(HELDOUT),
              "left_out_not_said_to_anyone": len(NOT_SAID_TO_ANYONE)}
    for name, held in (("sft_train.jsonl", False), ("sft_heldout.jsonl", True)):
        part = [t for t in talks if (t["id"][:5] in HELDOUT) == held]
        laurie = [u["text"] for t in part for u in t["turns"] if u["who"] == "laurie"]
        with open(HERE / name, "w", encoding="utf-8") as f:
            for t in part:
                t["bytes"] = size(t["turns"])
                f.write(json.dumps(t, ensure_ascii=False) + "\n")
        report[name] = dict(
            conversations=len(part), laurie_lines=len(laurie),
            replies_by_label=dict(collections.Counter(
                label(u, True) for t in part for u in t["turns"]
                if u["who"] == "them").most_common()),
            laurie_lines_by_book=dict(collections.Counter(
                t["book"] for t in part for u in t["turns"] if u["who"] == "laurie")),
            bytes=sum(t["bytes"] for t in part),
            laurie_bytes=sum(len(x.encode("utf-8")) for x in laurie),
            longest=max(t["bytes"] for t in part),
            trimmed=sum(t["trimmed"] for t in part),
            he_speaks_first=sum(t["turns"][0]["who"] == "laurie" for t in part))
    (HERE / "sft_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
