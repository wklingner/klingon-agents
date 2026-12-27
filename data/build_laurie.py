#!/usr/bin/env python3
"""Build the Laurie training files from Project Gutenberg. Standard library only.

    python3 -I data/build_laurie.py

Downloads three Alcott novels to data/raw/, strips the Gutenberg header, footer
and contents list, and writes:

    laurie_dialogue.jsonl  Laurie's speech, with the line he is replying to
    about_laurie.jsonl     other characters' speech that refers to him
    laurie_manner.jsonl    narration describing how he looks, speaks or acts
    review.jsonl           doubtful matches, NOT for training
    build_report.json      counts and checksums

Doubtful matches (every "Mr. Laurence", "Teddy" where it may be Jo's son,
"he said", untagged speech) go to review.jsonl. To settle them, add lines to
data/decisions.jsonl and run again:

    {"id": "lw-05-0012-dialogue", "keep": true}

keep=true moves a review item into its training file. keep=false drops an item,
including one the rules had accepted. IDs are stable while raw/ is unchanged.
"""
import collections
import hashlib
import json
import pathlib
import re
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
RAW = HERE / "raw"

BOOKS = [
    dict(key="lw", title="Little Women", chapters=47, quotes="double",
         url="https://www.gutenberg.org/cache/epub/514/pg514.txt"),
    dict(key="lm", title="Little Men", chapters=21, quotes="double",
         url="https://www.gutenberg.org/cache/epub/2788/pg2788.txt"),
    # This edition prints dialogue in straight single quotes.
    dict(key="jb", title="Jo's Boys", chapters=22, quotes="single",
         url="https://www.gutenberg.org/files/3499/3499-0.txt"),
]
FILES = {"dialogue": "laurie_dialogue.jsonl",
         "about": "about_laurie.jsonl",
         "manner": "laurie_manner.jsonl"}

# ---------------------------------------------------------------- text clean-up

UNITS = "ONE|TWO|THREE|FOUR|FIVE|SIX|SEVEN|EIGHT|NINE"
WORD_NUMBER = (r"(?:(?:TWENTY|THIRTY|FORTY)(?:[- ](?:%s))?|TEN|ELEVEN|TWELVE|"
               r"THIRTEEN|FOURTEEN|FIFTEEN|SIXTEEN|SEVENTEEN|EIGHTEEN|NINETEEN|%s)"
               % (UNITS, UNITS))
HEADING = re.compile(r"^(?:CHAPTER|Chapter)\s+(\d+|[IVXLC]+|%s)\b\.?[ \t]*(.*)$"
                     % WORD_NUMBER)


def download(book):
    RAW.mkdir(parents=True, exist_ok=True)
    path = RAW / (book["key"] + ".txt")
    if not path.exists():
        req = urllib.request.Request(book["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r:
            path.write_bytes(r.read())
    data = path.read_bytes()
    return data.decode("utf-8-sig"), hashlib.sha256(data).hexdigest()


def strip_gutenberg(text):
    text = text.replace("\r\n", "\n")
    start = re.search(r"^\*\*\* ?START OF TH(?:E|IS) PROJECT GUTENBERG.*$", text, re.M)
    end = re.search(r"^\*\*\* ?END OF TH(?:E|IS) PROJECT GUTENBERG.*$", text, re.M)
    if not start or not end:
        sys.exit("Gutenberg START/END markers not found; not guessing.")
    text = text[start.end():end.start()]
    return re.sub(r"\n\s*End of (?:the )?Project Gutenberg[^\n]*\s*$", "\n", text)


def chapters(text):
    """Return a list of chapters, each a list of paragraphs. Skips the contents."""
    lines = text.split("\n")
    heads = [(i, m.group(1)) for i, l in enumerate(lines) for m in [HEADING.match(l)] if m]
    firsts = [i for i, n in heads if n in ("1", "I", "ONE")]
    if not firsts:
        sys.exit("No first chapter heading found.")
    heads = [i for i, _ in heads if i >= firsts[-1]]
    out = []
    for a, b in zip(heads, heads[1:] + [len(lines)]):
        paras = [re.sub(r"\s+", " ", p).strip()
                 for p in re.split(r"\n\s*\n", "\n".join(lines[a + 1:b]))]
        paras = [p.replace("_", "") for p in paras if p]
        # drop titles and part headings: all capitals, no lower-case letters
        out.append([p for p in paras if re.search(r"[a-z]", p)])
    return out


# ------------------------------------------------------------ quote segmentation

ELISION = re.compile(r"'(?:em|tis|twas|twill|cause|bout|un|uns|way|fraid|ow)\b", re.I)


def segment(par, style):
    """Split into [(kind, text)], kind 'q' or 'n'. Returns (segments, still_open)."""
    segs, buf, inside, opened_at = [], "", False, 0

    def flush(kind):
        nonlocal buf
        if buf.strip():
            segs.append((kind, buf.strip()))
        buf = ""

    for i, c in enumerate(par):
        prev = par[i - 1] if i else " "
        nxt = par[i + 1] if i + 1 < len(par) else " "
        if style == "double":
            if c == "\u201c" or (c == '"' and not inside):
                if not inside:
                    flush("n")
                    inside = True
                    continue
            elif c in '\u201d"' and inside:
                flush("q")
                inside = False
                continue
        elif c in "'\u2018\u2019":
            if not inside:
                opens = (prev in " (\u2014-" and not nxt.isspace())
                if opens and (i == 0 or not ELISION.match(par[i:].replace("\u2019", "'"))):
                    flush("n")
                    inside, opened_at = True, i
                    continue
            else:
                ends = nxt.isspace() or nxt in ")\u2014-,.;:!?"
                if ends and prev in ",.!?;:\u2014-\u2026\u201d)":
                    flush("q")
                    inside = False
                    continue
                # 'Apollo' style scare quotes in mid-narration are not speech
                if (ends and opened_at > 0 and len(buf.split()) <= 4
                        and not re.search(r"[.!?,]", buf)):
                    tail = buf
                    buf = ""
                    if segs and segs[-1][0] == "n":
                        buf = segs.pop()[1] + " "
                    buf += tail
                    inside = False
                    continue
                if ends and i == len(par) - 1:
                    flush("q")
                    inside = False
                    continue
        buf += c
    flush("q" if inside else "n")
    return segs, inside


# ------------------------------------------------------------- who is being named

NAME = (r"(?:(?:Mr|Mrs|Miss|Aunt|Uncle|Professor|Dr|old|young|poor|little|Old|"
        r"Young|Poor|Little|Master|Lord)\.? )*[A-Z][a-z]+")
LAURIE_FORM = re.compile(
    r"\b(?:(?:Uncle|Mr\.?|Master|Lord|old|young|poor|dear|Old|Young|Poor|Dear) )*"
    r"(?:Laurie|Theodore(?: Laurence)?|Teddy|Laurence)\b(?: boy\b)?")
NOT_NAMES = {"The", "She", "He", "It", "They", "And", "But", "Then", "When", "As",
             "So", "There", "This", "That", "With", "For", "In", "At", "If", "His",
             "Her", "A", "An", "Now", "What", "Which", "Here", "After", "Before",
             "While", "Not", "On", "Of", "To", "You", "We", "I"}


def identify(form, book, chapter):
    """Return 'laurie', 'other' or 'ambiguous' for a name as printed."""
    if "Laurence" in form:
        if re.search(r"\b[Oo]ld\b|Mrs|Miss", form):
            return "other"
        if re.search(r"Theodore|\b[Yy]oung\b|Laurence boy", form):
            return "laurie"
        return "ambiguous"          # grandfather or grandson: a person must decide
    if "Laurie" in form or "Theodore" in form:
        return "laurie"
    if "Teddy" in form:
        if "Uncle" in form:
            return "laurie"
        # Jo's son is also Teddy: from the last chapter of Little Women onward
        return "laurie" if book == "lw" and chapter < 47 else "ambiguous"
    return "other"


def mentions(text, book, chapter):
    for m in LAURIE_FORM.finditer(text):
        before = text[max(0, m.start() - 5):m.start()]
        if re.search(r"(?:Mrs|Miss)\.? $", before):
            continue
        who = identify(m.group(0), book, chapter)
        if who != "other":
            yield m, who


# ------------------------------------------------------------------- attribution

VERB = (r"(?:said|asked|cried|answered|replied|returned|began|added|exclaimed|"
        r"continued|called|whispered|laughed|observed|remarked|demanded|muttered|"
        r"murmured|shouted|announced|interrupted|suggested|inquired|persisted|"
        r"groaned|sighed|growled|responded|repeated|protested|declared|explained|"
        r"thought|proposed|commanded|ordered|put in|broke in|went on|ejaculated|"
        r"retorted|admitted|confessed|pleaded|begged|assented|agreed)")
AFTER_VN = re.compile(r"^[\s,\u2014-]*%s (%s|he|she|they|the [a-z]+(?: [a-z]+)?|"
                      r"(?:her|his|their) [a-z]+)\b(?!['\u2019]s)" % (VERB, NAME))
AFTER_NV = re.compile(r"^[\s,\u2014-]*(?:[Aa]nd )?(%s|[Hh]e|[Ss]he|[Tt]hey) "
                      r"(?:\w+ly )?%s\b" % (NAME, VERB))
BEFORE = re.compile(r"(%s|\b[Hh]e|\b[Ss]he)\b(?!['\u2019]s)[^.!?]*\b%s\b[^.!?]*[,:]$"
                    % (NAME, VERB))


def speaker(segs, book, chapter):
    """Return (who, name). who: laurie, other, ambiguous, he, None or 'mixed'."""
    found = []
    for i, (kind, text) in enumerate(segs):
        if kind != "n":
            continue
        name = None
        if i and segs[i - 1][0] == "q":
            m = AFTER_VN.match(text) or AFTER_NV.match(text)
            if m:
                name = m.group(1)
        if name is None and i + 1 < len(segs) and segs[i + 1][0] == "q":
            sentence = re.split(r"(?<=[.!?]) ", text)[-1]
            for m in BEFORE.finditer(sentence):
                if m.group(1) not in NOT_NAMES or m.group(1).lower() in ("he", "she"):
                    name = m.group(1)
                    break
        if name is None:
            continue
        if name.lower() == "he":
            found.append(("he", None))
        elif LAURIE_FORM.fullmatch(name):
            found.append((identify(name, book, chapter), name))
        elif name not in NOT_NAMES or name == "She":
            found.append(("other", name))
    named = [f for f in found if f[0] != "he"] or found
    if not named:
        return None, None
    if len({f[1] for f in named}) > 1:
        return "mixed", None
    return named[0]


def is_vocative(text, m):
    """True when the name is used to address him rather than to refer to him."""
    before, after = text[:m.start()].rstrip(), text[m.end():].lstrip()
    left = (not before or before[-1] in ",.!?;:\u2014-"
            or re.search(r"\b(?:[Oo]h|[Yy]es|[Nn]o|[Dd]ear|[Mm]y|[Ww]ell|[Cc]ome)$", before))
    right = not after or after[0] in ",.!?;:\u2014-"
    return bool(left and right)


# ------------------------------------------------------------------------- manner

CUE = re.compile(
    r"\b(?:smil\w*|laugh\w*|grin\w*|frown\w*|sigh\w*|blush\w*|colou?r(?:ed|ing)|"
    r"bow(?:ed|ing)|look(?:ed|ing|s)?|gaz\w*|glanc\w*|eyes?|face|voice|tone|air|"
    r"manner\w*|expression|gestur\w*|shrug\w*|nod(?:ded|ding)|whistl\w*|loung\w*|"
    r"sprawl\w*|lean(?:ed|ing|t)|saunter\w*|stroll\w*|danc\w*|play(?:ed|ing)|"
    r"handsome|graceful|lazy|lazily|indolent|moody|merry|gallant|boyish|gentle\w*|"
    r"mischie\w*|twinkl\w*|tenderly|proud\w*|impatien\w*|eager\w*|sulk\w*|teas\w*|"
    r"with an? (?:\w+ )?\w+)\b", re.I)
NOT_ADVERB = {"only", "family", "early", "really", "nearly", "hardly", "scarcely",
              "finally", "certainly", "suddenly", "immediately", "july", "holy", "ugly"}


def has_cue(sentence):
    if CUE.search(sentence):
        return True
    return any(w.lower() not in NOT_ADVERB for w in re.findall(r"\b\w{3,}ly\b", sentence))


def is_subject(sentence, m):
    """Laurie starts the sentence, owns a feature (Laurie's eyes), or just spoke."""
    before, after = sentence[:m.start()], sentence[m.end():]
    if re.match(r"['\u2019]s (?:\w+ )?(?:eyes?|face|voice|manner|expression|look|laugh|smile)\b",
                after):
        return True
    if re.match(r"['\u2019]s\b", after):
        return False
    return (not before.strip(" ,\u2014-")
            or bool(re.fullmatch(r"[\s,\u2014-]*%s " % VERB, before))
            or bool(re.fullmatch(r"(?:And|But|Then|So|Here|Poor|Now),? ", before)))


# ------------------------------------------------------------------------ extract

def extract(book, chaps):
    key, items = book["key"], []

    def add(kind, chapter, idx, accept, rule, **fields):
        base = "%s-%02d-%04d-%s" % (key, chapter, idx, kind)
        n = sum(1 for it in items if it["id"].split("#")[0] == base)
        items.append(dict(id=base + ("#%d" % (n + 1) if n else ""), kind=kind,
                          accept=accept, rule=rule, book=book["title"],
                          chapter=chapter, **fields))

    for chapter, paras in enumerate(chaps, 1):
        turns = []          # speech turns: idx, last, who, name, text
        carry = False
        recent_laurie = -99
        for idx, par in enumerate(paras):
            segs, still_open = segment(par, book["quotes"])
            speech = " ".join(t for k, t in segs if k == "q")
            narration = [t for k, t in segs if k == "n"]
            if any(w == "laurie" for t in narration
                   for _, w in mentions(t, key, chapter)):
                recent_laurie = idx

            # narration describing him
            for text in narration:
                for sentence in re.split(r"(?<=[.!?]) (?=[A-Z])", text):
                    hits = list(mentions(sentence, key, chapter))
                    if not hits or not has_cue(sentence) or len(sentence.split()) < 5:
                        continue
                    sure = any(w == "laurie" and is_subject(sentence, m) for m, w in hits)
                    add("manner", chapter, idx, sure,
                        "named subject with manner cue" if sure else "name or subject unclear",
                        text=sentence.strip(" ,"), **({} if sure else {"context": par}))

            if not speech:
                carry = False
                continue
            who, name = speaker(segs, key, chapter)
            if carry and turns and par[0] in "\u201c\"'\u2018":
                t = turns[-1]                       # same speech, next paragraph
                t["text"] += "\n" + speech
                t["last"] = idx
                if t["who"] in (None, "he") and who not in (None, "he"):
                    t["who"], t["name"] = who, name
            else:
                turns.append(dict(idx=idx, last=idx, who=who, name=name, text=speech,
                                  par=par, near=idx - recent_laurie <= 6))
            carry = still_open

        for i, t in enumerate(turns):
            prev = None
            for p in reversed(turns[:i]):
                if t["idx"] - p["last"] > 3:
                    break
                if p["who"] != "laurie":
                    prev = p
                    break
            fields = dict(reply_to=prev["text"] if prev else None,
                          reply_to_speaker=prev["name"] if prev else None,
                          text=t["text"])

            # his own lines
            if t["who"] == "laurie":
                add("dialogue", chapter, t["idx"], True, "speech tag: " + t["name"], **fields)
                continue
            around = [turns[j]["who"] for j in (i - 1, i + 1) if 0 <= j < len(turns)]
            two_away = [turns[j]["who"] for j in (i - 2, i + 2) if 0 <= j < len(turns)]
            why = None
            if t["who"] in ("ambiguous", "mixed"):
                if t["who"] == "ambiguous" or LAURIE_FORM.search(t["par"]):
                    why = "speaker tag unclear: %s" % (t["name"] or "more than one name")
            elif t["who"] == "he" and t["near"]:
                why = "tag is 'he', Laurie named nearby"
            elif t["who"] is None and "laurie" in two_away and "laurie" not in around:
                why = "untagged, fits alternating turns"
            elif t["who"] is None and any(
                    w == "laurie" for x, s in segment(t["par"], book["quotes"])[0] if x == "n"
                    for _, w in mentions(s, key, chapter)):
                why = "untagged, Laurie named in same paragraph"
            if why:
                add("dialogue", chapter, t["idx"], False, why, context=t["par"], **fields)

            # what others say about him
            refs = [(m, w) for m, w in mentions(t["text"], key, chapter)
                    if not is_vocative(t["text"], m)]
            if refs:
                sure = t["who"] == "other" and any(w == "laurie" for _, w in refs)
                names = ", ".join(sorted({m.group(0) for m, _ in refs}))
                add("about", chapter, t["idx"], sure,
                    ("refers to " if sure else "speaker or name unclear: ") + names,
                    speaker=t["name"], text=t["text"],
                    **({} if sure else {"context": t["par"]}))
    return items


def main():
    decisions = {}
    path = HERE / "decisions.jsonl"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                d = json.loads(line)
                decisions[d["id"]] = bool(d["keep"])

    report, items = {"books": {}}, []
    for book in BOOKS:
        text, sha = download(book)
        chaps = chapters(strip_gutenberg(text))
        if len(chaps) != book["chapters"]:
            sys.exit("%s: found %d chapters, expected %d. Check the headings in raw/."
                     % (book["title"], len(chaps), book["chapters"]))
        got = extract(book, chaps)
        items += got
        report["books"][book["title"]] = dict(
            url=book["url"], sha256=sha, chapters=len(chaps),
            paragraphs=sum(map(len, chaps)),
            accepted=dict(collections.Counter(i["kind"] for i in got if i["accept"])),
            review=dict(collections.Counter(i["kind"] for i in got if not i["accept"])))

    unknown = set(decisions) - {i["id"] for i in items}
    out, review = {k: [] for k in FILES}, []
    for it in items:
        accept, kind = it.pop("accept"), it["kind"]
        if it["id"] in decisions:
            if not decisions[it["id"]]:
                continue
            accept = True
            it["rule"] += " (reviewed)"
        if accept:
            it.pop("kind")
            it.pop("context", None)
            out[kind].append(it)
        else:
            review.append(it)

    def write(name, rows):
        with open(HERE / name, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    for kind, name in FILES.items():
        write(name, out[kind])
    write("review.jsonl", review)
    report["written"] = {FILES[k]: len(v) for k, v in out.items()}
    report["written"]["review.jsonl"] = len(review)
    report["decisions_with_unknown_id"] = sorted(unknown)
    (HERE / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
