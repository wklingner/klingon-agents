#!/usr/bin/env python3
"""Build the public-domain fiction pretraining corpus from Project Gutenberg.

  python -I data/build_fiction.py                    # everything in the manifest
  python -I data/build_fiction.py --max-seconds 540  # stop early; re-run to resume
  python -I data/build_fiction.py --limit 3          # test: 3 books, no corpus
  python -I data/build_fiction.py --make-manifest    # wanted.txt -> manifest.tsv

fiction_train.txt and fiction_val.txt are written only once every manifest book
is cached, so a partial corpus can never be trained on. Standard library only.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, 'fiction', 'manifest.tsv')
WANTED = os.path.join(HERE, 'fiction', 'wanted.txt')
REPORT = os.path.join(HERE, 'fiction', 'report.json')
CACHE = os.path.expanduser('~/.cache/cobs-data/fiction')
MIRROR = 'https://gutenberg.pglaf.org'          # official PG mirror
DELAY = 2.0                                     # seconds between requests
AGENT = 'cobs-fiction-corpus/1.0 (small research corpus)'
VAL_FRACTION = 0.02

# laurie-researcher owns these; their held-out chapters must never leak.
BANNED_IDS = {514, 2787, 2788, 3499, 37106}
BANNED_TITLE = re.compile(r'little women|little men|jo\'?s boys|good wives', re.I)
BANNED_TEXT = re.compile(
    r"Christmas won't be Christmas without any presents|Theodore Laurence|"
    r'Professor Bhaer|Mr\. Bhaer')


# ---------------------------------------------------------------- download ----
_last = 0.0


def fetch(url):
    """Body of url, or None on 404. Other errors are retried, then raised."""
    global _last
    for attempt in range(3):
        time.sleep(max(0.0, _last + DELAY - time.time()))
        _last = time.time()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': AGENT,
                                                       'Accept-Encoding': 'gzip'})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                if r.headers.get('Content-Encoding') == 'gzip':
                    body = gzip.decompress(body)
                return body
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == 2:
                raise
        except OSError:
            if attempt == 2:
                raise
        time.sleep(10 * (attempt + 1))


def write_atomic(path, data):
    with open(path + '.tmp', 'wb') as f:
        f.write(data)
    os.replace(path + '.tmp', path)


def raw_path(cache, i):
    return os.path.join(cache, 'raw', f'{i}.txt')


def download(cache, i):
    """True if the book is cached, False if the mirror does not have it."""
    path = raw_path(cache, i)
    if os.path.exists(path):
        return True
    old = '/'.join(str(i)[:-1] or '0') + f'/{i}'
    for url in (f'{MIRROR}/cache/epub/{i}/pg{i}.txt', f'{MIRROR}/{old}/{i}-0.txt',
                f'{MIRROR}/{old}/{i}.txt', f'{MIRROR}/{old}/{i}-8.txt'):
        data = fetch(url)
        if data:
            write_atomic(path, data)
            print(f'got {url} {len(data)} bytes {time.time() - _last:.1f}s', flush=True)
            return True
    return False


# ------------------------------------------------------------------- clean ----
ASCII = str.maketrans({
    '\u2018': "'", '\u2019': "'", '\u201a': "'", '\u201b': "'",
    '\u201c': '"', '\u201d': '"', '\u201e': '"', '\u201f': '"',
    '\u2014': '--', '\u2015': '--', '\u2013': '-', '\u2010': '-',
    '\u2026': '...', '\u00a0': ' ', '\ufeff': '', '_': ''})


def clean(data):
    """Book body as one line per paragraph, ASCII quotes; None if no markers."""
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = data.decode('latin-1')
    text = unicodedata.normalize('NFC', text.replace('\r\n', '\n').replace('\r', '\n'))
    start = re.search(r'^\*\*\* ?START OF.*?\*\*\*[ \t]*$', text, re.M | re.S)
    end = re.search(r'^(\*\*\* ?END OF|End of (the )?Project Gutenberg)', text, re.M)
    if not start or not end:
        return None
    text = text[start.end():end.start()].translate(ASCII)
    text = re.sub(r'\[(Illustration|Transcriber|Footnote)[^\[\]]*(\[[^\]]*\][^\[\]]*)*\]',
                  '', text)
    paras = []
    for i, p in enumerate(re.split(r'\n[ \t]*\n', text)):
        p = ' '.join(p.split())
        if not p or not re.search(r'[A-Za-z0-9]', p):
            continue
        if i < 40 and re.match(r'(E-?text )?(Produced|Prepared|Transcribed) (by|from)|'
                               r'This (e-?book|etext) was', p, re.I):
            continue
        if 'Project Gutenberg' in p or 'pgdp.net' in p:
            continue
        paras.append(p)
    return '\n\n'.join(paras) + '\n'


# ---------------------------------------------------------------- manifest ----
def norm_title(t):
    t = t.split('\n')[0].lower()
    t = re.sub(r'[,:;]? *\(?\b(vol(ume|\.)?|part|book) *[0-9ivx]+\b.*$', '', t)
    t = re.split(r'[:;\u2014]| --|, or\b|, and other| and other ', t)[0]
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    t = re.sub(r'^(the|a|an) ', '', t.strip())
    return re.sub(r'[^a-z0-9]', '', t)


def volume(t):
    m = re.search(r'\b(?:vol(?:ume|\.)?|part|book) *([0-9]+|[ivx]+)\b', t, re.I)
    return m.group(1).lower() if m else None


def make_manifest(cache):
    path = os.path.join(cache, 'pg_catalog.csv')
    if not os.path.exists(path):
        data = fetch(f'{MIRROR}/cache/epub/feeds/pg_catalog.csv')
        if not data:
            sys.exit('catalogue not found on the mirror')
        write_atomic(path, data)
    with open(path, encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(io.StringIO(f.read()))
                if r['Type'] == 'Text' and r['Language'] == 'en']
    wanted, author = [], None
    with open(WANTED, encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('= '):
                author = line[2:]
            elif line and not line.startswith('#'):
                year, title = line.split('|', 1)
                wanted.append((author, int(year), title))
    by_key = {}
    for r in rows:
        first = r['Authors'].split(';')[0]
        by_key.setdefault(norm_title(r['Title']), []).append((first, int(r['Text#']), r['Title']))
    out, lost = [], []
    for author, year, title in wanted:
        hits = sorted((i, t) for first, i, t in by_key.get(norm_title(title), [])
                      if (first == author or first.startswith(author + ','))
                      and i not in BANNED_IDS and not BANNED_TITLE.search(t))
        whole = [h for h in hits if not volume(h[1])]
        if whole:
            picks = whole[:1]
        else:
            vols = {}
            for h in hits:
                vols.setdefault(volume(h[1]), h)
            picks = sorted(vols.values())
        if not picks:
            lost.append(f'{author}: {title}')
        out += [(i, ' '.join(t.split()), author, year) for i, t in picks]
    lines = ['id\ttitle\tauthor\tyear\tbytes']
    lines += [f'{i}\t{t}\t{a}\t{y}\t' for i, t, a, y in out]
    write_atomic(MANIFEST, ('\n'.join(lines) + '\n').encode())
    print(f'manifest: {len(out)} books for {len(wanted) - len(lost)}/{len(wanted)} works')
    print('not found:', '; '.join(lost) or 'none')


def read_manifest():
    with open(MANIFEST, encoding='utf-8') as f:
        rows = list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
    for r in rows:
        r['id'] = int(r['id'])
        if r['id'] in BANNED_IDS or BANNED_TITLE.search(r['title']):
            sys.exit(f'banned book in manifest: {r["id"]} {r["title"]}')
    return rows


# ------------------------------------------------------------------- build ----
def leak_check(paths, n=48):
    """Refuse to publish a corpus containing held-out SFT text; returns the
    number of snippets checked (same snippets as train/pretrain.py)."""
    heldout = os.path.join(HERE, 'sft_heldout.jsonl')
    if not os.path.exists(heldout):
        return 0
    with open(heldout, encoding='utf-8') as f:
        turns = [t for line in f for t in json.loads(line)['turns']]
    words = [' '.join(t['text'].split()).encode() for t in turns]
    snippets = [w[len(w) // 2 - n // 2: len(w) // 2 + n // 2]
                for w in words if len(w) >= 2 * n]
    for path in paths:
        with open(path, 'rb') as f:
            flat = re.sub(rb'\s+', b' ', f.read())
        if any(s in flat for s in snippets):
            sys.exit(f'held-out SFT text found in {path}; not publishing the corpus')
    return len(snippets)


def assemble(cache, rows, missing):
    """Clean, drop banned and duplicate texts, split by whole work, write."""
    seen, works, dropped, sizes = set(), {}, {}, {}
    for r in rows:
        i = r['id']
        if i in missing:
            continue
        with open(raw_path(cache, i), 'rb') as f:
            text = clean(f.read())
        if text is None:
            dropped[i] = 'no start/end markers'
            continue
        if BANNED_TEXT.search(text):
            dropped[i] = 'mentions Little Women characters'
            continue
        paras = {hashlib.md5(p.encode()).digest()
                 for p in text.split('\n\n') if len(p) > 200}
        if paras and len(paras & seen) > 0.3 * len(paras):
            dropped[i] = 'duplicates an earlier book'
            continue
        seen |= paras
        data = text.encode()
        sizes[i] = len(data)
        works.setdefault((r['author'], norm_title(r['title'])), []).append((i, data))
    order = sorted(works, key=lambda k: hashlib.sha256('|'.join(k).encode()).digest())
    val = set(order[:max(1, round(VAL_FRACTION * len(order)))])
    out = {}
    for name, keys in (('train', [k for k in order if k not in val]),
                       ('val', [k for k in order if k in val])):
        path = os.path.join(cache, f'fiction_{name}.txt')
        n = 0
        with open(path + '.tmp', 'wb') as f:
            for k in keys:
                for _, data in works[k]:
                    n += f.write(data + b'\n')
        out[name] = (path, n)
    checked = leak_check([path + '.tmp' for path, _ in out.values()])
    for path, _ in out.values():
        os.replace(path + '.tmp', path)
    report = {
        'books': len(sizes),
        'train_bytes': out['train'][1], 'val_bytes': out['val'][1],
        'val_ids': sorted(i for k in val for i, _ in works[k]),
        'missing_on_mirror': sorted(missing), 'dropped': dropped,
        'heldout_snippets_checked': checked, 'heldout_snippets_found': 0}
    lines = ['id\ttitle\tauthor\tyear\tbytes']
    lines += [f'{r["id"]}\t{r["title"]}\t{r["author"]}\t{r["year"]}\t{sizes.get(r["id"], 0)}'
              for r in rows]
    for path, body in ((REPORT, json.dumps(report, indent=1) + '\n'),
                       (MANIFEST, '\n'.join(lines) + '\n')):
        try:
            write_atomic(path, body.encode())
        except OSError as e:          # read-only checkout: the corpus still counts
            print(f'could not write {path}: {e}')
    print(json.dumps(report))
    for path, n in out.values():
        print(f'COMPLETE {path} {n} bytes')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache', default=CACHE)
    p.add_argument('--limit', type=int, help='test: fetch N books, write no corpus')
    p.add_argument('--max-seconds', type=float, help='stop downloading after this long')
    p.add_argument('--make-manifest', action='store_true')
    a = p.parse_args()
    t0 = time.time()
    os.makedirs(os.path.join(a.cache, 'raw'), exist_ok=True)
    if a.make_manifest:
        return make_manifest(a.cache)
    rows = read_manifest()
    missing = set()
    for n, r in enumerate(rows[:a.limit]):
        if a.max_seconds and time.time() - t0 > a.max_seconds:
            print(f'time limit: {n}/{len(rows)} books done; run again to resume')
            return 3
        if not download(a.cache, r['id']):
            print(f'not on mirror: {r["id"]} {r["title"]}')
            missing.add(r['id'])
        elif a.limit:
            with open(raw_path(a.cache, r['id']), 'rb') as f:
                text = clean(f.read())
            print(r['id'], r['title'], len(text or ''), repr((text or '')[:200]),
                  repr((text or '')[-200:]))
    if a.limit:
        return 0
    if len(missing) > 0.05 * len(rows):
        sys.exit(f'{len(missing)} books missing from the mirror; not building')
    assemble(a.cache, rows, missing)


if __name__ == '__main__':
    sys.exit(main())
