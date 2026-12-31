#!/usr/bin/env python3
"""Score one section of a samples file written by train/sft.py.

    ssh lab-agents samples > eval/samples/<run>-<step>.txt
    ssh lab-agents logs    > eval/samples/<run>-<step>.log
    python3 -I eval/score.py eval/samples/<run>-<step>.txt \\
        --log eval/samples/<run>-<step>.log

Default section: the last '=== best step N', else the last '=== step N'.
Standard library only. Keep the definitions fixed, or old rows stop being
comparable.

copy      longest run of consecutive words a reply shares with lw/lm/jb
          (lowercased, punctuation ignored): mean, max, and the share of
          replies with a run of COPY_LONG words or more.
distinct2 unique word bigrams / all word bigrams, pooled over the replies.
          It falls as the sample count grows, so compare equal n only.
length    mean words per reply, divided by the mean words of all Laurie
          lines in data/sft_heldout.jsonl (the same reference for every run).
bpc       heldout_bpc at the section's step, from the saved log.
"""
import argparse
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
BOOKS = ('lw.txt', 'lm.txt', 'jb.txt')
COPY_LONG = 8


def words(text):
    text = text.lower().replace('\u2019', "'")
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)*", text)


def sections(text):
    """[(header, [(prompt, reply, book_line_or_None), ...])] in file order."""
    out, pending = [], []
    for line in text.splitlines():
        if line.startswith('=== '):
            out.append((line[4:].strip(), []))
            pending = []
        elif line.startswith('== '):  # file header; replies before any '===' land here
            out.append((line[3:].strip(), []))
            pending = []
        elif not out:
            continue
        elif line.startswith('  [book: '):
            if out[-1][1]:
                prompt, reply, _ = out[-1][1][-1]
                out[-1][1][-1] = (prompt, reply, line[9:].rstrip().removesuffix(']'))
        elif line.startswith('Laurie:'):
            out[-1][1].append(('\n'.join(pending), line[7:].strip(), None))
            pending = []
        elif line.strip():
            pending.append(line)
    return out


def pick(secs, name):
    if name:
        found = [s for s in secs if s[0] == name]
    else:
        secs = [s for s in secs if s[1]]  # only sections with replies
        found = ([s for s in secs if s[0].startswith('best step')]
                 or [s for s in secs if s[0].startswith('step ')]
                 or secs)
    if not found:
        raise SystemExit(f'no such section; have: {[s[0] for s in secs]}')
    return found[-1]


def longest_shared(reply, corpus):
    """Longest word run of `reply` that occurs in `corpus` (' w w w ' form)."""
    w, best = words(reply), 0
    for i in range(len(w)):
        while i + best < len(w) and f' {" ".join(w[i:i + best + 1])} ' in corpus:
            best += 1
    return best


def distinct2(replies):
    grams = []
    for r in replies:
        w = words(r)
        grams += zip(w, w[1:])
    return len(set(grams)) / len(grams) if grams else 0.0


def reference_words():
    lens = []
    with open(DATA / 'sft_heldout.jsonl', encoding='utf-8') as f:
        for row in f:
            lens += [len(words(t['text'])) for t in json.loads(row)['turns']
                     if t['who'] == 'laurie']
    return sum(lens) / len(lens)


def heldout_bpc(log_text, step):
    """Last 'step N ... heldout_bpc X' for this SFT step (dapt lines skipped)."""
    found = None
    for line in log_text.splitlines():
        if 'dapt' in line:
            continue
        m = re.search(rf'\bstep {step}\b.*\bheldout_bpc (\d+\.\d+)', line)
        if not m:
            m = re.search(rf'best heldout_bpc (\d+\.\d+) at step {step}\b', line)
        if m:
            found = float(m.group(1))
    return found


def prose_sections(text):
    """--pretrain input: [(header, prose)] per '=== ' block; '== <file>' ends one."""
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith('=== '):
            out.append((line[4:].strip(), []))
            inside = True
        elif line.startswith('== '):
            inside = False
        elif inside:
            out[-1][1].append(line)
    return [(head, '\n'.join(body).strip()) for head, body in out]


def score_pretrain(a):
    """Plain-prose fiction-run sample; not comparable with the SFT numbers."""
    head, text = pick(prose_sections(
        Path(a.samples).read_text(encoding='utf-8', errors='replace')), a.section)
    corpus = ''.join(
        ' ' + ' '.join(words((DATA / 'raw' / b).read_text(encoding='utf-8'))) + ' |'
        for b in BOOKS)
    bpc = None
    m = re.search(r'step (\d+)', head)
    if a.log and m:
        log = Path(a.log).read_text(encoding='utf-8', errors='replace')
        found = re.findall(r'^eval step ' + m.group(1) + r'\b.*\bval_bpc (\d+\.\d+)',
                           log, re.M)
        bpc = float(found[-1]) if found else None
    print(f'section      {head} (pretrain)')
    print(f'words        {len(words(text))}')
    print(f'copy         longest run {longest_shared(text, corpus)} words')
    print(f'distinct-2   {distinct2([text]):.3f}')
    print(f'val_bpc      {bpc if bpc is not None else "n/a"}')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--pretrain', action='store_true',
                   help="samples are '=== step N' blocks of plain prose")
    p.add_argument('samples')
    p.add_argument('--log')
    p.add_argument('--section', help="exact header, e.g. 'decode T=0.8 top_p=0.95'")
    a = p.parse_args()
    if a.pretrain:
        return score_pretrain(a)

    head, recs = pick(sections(Path(a.samples).read_text(encoding='utf-8', errors='replace')),
                      a.section)
    if not recs:
        raise SystemExit(f'section "{head}" has no replies')
    corpus = ''.join(
        ' ' + ' '.join(words((DATA / 'raw' / b).read_text(encoding='utf-8'))) + ' |'
        for b in BOOKS)
    replies = [r for _, r, _ in recs]
    runs = [longest_shared(r, corpus) for r in replies]
    lens = [len(words(r)) for r in replies]
    mean_len, ref = sum(lens) / len(lens), reference_words()

    m = re.search(r'step (\d+)', head)
    bpc = None
    if a.log and m:
        bpc = heldout_bpc(Path(a.log).read_text(encoding='utf-8', errors='replace'),
                          int(m.group(1)))
    elif a.log:  # 'decode T=...' sections have no step: use the run's best
        best = re.findall(r'best heldout_bpc (\d+\.\d+) at step (\d+)',
                          Path(a.log).read_text(encoding='utf-8', errors='replace'))
        if best:
            bpc = f'{best[-1][0]} (best, step {best[-1][1]})'

    print(f'section      {head}')
    print(f'replies      {len(recs)} (empty {sum(n == 0 for n in lens)})')
    print(f'copy         mean {sum(runs) / len(runs):.1f} words, max {max(runs)}, '
          f'>={COPY_LONG}: {sum(n >= COPY_LONG for n in runs)}/{len(runs)}')
    print(f'distinct-2   {distinct2(replies):.3f}')
    print(f'length       {mean_len:.1f} words, {mean_len / ref:.2f}x Laurie ({ref:.1f})')
    print(f'heldout_bpc  {bpc if bpc is not None else "n/a"}')
    print('\nper reply (copy run / words):')
    for i, (r, c, n) in enumerate(zip(replies, runs, lens), 1):
        print(f'{i:3d}  {c:3d} / {n:3d}  {r}')


if __name__ == '__main__':
    main()
