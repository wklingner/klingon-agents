#!/usr/bin/env python3
"""Build the Laurie training files from Project Gutenberg. Standard library only.

    python3 -I data/build_laurie.py
    python3 -I data/build_laurie.py --show dialogue lw 5 14   (print for review)
    python3 -I data/build_laurie.py --show replies lw 5 14    (who he is answering)
    python3 -I data/build_laurie.py --show unnamed-manner lw 5 14  (only "he"; or
                                                  unnamed-about, for speech)

Downloads three Alcott novels to data/raw/, strips the Gutenberg header, footer
and contents list, and writes:

    laurie_dialogue.jsonl  Laurie's speech, with the line he is replying to
    about_laurie.jsonl     what other characters say, think or write about him
    laurie_manner.jsonl    narration describing how he looks, speaks or acts
                           (in both, "not named here" in "rule" marks passages
                           that say only "he" and were picked by hand)
    laurie_letters.jsonl   letters, notes and telegrams he writes, quoted in
                           full (listed under "letters" in decisions.json)
    review.jsonl           doubtful matches, NOT for training
    build_report.json      counts and checksums

Doubtful matches (every "Mr. Laurence", "Teddy" where it may be Jo's son,
"he said", untagged speech) are settled by hand in data/decisions.json, whose
"note" explains its fields. The decisions hold only for the exact downloads they
were made from, so the build stops if a checksum differs. Without that file every
doubtful match goes to review.jsonl.

Text is as printed, with one exception: where a speech tag interrupts or ends a
speech, the comma or semicolon before the tag becomes a full stop if the speech
ends there or a new sentence follows.
"source" holds the untouched paragraph (or paragraphs).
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
LETTERS = "laurie_letters.jsonl"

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


def chapter_texts(text):
    """Return the raw text of each chapter, after its heading. Skips the contents."""
    lines = text.split("\n")
    heads = [(i, m.group(1)) for i, l in enumerate(lines) for m in [HEADING.match(l)] if m]
    firsts = [i for i, n in heads if n in ("1", "I", "ONE")]
    if not firsts:
        sys.exit("No first chapter heading found.")
    heads = [i for i, _ in heads if i >= firsts[-1]]
    return ["\n".join(lines[a + 1:b]) for a, b in zip(heads, heads[1:] + [len(lines)])]


def paragraphs(chapter_text, keep_capitals=False):
    paras = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n", chapter_text)]
    paras = [p.replace("_", "") for p in paras if p]
    if keep_capitals:
        return paras
    # drop titles and part headings: all capitals, no lower-case letters
    return [p for p in paras if re.search(r"[a-z]", p)]


def chapters(text):
    """Return a list of chapters, each a list of paragraphs. Skips the contents."""
    return [paragraphs(c) for c in chapter_texts(text)]


# ---------------------------------------------------------------------- letters

def letters(book, text, chaps, spec):
    """Letters, notes and telegrams he wrote, located by first and last words.

    Signatures in capitals ("COLONEL TEDDY") are paragraphs that chapters()
    drops, so this works on the chapter text with every paragraph kept."""
    raw, out = chapter_texts(text), []
    for s in spec:
        if s["chapter"][:2] != book["key"]:
            continue
        n = int(s["chapter"][3:])
        paras = paragraphs(raw[n - 1], keep_capitals=True)
        a = next((i for i, p in enumerate(paras) if s["first"] in p), None)
        b = next((i for i in range(a or 0, len(paras)) if s["last"] in paras[i]), None)
        if a is None or b is None or b - a > 30:
            sys.exit("%s: letter %r not found" % (s["chapter"], s["first"]))
        parts = []
        for i in range(a, b + 1):
            p = paras[i]
            if s.get("quoted"):
                segs = segment(p, book["quotes"])[0]
                # keep a letter's own commas ("My Dearest Margaret,") unless a tag
                # such as "wrote Laurie to Jo" interrupts it
                p = (join_speech(segs) if any(k == "n" for k, _ in segs)
                     else " ".join(t for _, t in segs))
            for words, at_start in ((s["first"], i == a), (s["last"], i == b)):
                if at_start and words not in p:
                    sys.exit("%s: %r is not in the cleaned text" % (s["chapter"], words))
            if i == a:
                p = p[p.find(s["first"]):]
            if i == b:
                p = p[:p.find(s["last"]) + len(s["last"])]
            parts.append(p.strip())
        idx = next((i for i, p in enumerate(chaps[n - 1]) if s["first"] in p), None)
        if idx is None:
            sys.exit("%s: letter %r is not in a numbered paragraph" % (s["chapter"], s["first"]))
        out.append(dict(id="%s-%04d-letter" % (s["chapter"], idx), book=book["title"],
                        chapter=n, form=s["form"], to=s["to"], signed=s["signed"],
                        note=s.get("note"), text="\n".join(parts),
                        context=(chaps[n - 1][idx - 1]
                                 if idx and s.get("context", True) else None)))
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
                    inside, opened_at = True, i
                    continue
            elif c in '\u201d"' and inside:
                # a short unpunctuated quote after narration (think what play
                # had a "coo" in it) is a word or title, not speech: keep it
                # in the narration with its marks
                if (opened_at > 0 and segs and segs[-1][0] == "n"
                        and len(buf.split()) <= 4 and not re.search(r"[.!?,;:]", buf)):
                    buf = segs.pop()[1] + " " + par[opened_at] + buf + c
                    inside = False
                    continue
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
                if (ends and prev in ",.!?;:\u2014-\u2026\u201d)") or nxt in ";:":
                    flush("q")
                    inside = False
                    continue
                # 'Apollo' style scare quotes in mid-narration are not speech
                if (ends and opened_at > 0 and len(buf.split()) <= 4
                        and not re.search(r"[.!?,]", buf)):
                    # keep the marks, so the text stays word for word as printed
                    tail = par[opened_at] + buf + c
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


SENTENCE = re.compile(r"(?<=[.!?])(?<!Mr\.)(?<!Mrs\.)(?<!Dr\.)(?<!St\.) (?=[A-Z])")


def join_speech(segs):
    """Join the quoted parts of a paragraph, mending punctuation left by speech tags."""
    out = ""
    for i, (kind, text) in enumerate(segs):
        if kind != "q":
            continue
        if out.endswith(",") and segs[i - 1][0] == "n" and re.search(r"[.!?]$", segs[i - 1][1]):
            out = out[:-1] + "."
        elif out.endswith(";") and re.match(r"(?!I\b)[A-Z]", text):
            out = out[:-1] + "."
        out += (" " if out else "") + text
    return out[:-1] + "." if out.endswith((",", ";")) else out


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


def find_names(chaps):
    """Capitalised words that also occur in mid-sentence, so not just openers."""
    count = collections.Counter(w for paras in chaps for p in paras
                                for w in re.findall(r"[a-z,] ([A-Z][a-z]+)", p))
    return {w for w, n in count.items() if n >= 2} - NOT_NAMES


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


def speaker(segs, book, chapter, names):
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
            sentence = SENTENCE.split(text)[-1]
            m = BEFORE.search(sentence)
            while m and name is None:
                if m.group(1).split()[-1] in names or m.group(1).lower() in ("he", "she"):
                    name = m.group(1)
                m = BEFORE.search(sentence, m.end(1))
        if name is None:
            continue
        if name.lower() == "he":
            found.append(("he", None))
        elif LAURIE_FORM.fullmatch(name):
            found.append((identify(name, book, chapter), name))
        elif name.lower() in ("she", "they"):
            found.append(("other", None))
        elif name[0].islower() or name.split()[-1] in names:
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
    if before.endswith("your friend,"):
        return False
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

ONE_NAME = {"Mrs. Bhaer": "Jo", "Mrs Jo": "Jo", "Mrs Juno": "Jo", "Mr. Brooke": "John Brooke"}


def pick_sentences(segs, starts, where):
    """Narration sentences beginning with the given words; neighbours are joined."""
    out, last, used = [], None, set()
    for i, (kind, text) in enumerate(segs):
        for j, sentence in enumerate(SENTENCE.split(text) if kind == "n" else []):
            sentence = sentence.strip(" ,")
            hit = [w for w in starts if sentence.startswith(w)]
            if not hit:
                continue
            used.update(hit)
            if last == (i, j - 1):
                out[-1] += " " + sentence
            else:
                out.append(sentence)
            last = (i, j)
    if used != set(starts):
        sys.exit("%s: no sentence begins %s" % (where, sorted(set(starts) - used)))
    return out


def extract(book, chaps, decisions):
    key, items = book["key"], []
    names = find_names(chaps)

    def add(kind, chapter, idx, accept, rule, **fields):
        base = "%s-%02d-%04d-%s" % (key, chapter, idx, kind)
        n = sum(1 for it in items if it["id"].split("#")[0] == base)
        items.append(dict(id=base + ("#%d" % (n + 1) if n else ""), kind=kind,
                          accept=accept, rule=rule, book=book["title"],
                          chapter=chapter, **fields))

    for chapter, paras in enumerate(chaps, 1):
        turns = []          # speech turns: idx, last, who, name, text, par, near
        carry = False
        recent_laurie = -99
        for idx, par in enumerate(paras):
            segs, still_open = segment(par, book["quotes"])
            speech = join_speech(segs)
            narration = [t for k, t in segs if k == "n"]
            if any(True for t in narration for _ in mentions(t, key, chapter)):
                recent_laurie = idx
                for t in turns:             # he may be named just after he speaks
                    t["near"] = t["near"] or idx - t["last"] <= 12

            # narration describing him
            for text in narration:
                for sentence in SENTENCE.split(text):
                    hits = list(mentions(sentence, key, chapter))
                    if not hits or not has_cue(sentence) or len(sentence.split()) < 5:
                        continue
                    sure = any(w == "laurie" and is_subject(sentence, m) for m, w in hits)
                    add("manner", chapter, idx, sure,
                        "named subject with manner cue" if sure else "name or subject unclear",
                        text=sentence.strip(" ,"), source=par)

            if not speech:
                carry = False
                continue
            who, name = speaker(segs, key, chapter, names)
            if carry and turns and par[0] in "\u201c\"'\u2018":
                t = turns[-1]                       # same speech, next paragraph
                t["text"] += "\n" + speech
                t["par"] += "\n" + par
                t["last"] = idx
                if t["who"] in (None, "he") and who not in (None, "he"):
                    t["who"], t["name"] = who, name
            else:
                turns.append(dict(idx=idx, last=idx, who=who, name=name, text=speech,
                                  par=par, near=idx - recent_laurie <= 25))
            carry = still_open

        for t in turns:
            d = decisions.get("%s-%02d-%04d-dialogue" % (key, chapter, t["idx"]))
            d = d or {}
            t["reviewed"], t["no_reply"] = "keep" in d, "no_reply" in d
            if d.get("keep"):
                t["who"], t["name"] = "laurie", "Laurie"
            elif "keep" in d:
                t["who"] = "other"
                if t["name"] and LAURIE_FORM.fullmatch(t["name"]):
                    t["name"] = None
            if "text" in d:
                t["text"] = span(d, t["par"])

        replies = {}
        for i, t in enumerate(turns):
            prev = turns[i - 1] if i else None
            if prev and (prev["who"] == "laurie" or t["idx"] - prev["last"] > 3
                         or t["no_reply"]):
                prev = None                 # he is opening, or carrying on himself
            d = decisions.get("%s-%02d-%04d-dialogue" % (key, chapter, t["idx"]), {})
            fields = dict(reply_to=prev["text"] if prev else None,
                          reply_to_speaker=(d.get("reply_speaker", prev["name"])
                                            if prev else None),
                          text=t["text"], source=t["par"])
            replies[t["idx"]] = prev["par"] if prev else None

            # his own lines
            if t["who"] == "laurie":
                add("dialogue", chapter, t["idx"], True,
                    "reviewed" if t["reviewed"] else "speech tag: " + t["name"],
                    reply_source=replies[t["idx"]], **fields)
                continue
            why = None
            if t["who"] == "ambiguous" or (t["who"] == "mixed" and LAURIE_FORM.search(t["par"])):
                why = "speaker tag unclear: %s" % (t["name"] or "more than one name")
            elif t["who"] == "he" and t["near"]:
                why = "tag is 'he', Laurie named nearby"
            elif t["who"] is None and t["near"]:
                why = "untagged, Laurie named nearby"
            if why:
                add("dialogue", chapter, t["idx"], False, why, **fields)

            # what others say about him
            refs = [(m, w) for m, w in mentions(t["text"], key, chapter)
                    if not is_vocative(t["text"], m)]
            if refs:
                sure = t["who"] == "other" and any(w == "laurie" for _, w in refs)
                forms = ", ".join(sorted({m.group(0) for m, _ in refs}))
                add("about", chapter, t["idx"], sure,
                    ("refers to " if sure else "speaker or name unclear: ") + forms,
                    speaker=ONE_NAME.get(t["name"], t["name"]), text=t["text"],
                    source=t["par"])

        # passages that say only "he", picked by hand
        for idx, par in enumerate(paras):
            here = "%s-%02d-%04d" % (key, chapter, idx)
            segs = segment(par, book["quotes"])[0]
            if "add" in decisions.get(here + "-about", {}):
                if any(it["id"] == here + "-about" for it in items):
                    sys.exit(here + ": already found by name; use keep, not add")
                add("about", chapter, idx, True, "added", speaker=None,
                    text=join_speech(segs), source=par)
            starts = decisions.get(here + "-add", {}).get("starts", [])
            for text in pick_sentences(segs, starts, here):
                add("manner", chapter, idx, True, "added",
                    text=text, source=par)
    return items


def span(d, source):
    """The part of the paragraph from the first given words to the last."""
    first, last = d["text"]
    a = source.find(first)
    b = source.find(last, a)
    if a < 0 or b < 0:
        sys.exit("%s: decision text is not in the book" % d["id"])
    text = source[a:b + len(last)]
    return text[:-1] + "." if text.endswith((",", ";")) else text


def load_decisions():
    """Return (decisions by id, checksums of the books they were made from)."""
    path = HERE / "decisions.json"
    if not path.exists():
        return {}, {}
    data, out = json.loads(path.read_text(encoding="utf-8")), {}

    def entry(i):
        return out.setdefault(i, dict(id=i))

    for kind, chaps in data["keep"].items():
        for chap, numbers in chaps.items():
            for n in numbers:
                idx, sep, nth = str(n).partition("#")
                entry("%s-%04d-%s" % (chap, int(idx), kind) + sep + nth)["keep"] = True
    for i in data["drop"]:
        entry(i)["keep"] = False
    for field in ("text", "speaker"):
        for i, value in data[field].items():
            entry(i)[field] = value
    for name, chaps in data["reply_speaker"].items():
        for chap, numbers in chaps.items():
            for n in numbers:
                d = entry("%s-%04d-dialogue" % (chap, n))
                if "reply_speaker" in d:
                    sys.exit("%s: two reply speakers" % d["id"])
                d["reply_speaker"] = None if name == "?" else name
    for name, chaps in data["add"]["about"].items():
        for chap, numbers in chaps.items():
            for n in numbers:
                entry("%s-%04d-about" % (chap, n)).update(keep=True, add=True, speaker=name)
    for chap, paras in data["add"]["manner"].items():
        for n, starts in paras.items():
            entry("%s-%04d-add" % (chap, int(n))).update(keep=False, starts=starts)
    for i in data["no_reply"]:
        entry(i + "-dialogue")["no_reply"] = True
    return out, data["sha256"]


def show(items, kind, book, first, last):
    """Print candidates compactly: + accepted, ? waiting for review."""
    def cut(text, a, z):
        text = text.replace("\n", " / ")
        return text if len(text) <= a + z + 5 else text[:a] + " .. " + text[-z:]

    if kind == "replies":
        for it in items:
            if (it["kind"] == "dialogue" and it["accept"] and it["reply_to"]
                    and it["id"][:2] == book and first <= it["chapter"] <= last):
                print(it["id"][3:10], "[%s]" % (it["reply_to_speaker"] or "?"),
                      cut(it["reply_source"], 110, 60), "|| L:", cut(it["source"], 70, 30))
        return
    for it in items:
        if it["kind"] != kind or it["id"][:2] != book or not first <= it["chapter"] <= last:
            continue
        text = it["text"] if kind == "manner" else it["source"].replace("\n", " / ")
        if len(text) > 330:
            text = text[:230] + " ... " + text[-90:]
        print(it["id"][3:].replace("-" + kind, "") + ("+" if it["accept"] else "?"), text)


PRONOUN = re.compile(r"\b(?:he|him|his|himself|boy|fellow|young man|gentleman|lad)\b", re.I)


def show_unnamed(kind, items, decisions, book, chaps, first, last):
    """Print passages near Laurie that say only "he", so the rules never see them."""
    key, taken, texts = book["key"], collections.defaultdict(set), collections.defaultdict(list)
    for it in items:
        if decisions.get(it["id"], {}).get("keep", it["accept"]):
            taken[it["kind"]].add(it["id"][:10])
            texts[it["id"][:10]].append(it["text"])
    for chapter, paras in enumerate(chaps, 1):
        if not first <= chapter <= last:
            continue
        ids = ["%s-%02d-%04d" % (key, chapter, i) for i in range(len(paras))]
        near = {j for i, par in enumerate(paras)
                if ids[i] in taken["dialogue"]
                or any(w == "laurie" for _, w in mentions(par, key, chapter))
                for j in range(i - 8, i + 9)}
        for i, par in enumerate(paras):
            if i not in near:
                continue
            segs = segment(par, book["quotes"])[0]
            if kind == "about":
                if (ids[i] not in taken["dialogue"] | taken["about"]
                        and PRONOUN.search(join_speech(segs))):
                    print(ids[i][3:], par if len(par) < 460 else par[:390] + " .. " + par[-60:])
                continue
            for sentence in [s for k, t in segs if k == "n" for s in SENTENCE.split(t)]:
                sentence = sentence.strip(" ,")
                if (len(sentence.split()) > 4 and PRONOUN.search(sentence)
                        and "Laurie" not in sentence and sentence not in texts[ids[i]]):
                    print(ids[i][3:], sentence if len(sentence) < 350
                          else sentence[:290] + " .. " + sentence[-50:])


def main():
    decisions, reviewed = load_decisions()
    spec = json.loads((HERE / "decisions.json").read_text(encoding="utf-8")).get(
        "letters", []) if reviewed else []
    report, items, written = {"books": {}}, [], []
    for book in BOOKS:
        text, sha = download(book)
        if reviewed and reviewed[book["key"]] != sha:
            sys.exit("%s: the download differs from the reviewed one." % book["title"])
        chaps = chapters(strip_gutenberg(text))
        if len(chaps) != book["chapters"]:
            sys.exit("%s: found %d chapters, expected %d. Check the headings in raw/."
                     % (book["title"], len(chaps), book["chapters"]))
        got = extract(book, chaps, decisions)
        items += got
        written += letters(book, strip_gutenberg(text), chaps, spec)
        if sys.argv[1:2] == ["--show"] and sys.argv[2].startswith("unnamed-"):
            if sys.argv[3] == book["key"]:
                show_unnamed(sys.argv[2][8:], got, decisions, book, chaps,
                             int(sys.argv[4]), int(sys.argv[5]))
            continue
        report["books"][book["title"]] = dict(
            url=book["url"], sha256=sha, chapters=len(chaps),
            paragraphs=sum(map(len, chaps)))

    if sys.argv[1:2] == ["--show"]:
        kind, book, first, last = sys.argv[2:6]
        if kind.startswith("unnamed-"):
            return
        return show(items, kind, book, int(first), int(last))

    # a dropped dialogue line leaves no item behind, so do not call it unknown
    unknown = {k for k, d in decisions.items()
               if d.get("keep", True)} - {i["id"] for i in items}
    out, review = {k: [] for k in FILES}, []
    rejected = collections.Counter()
    for it in items:
        accept, kind = it.pop("accept"), it["kind"]
        it.pop("reply_source", None)
        d = decisions.get(it["id"], {})
        if kind != "dialogue":
            if "keep" in d:
                accept = d["keep"]
                it["rule"] = "added" if "add" in d else "reviewed"
            if "speaker" in d:
                it["speaker"] = d["speaker"]
            if "text" in d:
                it["text"] = span(d, it["source"])
        if it["rule"] == "added":
            named = re.search(r"Laurie|Tedd(?:y|ie)", it["text"])
            it["rule"] = "reviewed" if named else "reviewed: not named here"
        if accept:
            it.pop("kind")
            out[kind].append(it)
        elif reviewed:
            rejected[kind] += 1
        else:
            review.append(it)

    # every line he answers must have been read, and every name must be in use
    answers = {i["id"] for i in out["dialogue"] if i["reply_to"]}
    named = {k for k, d in decisions.items() if "reply_speaker" in d}
    if reviewed and answers != named:
        sys.exit("reply_speaker does not match the replies: %s" % sorted(answers ^ named))
    nameless = [i["id"] for i in out["about"] if not i["speaker"]]
    if reviewed and nameless:
        sys.exit("no speaker given: %s" % nameless)
    report["about_speakers"] = dict(collections.Counter(
        i["speaker"] for i in out["about"]).most_common())
    report["not_named_there"] = {k: sum("not named" in i["rule"] for i in out[k])
                                 for k in ("about", "manner")}
    report["reply_speakers"] = dict(collections.Counter(
        i["reply_to_speaker"] or "not stated" for i in out["dialogue"]
        if i["reply_to"]).most_common())

    def write(name, rows):
        with open(HERE / name, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # a letter must not also be filed as speech, talk about him, or narration
    for it in [i for k in out.values() for i in k]:
        for letter in written:
            first = letter["text"].split("\n")[0][:40]
            if first in it["text"]:
                sys.exit("letter %s is also in %s" % (letter["id"], it["id"]))
    if len(written) != len(spec):
        sys.exit("found %d of %d letters" % (len(written), len(spec)))

    for kind, name in FILES.items():
        write(name, out[kind])
    write(LETTERS, written)
    write("review.jsonl", review)
    report["written"] = {FILES[k]: dict(collections.Counter(r["book"] for r in v), total=len(v))
                         for k, v in out.items()}
    report["written"][LETTERS] = dict(collections.Counter(r["book"] for r in written),
                                      total=len(written))
    report["written"]["review.jsonl"] = dict(collections.Counter(r["kind"] for r in review),
                                             total=len(review))
    report["rejected"] = dict(rejected)
    report["decisions_with_unknown_id"] = sorted(unknown)
    (HERE / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
