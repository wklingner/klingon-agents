#!/usr/bin/env python3
"""Look for lines in an exchanges file that may carry the wrong speaker label.

    python3 -I data/audit_speakers.py data/exchanges.txt [--show N]

Why: laurie-evaluator (round 31) saw the fine-tuned model, as Laurie, call the
other speaker "Father" and say "I will go and see Laurie". This checks whether
the training lines teach that, or whether it comes from elsewhere.

Checks (text only; reads nothing but the file given):
  self_address   a line whose speaker uses his or her own name as a vocative
                 ("Jo: ..., Jo, ..."), a sign the label is wrong
  laurie_self    a Laurie line naming Laurie/Teddy/Theodore outside a quote
                 inside the line (him in the third person)
  laurie_parent  a Laurie line addressing "Father"/"Mother"/"Mamma"/"Papa"
                 (his parents are dead; he says "Grandpa" or "sir")
  same_twice     two lines in a row with the same named label (not Them)
And counts: lines that mention Laurie by name, per label.
"""
import collections
import re
import sys

LAURIE = r"(?:Laurie|Teddy|Theodore)"
OWN = {"Laurie": LAURIE, "Jo": r"Jo", "Meg": r"Meg", "Amy": r"Amy", "Beth": r"Beth",
       "Dan": r"Dan", "Nat": r"Nat", "Demi": r"Demi", "Nan": r"Nan", "Daisy": r"Daisy",
       "Tommy": r"Tommy|Tom", "Rob": r"Rob|Robby", "Emil": r"Emil", "Josie": r"Josie",
       "Bhaer": r"Fritz", "Ted": r"Ted|Teddy"}
PARENT = r"(?:Father|Mother|Mamma|Papa|Mammy|Daddy)"


def vocative(text, word):
    """Name used to address someone: bounded by punctuation or line ends."""
    pat = r"(?:^|[,.!?;:\u2014-]\s*|\b(?:[Oo]h|[Dd]ear|[Mm]y|[Ww]ell|[Cc]ome|[Yy]es|[Nn]o) )" \
          r"(?:%s)(?=\s*(?:[,.!?;:\u2014-]|$))" % word
    return re.search(pat, text)


def outside_quotes(text):
    """Drop text in single or double quotes inside the line (quoted speech)."""
    text = re.sub(r'"[^"]*"', " ", text)
    return re.sub(r"(?:(?<=\s)|^)'[^']*'(?=[\s,.!?;:\u2014-]|$)", " ", text)


def main():
    path = sys.argv[1]
    show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 10
    found = collections.defaultdict(list)
    mention = collections.Counter()
    total = collections.Counter()
    for bn, block in enumerate(open(path, encoding="utf-8").read().split("\n\n")):
        lines = [l for l in block.split("\n") if l]
        prev = None
        for ln in lines:
            lab, _, text = ln.partition(": ")
            total[lab] += 1
            if re.search(r"\b%s\b" % LAURIE, text):
                mention[lab] += 1
            if lab in OWN and vocative(text, OWN[lab]):
                found["self_address"].append(ln)
            if lab == "Laurie":
                if re.search(r"\b%s\b" % LAURIE, outside_quotes(text)):
                    found["laurie_self"].append(ln)
                if vocative(text, PARENT):
                    found["laurie_parent"].append(ln)
            if prev and lab == prev[0] and lab != "Them":
                found["same_twice"].append(prev[1] + "\n    " + ln)
            prev = (lab, ln)
    print("lines: %d (Laurie %d)" % (sum(total.values()), total["Laurie"]))
    print("lines that name Laurie/Teddy/Theodore: %d; by Laurie himself: %d"
          % (sum(mention.values()), mention["Laurie"]))
    print("  by label: %s" % dict(mention.most_common(8)))
    for k in ("self_address", "laurie_self", "laurie_parent", "same_twice"):
        print("\n%s: %d" % (k, len(found[k])))
        for ln in found[k][:show]:
            print("  " + ln[:200])


if __name__ == "__main__":
    main()
