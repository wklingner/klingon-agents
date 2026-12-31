"""Fine-tune the pretrained NSA+COBS byte LM on Laurie's dialogue.

    python train/sft.py --init runs/r1/last.pt --out runs/sft1 [--names]

Data: data/sft_train.jsonl (train) and data/sft_heldout.jsonl (eval only,
never trained on). Text comes from render() in data/build_sft.py:
"Them: ...\\nLaurie: ...\\n" + a blank line. The loss is on Laurie's text
and the newline that ends it (the bytes after "Laurie:"), nothing else.

Saves last.pt (resumes from it), best.pt (lowest held-out loss),
samples.txt and log.txt into --out. The held-out set picks best.pt, so the
held-out number of best.pt is slightly optimistic; see notes.

Round 16 recipe (the round-15 run, lr 1e-4 for 300 steps, overfit after
step 25: heldout bpc 1.790 -> 3.585, train bpc 0.040):
  * lower lr, eval every 5 steps, early stop after --patience evals without
    a new best;
  * --mix: each step also trains on --mix_bs chunks of Laurie book prose
    (data/laurie_pretrain.txt, which has none of the held-out replies), as a
    plain LM loss weighted by --mix. It keeps the model a book-prose model
    while it learns the dialogue format.
  * last.pt stores its recipe. If --out holds a run with a different recipe
    (e.g. the round-15 run), its files are moved to --out/old-<n>/ and SFT
    starts again from --init, so `ssh lab-agents sft` does not resume an
    old, finished run.
  * at the end, best.pt is reloaded and writes '=== best step N' samples.

Round 17 (the round-16 run: heldout bpc 1.755 at step 150, no overfit, but
the replies still use wiki words like "telephone", "widely assigned"):
  * --dapt_steps: before the dialogue SFT, a short domain-adaptive pretrain
    on the book prose alone (plain LM loss, --dapt_ctx byte chunks). The
    last --book_heldout fraction of the book is held out; DAPT evaluates
    book bpc on it (and dialogue heldout bpc) every --dapt_eval steps and
    keeps the weights with the best book bpc (early stop by
    --dapt_patience). Those weights are saved as dapt.pt; a fresh SFT run
    in the same --out with the same recipe reuses dapt.pt. The --mix chunks
    come only from the book's training part.

Round 18 (the round-17 run: DAPT best book bpc 1.769 at dapt step 40,
SFT best heldout bpc 1.737 at step 50; samples less wiki-like but still
incoherent):
  * decode sweep at the end (not part of the recipe, so a finished run in
    the same --out with the same recipe only reloads best.pt and runs it):
    for each --decode_temps value, replies to the first Laurie turn of
    --decode_n held-out conversations. It logs the out-of-vocabulary word
    rate (words never seen in the book's training part or sft_train.jsonl),
    words per reply and empty replies, next to the same numbers for the
    real held-out replies, and writes 3 replies per temperature to
    samples.txt as '=== decode T=...'.

Round 19 (sweep result: oov T0.5 0.015, T0.7 0.034, T1 0.067, book 0.045;
T0.5 loops, e.g. "I'll do it for your confusion" three times; T0.7 replies
hit the 200-byte cap):
  * the sweep also logs rep3 (share of word 3-grams in a reply that repeat
    an earlier 3-gram of the same reply, averaged over replies) and cut
    (replies that hit the byte cap without a newline). --decode_max_new
    (default 400) sets the cap; the book's replies average ~46 words.
  * default temperatures 0.5,0.6,0.7,0.8. Samples during training now use
    --sample_temp (default 0.7, was a fixed 0.8). Neither is in the recipe.

Round 20 (sweep at cap 400: book oov 0.045 rep3 0.001; T0.5 0.017/0.078,
T0.6 0.012/0.016, T0.7 0.013/0.035, T0.8 0.026/0.003; cut 3-5 of 20 at every
T): T 0.8 is the only setting with rep3 near the book and oov under it, so
--sample_temp and reply() now default to 0.8. Decode-only, not in the recipe.

Round 24: --n_final_samples defaults to 20 (was 6), as laurie-evaluator asked,
because the lab's `sft` command takes no arguments. Not in the recipe.

Round 43 (six SFT recipes all at heldout_bpc 1.351-1.373, answers 1.9-2.4):
  * --boundary_w / --boundary_bytes: the first --boundary_bytes target bytes
    of each Laurie reply that follows a Them line (the space and the start of
    his text, where the reply has to take up the line before it) get loss
    weight --boundary_w; every other trained byte has weight 1. The training
    loss is sum(w * ce) / sum(w), so its scale stays the same and only the
    share of the reply start grows. The held-out eval stays unweighted, so
    heldout_bpc is comparable with earlier runs. Both flags are SFT recipe
    keys (not DAPT keys, so dapt.pt is reused); with --boundary_w 1 they are
    left out of the recipe, so it equals the pre-round-43 recipe.

Round 34 (T 0.5 still loops, rep3 0.057-0.073): after the plain sweep, an
extra sweep at --decode_block_temps (0.5,0.6) forbids any byte that would
repeat a --decode_block (24) byte run already in the reply (no-repeat
n-gram on bytes). Same seed as the plain sweep. Headers
'=== decode T=0.5 top_p=0.95 block=24'. Decode-only, not in the recipe.
"""
import argparse, hashlib, importlib.util, json, math, os, random, re, shutil, subprocess, sys, time

os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from model import Config, COBSLM  # noqa: E402

IGNORE = -100        # F.cross_entropy default ignore_index
PROMPT = 'Laurie:'


def load_build_sft():
    spec = importlib.util.spec_from_file_location(
        'build_sft', os.path.join(ROOT, 'data', 'build_sft.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def encode(turns, names, bs_mod, boundary_bytes=0):
    """Bytes of render(turns, names), per-byte 'train on this' flags and
    per-byte 'reply start' flags.

    flag[i] is True when byte i is part of Laurie's reply after "Laurie:"
    (the space, his text and the newline). Checked against render().
    start[i] is True for the first boundary_bytes bytes of a Laurie reply
    whose previous turn is not his (the reply to a Them line).
    """
    data, flags, start = bytearray(), [], []
    prev = None
    for t in turns:
        lab = bs_mod.label(t, names)
        head = (lab + ':').encode('utf-8')
        body = (' ' + t['text'] + '\n').encode('utf-8')
        data += head + body
        lau = t['who'] == 'laurie'
        flags += [False] * len(head) + [lau] * len(body)
        k = min(boundary_bytes, len(body)) if lau and prev not in (None, 'laurie') else 0
        start += [False] * len(head) + [True] * k + [False] * (len(body) - k)
        prev = t['who']
    data += b'\n'
    flags.append(False)
    start.append(False)
    assert bytes(data) == bs_mod.render(turns, names).encode('utf-8')
    return bytes(data), flags, start


def to_example(turns, names, bs_mod, ctx, boundary_w=1.0, boundary_bytes=0):
    """(x, y, w): inputs, targets (IGNORE off Laurie's replies) and per-target
    loss weights (boundary_w on reply-start bytes, 1 on other trained bytes,
    0 elsewhere)."""
    data, flags, start = encode(turns, names, bs_mod, boundary_bytes)
    data, flags, start = data[:ctx + 1], flags[:ctx + 1], start[:ctx + 1]
    x = torch.tensor(list(data[:-1]), dtype=torch.long)
    y = torch.tensor(list(data[1:]), dtype=torch.long)
    m = torch.tensor(flags[1:], dtype=torch.bool)   # flag of the target byte
    s = torch.tensor(start[1:], dtype=torch.bool)
    y[~m] = IGNORE
    w = m.float()
    w[s & m] = boundary_w
    return x, y, w


def collate(exs, device):
    T = max(len(e[0]) for e in exs)
    xs = torch.zeros(len(exs), T, dtype=torch.long)       # pad byte 0 at end
    ys = torch.full((len(exs), T), IGNORE, dtype=torch.long)
    ws = torch.zeros(len(exs), T)
    for i, (x, y, w) in enumerate(exs):
        xs[i, :len(x)], ys[i, :len(y)], ws[i, :len(w)] = x, y, w
    return xs.to(device), ys.to(device), ws.to(device)


def load_rows(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]


def loss_sum(model, xs, ys, ws=None):
    """Summed loss and count of trained bytes (padding-independent).
    With ws, also the weighted sum sum(w * ce) (third value)."""
    logits = model(xs)
    ce = torch.nn.functional.cross_entropy(
        logits.reshape(-1, logits.size(-1)), ys.reshape(-1),
        ignore_index=IGNORE, reduction='none')
    n = (ys != IGNORE).sum()
    if ws is None:
        return ce.sum(), n
    return ce.sum(), n, (ce * ws.reshape(-1)).sum()


@torch.no_grad()
def evaluate(model, exs, bs, device):
    model.eval()
    tot, n = 0.0, 0
    for i in range(0, len(exs), bs):
        xs, ys, _ = collate(exs[i:i + bs], device)
        l, c = loss_sum(model, xs, ys)       # unweighted: comparable bpc
        tot, n = tot + l.item(), n + c.item()
    model.train()
    return tot / max(n, 1)


def blocked_bytes(out, block):
    """Bytes that would complete a `block`-byte string already in out (the
    reply so far): a no-repeat n-gram rule on bytes, so the reply can't
    repeat any run of `block` bytes (~4-5 words at 24)."""
    n = block - 1
    if block <= 1 or len(out) < block:
        return set()
    tail, ban = bytes(out[-n:]), set()
    i = out.find(tail)
    while 0 <= i < len(out) - n:
        ban.add(out[i + n])
        i = out.find(tail, i + 1)
    return ban


def sample_next(logits, temperature, top_p, ban):
    """Same sampling as Transformer.generate (temperature, top-p), with the
    banned bytes masked out first."""
    logits = logits / temperature
    if ban:
        logits[list(ban)] = float('-inf')
    probs = torch.softmax(logits, -1)
    sp, si = probs.sort(-1, descending=True)
    sp = sp.masked_fill(sp.cumsum(-1) - sp > top_p, 0.0)
    return si[torch.multinomial(sp / sp.sum(), 1)].item()


@torch.no_grad()
def reply(model, prefix, device, max_new=200, temperature=0.8, top_p=0.95,
          with_cut=False, block=0):
    """Generate Laurie's next line after prefix + 'Laurie:'; stop at newline.
    with_cut=True also returns whether it hit max_new without a newline.
    block > 0 forbids repeating any `block`-byte run inside the reply."""
    model.eval()
    idx = torch.tensor([list((prefix + PROMPT).encode('utf-8'))],
                       dtype=torch.long, device=device)
    out, cut = bytearray(), True
    for _ in range(max_new):
        if block > 0:
            logits = model(idx[:, -model.c.ctx:])[0, -1].float()
            b = sample_next(logits, temperature, top_p, blocked_bytes(out, block))
            idx = torch.cat([idx, torch.tensor([[b]], dtype=torch.long, device=device)], 1)
        else:
            idx = model.generate(idx, 1, temperature=temperature, top_p=top_p)
        b = idx[0, -1].item()
        if b == 10:
            cut = False
            break
        out.append(b)
    model.train()
    text = out.decode('utf-8', 'replace').strip()
    return (text, cut) if with_cut else text


WORD = re.compile(r"[a-z]+")


def words(text):
    return WORD.findall(text.lower())


def word_stats(texts, vocab):
    """(oov rate over all words, mean words per text, number of empty texts)"""
    ws = [words(t) for t in texts]
    n = sum(len(w) for w in ws)
    oov = sum(1 for w in ws for x in w if x not in vocab)
    return oov / max(n, 1), n / max(len(texts), 1), sum(1 for w in ws if not w)


def rep3(text):
    """Share of word 3-grams that repeat an earlier 3-gram of the same text."""
    w = words(text)
    g = [tuple(w[i:i + 3]) for i in range(len(w) - 2)]
    return (len(g) - len(set(g))) / len(g) if g else 0.0


def decode_sweep(model, a, held_rows, vocab, bs_mod, dev, log, samples_path):
    prompts = []
    for r in held_rows:
        turns = r['turns']
        k = next((i for i, t in enumerate(turns) if t['who'] == 'laurie'), None)
        if k is not None:
            prompts.append((bs_mod.render(turns[:k], a.names)[:-1], turns[k]['text']))
        if len(prompts) >= a.decode_n:
            break
    ro, rw, re_ = word_stats([t for _, t in prompts], vocab)
    rr = sum(rep3(t) for _, t in prompts) / max(len(prompts), 1)
    log(f'decode book replies n {len(prompts)} oov {ro:.3f} words/reply {rw:.1f} '
        f'empty {re_} rep3 {rr:.3f}')
    # plain sweep at every T, then the repeat-block sweep at the low T's,
    # where the replies loop (same seed, so each pair differs only by the block)
    runs = [(t, 0) for t in a.decode_temps]
    if a.decode_block > 0:
        runs += [(t, a.decode_block) for t in a.decode_block_temps]
    # Round 35: the plain sweep at --decode_last goes last, so the lab's
    # `samples` (last 40 lines of samples.txt) shows it. Each run reseeds,
    # so the order does not change any reply.
    if (a.decode_last, 0) in runs:
        runs.remove((a.decode_last, 0))
        runs.append((a.decode_last, 0))
    with open(samples_path, 'a', encoding='utf-8') as f:
        for temp, blk in runs:
            torch.manual_seed(a.seed + 1)
            res = [reply(model, p, dev, max_new=a.decode_max_new, temperature=temp,
                         top_p=a.decode_top_p, with_cut=True, block=blk) for p, _ in prompts]
            outs = [t for t, _ in res]
            o, w, e = word_stats(outs, vocab)
            r3 = sum(rep3(t) for t in outs) / max(len(outs), 1)
            btag = f' block {blk}' if blk else ''
            log(f'decode T {temp:g} top_p {a.decode_top_p:g}{btag} n {len(outs)} '
                f'oov {o:.3f} words/reply {w:.1f} empty {e} rep3 {r3:.3f} '
                f'cut {sum(c for _, c in res)}')
            btag = f' block={blk}' if blk else ''
            f.write(f'=== decode T={temp:g} top_p={a.decode_top_p:g}{btag}\n')
            # The prompt (only Them: lines, since turn k is Laurie's first) and
            # the book's reply, in the same form as sample(), for eval/score.py.
            for (p, book_t), t in list(zip(prompts, outs))[:a.decode_write]:
                f.write(p + f'{PROMPT} {t}\n  [book: {book_t}]\n\n')


ALCOTT_BOOKS = os.path.join(ROOT, 'data', 'raw', 'alcott_books.txt')
ALCOTT_SCRIPT = os.path.join(ROOT, 'data', 'build_alcott_books.py')
ALCOTT_REPORT = os.path.join(ROOT, 'data', 'alcott_books_report.json')
# Round 39: the Laurie-weighted mix (laurie-researcher round 16): 3 copies of the
# 198 exchange blocks with a Laurie line, then alcott_books.txt unchanged. Its
# builder builds alcott_books.txt itself when that is missing (and restores
# alcott_books_report.json), so one call here covers both files.
LAURIE_MIX = os.path.join(ROOT, 'data', 'raw', 'laurie_mix.txt')
LAURIE_MIX_SCRIPT = os.path.join(ROOT, 'data', 'build_laurie_mix.py')
LAURIE_MIX_REPORT = os.path.join(ROOT, 'data', 'laurie_mix_report.json')
# git-ignored book file -> (builder script, committed report with its sha256)
BUILDERS = {ALCOTT_BOOKS: (ALCOTT_SCRIPT, ALCOTT_REPORT),
            LAURIE_MIX: (LAURIE_MIX_SCRIPT, LAURIE_MIX_REPORT)}


def ensure_book(path, target=None, script=None, report=None):
    """Build a git-ignored --book (alcott_books.txt, laurie_mix.txt) if it is missing.

    Runs its data/build_*.py (laurie-researcher), the way pretrain.py's
    load_fiction runs build_fiction.py. The builders rewrite committed report
    jsons; every known report is put back as it was, so the lab's checkout stays
    clean for the next `git pull`. Returns (built, sha256 of the book, sha256
    in the committed report or None) so the log shows whether the lab's build
    matches laurie-researcher's. target/script/report override BUILDERS with a
    single entry (used by the smoke test)."""
    builders = BUILDERS if target is None else {target: (script, report)}
    builders = {os.path.abspath(k): v for k, v in builders.items()}
    entry = builders.get(os.path.abspath(path))
    built = False
    if not os.path.exists(path):
        if entry is None:
            raise SystemExit(f'--book {path} not found')
        script, report = entry
        reports = {r for _, r in builders.values()}
        saved = {r: open(r, 'rb').read() for r in reports if os.path.exists(r)}
        print(f'building {path} with {script}', flush=True)
        try:
            subprocess.run([sys.executable, '-I', script], check=True,
                           stdout=subprocess.DEVNULL)
        finally:
            for r, data in saved.items():
                with open(r, 'wb') as f:
                    f.write(data)
        built = True
    with open(path, 'rb') as f:
        sha = hashlib.sha256(f.read()).hexdigest()
    want = None
    if entry is not None and os.path.exists(entry[1]):
        want = json.load(open(entry[1])).get('sha256')
    return built, sha, want


# What makes two runs "the same run" (steps/patience may change on resume).
RECIPE_KEYS = ('lr', 'warmup', 'wd', 'micro_bs', 'accum', 'names',
               'mix', 'mix_bs', 'mix_ctx', 'seed', 'book_heldout',
               'dapt_steps', 'dapt_lr', 'dapt_bs', 'dapt_accum', 'dapt_ctx', 'book',
               'boundary_w', 'boundary_bytes')
# Left out of the recipe when off (boundary_w 1), so older runs still match.
BOUNDARY_KEYS = ('boundary_w', 'boundary_bytes')
RUN_FILES = ('last.pt', 'best.pt', 'dapt.pt', 'samples.txt', 'log.txt')
# The recipe keys DAPT depends on. A new recipe that differs only in SFT keys
# (lr, patience, mix, ...) gets the archived run's dapt.pt back and skips DAPT,
# so an A/B of an SFT setting starts from the same DAPT weights.
DAPT_KEYS = ('wd', 'seed', 'book_heldout', 'dapt_steps', 'dapt_lr', 'dapt_bs',
             'dapt_accum', 'dapt_ctx', 'book')


def dapt_recipe(r):
    return {k: (r or {}).get(k) for k in DAPT_KEYS}


def archive_old_run(out):
    """Move a previous run's files into out/old-<n>/ and return that dir."""
    n = 1
    while os.path.exists(os.path.join(out, f'old-{n}')):
        n += 1
    dst = os.path.join(out, f'old-{n}')
    os.makedirs(dst)
    for f in RUN_FILES:
        if os.path.exists(os.path.join(out, f)):
            shutil.move(os.path.join(out, f), os.path.join(dst, f))
    return dst


def book_batch(book, n, length, rng, device):
    """n random byte chunks of the book, (x, y) for a plain LM loss."""
    xs, ys = [], []
    for _ in range(n):
        i = rng.randrange(0, len(book) - length - 1)
        c = torch.tensor(list(book[i:i + length + 1]), dtype=torch.long)
        xs.append(c[:-1])
        ys.append(c[1:])
    return torch.stack(xs).to(device), torch.stack(ys).to(device)


@torch.no_grad()
def book_eval(model, book, length, bs, device):
    """Mean LM loss over non-overlapping chunks of a held-out book part."""
    model.eval()
    starts = list(range(0, len(book) - length - 1, length)) or [0]
    tot, n = 0.0, 0
    for i in range(0, len(starts), bs):
        cs = [torch.tensor(list(book[j:j + length + 1]), dtype=torch.long)
              for j in starts[i:i + bs]]
        x = torch.stack([c[:-1] for c in cs]).to(device)
        y = torch.stack([c[1:] for c in cs]).to(device)
        logits = model(x)
        tot += torch.nn.functional.cross_entropy(
            logits.reshape(-1, logits.size(-1)), y.reshape(-1), reduction='sum').item()
        n += y.numel()
    model.train()
    return tot / max(n, 1)


def run_dapt(model, cfg, a, book, book_held, held, dev, rng, log, path, recipe):
    """Domain-adaptive pretrain on book prose; leaves the best weights in model."""
    L = min(a.dapt_ctx, cfg.ctx)
    assert len(book) > L + 1 and len(book_held) > 1, 'book too short for --dapt_ctx'
    decay = [q for q in model.parameters() if q.dim() >= 2]
    other = [q for q in model.parameters() if q.dim() < 2]
    opt = torch.optim.AdamW([{'params': decay, 'weight_decay': a.wd},
                             {'params': other, 'weight_decay': 0.0}],
                            lr=a.dapt_lr, betas=(0.9, 0.95))
    warm = min(10, max(1, a.dapt_steps // 10))

    def lr_at(i):
        if i < warm:
            return a.dapt_lr * (i + 1) / warm
        f = (i - warm) / max(1, a.dapt_steps - warm)
        return a.dapt_lr * (0.1 + 0.45 * (1 + math.cos(math.pi * min(f, 1.0))))

    def ev():
        return (book_eval(model, book_held, L, a.dapt_bs, dev),
                evaluate(model, held, a.micro_bs, dev))

    bl, hl = ev()
    log(f'dapt {a.dapt_steps} steps x {a.dapt_bs * a.dapt_accum} chunks of {L} bytes, '
        f'lr {a.dapt_lr:.1e}')
    log(f'dapt eval step 0 book_bpc {bl / math.log(2):.3f} heldout_bpc {hl / math.log(2):.3f}')
    best, best_step, bad = bl, 0, 0
    best_sd = {k: v.detach().to('cpu', copy=True) for k, v in model.state_dict().items()}
    model.train()
    t0 = time.time()
    for i in range(a.dapt_steps):
        for gp in opt.param_groups:
            gp['lr'] = lr_at(i)
        tot = 0.0
        for _ in range(a.dapt_accum):
            x, y = book_batch(book, a.dapt_bs, L, rng, dev)
            l = torch.nn.functional.cross_entropy(model(x).reshape(-1, cfg.vocab), y.reshape(-1))
            (l / a.dapt_accum).backward()
            tot += l.item() / a.dapt_accum
        if not math.isfinite(tot):
            raise RuntimeError(f'non-finite dapt loss at step {i}')
        gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
        s = i + 1
        if s % a.dapt_eval == 0 or s == a.dapt_steps:
            dt = (time.time() - t0) / a.dapt_eval
            t0 = time.time()
            bl, hl = ev()
            tag = ''
            if bl < best:
                best, best_step, bad, tag = bl, s, 0, ' (best)'
                best_sd = {k: v.detach().to('cpu', copy=True) for k, v in model.state_dict().items()}
            else:
                bad += 1
            log(f'dapt step {s} loss {tot:.4f} bpc {tot / math.log(2):.3f} gnorm {gn:.2f} '
                f'lr {lr_at(s):.2e} {dt:.2f}s/step | book_bpc {bl / math.log(2):.3f} '
                f'heldout_bpc {hl / math.log(2):.3f}{tag}')
            if a.dapt_patience > 0 and bad >= a.dapt_patience:
                log(f'dapt early stop: {bad} evals without a new best')
                break
    model.load_state_dict(best_sd)
    torch.save({'model': best_sd, 'recipe': recipe, 'config': cfg.to_dict(),
                'book_bpc': best / math.log(2), 'dapt_step': best_step}, path + '.tmp')
    os.replace(path + '.tmp', path)
    log(f'dapt done: best book_bpc {best / math.log(2):.3f} at dapt step {best_step}; saved {path}')
    del opt
    if dev.startswith('cuda'):
        torch.cuda.empty_cache()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--init', help='pretrained checkpoint (pretrain.py last.pt)')
    p.add_argument('--train', default=os.path.join(ROOT, 'data', 'sft_train.jsonl'))
    p.add_argument('--heldout', default=os.path.join(ROOT, 'data', 'sft_heldout.jsonl'))
    p.add_argument('--names', action='store_true',
                   help='speaker names (Jo, Amy, ...) instead of "Them"')
    p.add_argument('--steps', type=int, default=150)
    p.add_argument('--micro_bs', type=int, default=4)
    p.add_argument('--accum', type=int, default=4)
    # Round 41 tried lr 1e-5 (with --patience 6) on the same dapt.pt: best
    # heldout_bpc 1.364 at step 10 (eval step 0: 1.365), against 1.360 at
    # lr 3e-5, so SFT at 1e-5 barely moved the model. Round 42: lr back to
    # 3e-5; --patience stays 6.
    p.add_argument('--lr', type=float, default=3e-5)
    p.add_argument('--warmup', type=int, default=10)
    p.add_argument('--wd', type=float, default=0.1)
    p.add_argument('--patience', type=int, default=6,
                   help='stop after this many evals without a new best (0: never)')
    p.add_argument('--mix', type=float, default=0.5,
                   help='weight of the book-prose LM loss (0: off)')
    p.add_argument('--mix_bs', type=int, default=2)
    p.add_argument('--mix_ctx', type=int, default=512)
    # Round 32: default was laurie_scenes.txt (his conversations), the A/B against
    # the round-31 run on laurie_pretrain.txt (tie: 1.373 vs 1.370).
    # Round 35: default was exchanges.txt (best so far, heldout_bpc 1.355) (every back-and-forth of speech in the
    # (three books, in the SFT script layout; laurie-researcher round 12).
    # `book` is in the recipe, so the old run is archived to old-<n>/ and DAPT
    # is redone, not reused.
    # Round 37: default is data/raw/alcott_books.txt (all three novels minus the
    # held-out chapters, ~2 MB; laurie-researcher round 14), the A/B against
    # exchanges.txt (1.355). It is git-ignored; ensure_book() builds it.
    # (Result: 1.351, a tie.) Round 39: default is data/raw/laurie_mix.txt, the
    # alcott books with 3 extra copies of Laurie's exchange blocks in front
    # (Laurie lines 7.3% of the train part vs 2.8%), against the third-person
    # fault. Compare only heldout_bpc with 1.351: the book's held-out tail changed.
    p.add_argument('--book', default=LAURIE_MIX)
    # Round 43: extra loss weight on the start of each reply to a Them line.
    p.add_argument('--boundary_w', type=float, default=3.0,
                   help='loss weight of the first --boundary_bytes bytes of a reply (1: off)')
    p.add_argument('--boundary_bytes', type=int, default=32)
    p.add_argument('--book_heldout', type=float, default=0.05,
                   help='last fraction of the book kept out of DAPT and --mix')
    p.add_argument('--dapt_steps', type=int, default=150,
                   help='book-only LM steps before SFT (0: off)')
    p.add_argument('--dapt_lr', type=float, default=1e-4)
    p.add_argument('--dapt_bs', type=int, default=4)
    p.add_argument('--dapt_accum', type=int, default=2)
    p.add_argument('--dapt_ctx', type=int, default=1024)
    p.add_argument('--dapt_eval', type=int, default=10)
    p.add_argument('--dapt_patience', type=int, default=3)
    p.add_argument('--log_every', type=int, default=10)
    p.add_argument('--eval_every', type=int, default=5)
    p.add_argument('--n_samples', type=int, default=3)
    p.add_argument('--n_final_samples', type=int, default=20)
    p.add_argument('--decode_temps', type=lambda v: [float(x) for x in v.split(',') if x],
                   default=[0.5, 0.6, 0.7, 0.8],
                   help='temperatures for the final decode sweep ("" turns it off)')
    p.add_argument('--decode_top_p', type=float, default=0.95)
    p.add_argument('--decode_n', type=int, default=20)
    p.add_argument('--decode_max_new', type=int, default=400)
    p.add_argument('--decode_write', type=int, default=20,
                   help='replies per temperature written to samples.txt')
    p.add_argument('--decode_block', type=int, default=24,
                   help='extra sweep that forbids repeating any run of this many '
                        'bytes inside a reply (0 turns it off)')
    p.add_argument('--decode_block_temps', type=lambda v: [float(x) for x in v.split(',') if x],
                   default=[0.5, 0.6], help='temperatures for the repeat-block sweep')
    p.add_argument('--decode_last', type=float, default=0.7,
                   help='plain-sweep temperature written last in samples.txt')
    p.add_argument('--sample_temp', type=float, default=0.8)
    p.add_argument('--grad_ckpt', action=argparse.BooleanOptionalAction, default=True)
    p.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    p.add_argument('--seed', type=int, default=0)
    a = p.parse_args()

    os.makedirs(a.out, exist_ok=True)
    torch.manual_seed(a.seed)
    rng = random.Random(a.seed)
    dev = a.device
    last = os.path.join(a.out, 'last.pt')
    recipe = {k: getattr(a, k) for k in RECIPE_KEYS}
    if a.boundary_w == 1 or a.boundary_bytes <= 0:
        for k in BOUNDARY_KEYS:
            del recipe[k]
    # store the book path relative to the repo, so lab and local paths compare
    bk = os.path.abspath(a.book)
    recipe['book'] = os.path.relpath(bk, ROOT) if bk.startswith(ROOT + os.sep) else bk
    archived = None
    if os.path.exists(last):
        old = torch.load(last, map_location='cpu').get('recipe')
        if old != recipe:
            if not a.init:
                raise SystemExit(f'{last} has another recipe ({old}) and no --init given')
            archived = archive_old_run(a.out)
    reused_dapt = None
    if archived and a.dapt_steps > 0:
        old_dapt = os.path.join(archived, 'dapt.pt')
        if (os.path.exists(old_dapt) and dapt_recipe(
                torch.load(old_dapt, map_location='cpu').get('recipe')) == dapt_recipe(recipe)):
            shutil.copy2(old_dapt, os.path.join(a.out, 'dapt.pt'))
            reused_dapt = old_dapt
    src = last if os.path.exists(last) else a.init
    if not src:
        raise SystemExit('need --init (or an existing last.pt in --out)')
    s = torch.load(src, map_location=dev)
    cfg = Config(**s['config'])
    cfg.grad_ckpt = a.grad_ckpt
    model = COBSLM(cfg).to(dev)
    model.load_state_dict(s['model'])

    decay = [q for q in model.parameters() if q.dim() >= 2]
    other = [q for q in model.parameters() if q.dim() < 2]
    opt = torch.optim.AdamW([{'params': decay, 'weight_decay': a.wd},
                             {'params': other, 'weight_decay': 0.0}],
                            lr=a.lr, betas=(0.9, 0.95))
    step, best, best_step, bad = 0, float('inf'), 0, 0
    if src == last:          # resume SFT; pretrain optimizer state is not reused
        opt.load_state_dict(s['opt'])
        step, best = s['step'], s.get('best', best)
        best_step, bad = s.get('best_step', 0), s.get('bad', 0)
    del s

    bs_mod = load_build_sft()
    train_rows, held_rows = load_rows(a.train), load_rows(a.heldout)
    overlap = {r['id'] for r in train_rows} & {r['id'] for r in held_rows}
    assert not overlap, f'held-out rows in training set: {sorted(overlap)[:5]}'
    train = [to_example(r['turns'], a.names, bs_mod, cfg.ctx, a.boundary_w, a.boundary_bytes)
             for r in train_rows]
    held = [to_example(r['turns'], a.names, bs_mod, cfg.ctx) for r in held_rows]

    logf = open(os.path.join(a.out, 'log.txt'), 'a')

    def log(msg):
        print(msg, flush=True)
        logf.write(msg + '\n')
        logf.flush()

    if archived:
        log(f'previous run in {a.out} had another recipe; moved it to {archived}')
    if reused_dapt:
        log(f'dapt recipe unchanged: copied {reused_dapt} back to {a.out}')
    log(f'sft init {src} step {step} names {a.names} config {json.dumps(cfg.to_dict())}')
    log(f'recipe {json.dumps(recipe)}')
    book = book_held = b''
    if a.mix > 0 or a.dapt_steps > 0:
        built, sha, want = ensure_book(a.book)
        log(f'book {a.book}: {"built now, " if built else ""}sha256 {sha[:12]}'
            + ('' if want is None else f' (report {want[:12]}, '
               f'{"match" if sha == want else "DIFFERENT build"})'))
        with open(a.book, 'rb') as f:
            full = f.read()
        cut = int(len(full) * (1 - a.book_heldout))
        book, book_held = full[:cut], full[cut:]
        log(f'book {a.book}: train {len(book)} bytes, heldout {len(book_held)} bytes')
    if a.mix > 0:
        mix_ctx = min(a.mix_ctx, cfg.ctx)
        assert len(book) > mix_ctx + 1, 'book text too short for --mix_ctx'
        log(f'mix {a.mix} x {a.mix_bs} chunks of {mix_ctx} bytes from {a.book} '
            f'({len(book)} bytes)')
    n_tr = sum((y != IGNORE).sum().item() for _, y, _ in train)
    n_bd = sum(((w != 1) & (y != IGNORE)).sum().item() for _, y, w in train)
    log(f'train {len(train_rows)} conversations {n_tr} trained bytes; '
        f'heldout {len(held_rows)} conversations '
        f'{sum((y != IGNORE).sum().item() for _, y, _ in held)} bytes')
    if 'boundary_w' in recipe:
        w_bd = n_bd * a.boundary_w
        log(f'boundary: {n_bd} reply-start bytes ({n_bd / max(n_tr, 1):.1%}) at weight '
            f'{a.boundary_w:g}, {w_bd / max(w_bd + n_tr - n_bd, 1):.1%} of the train loss')

    dapt_pt = os.path.join(a.out, 'dapt.pt')
    if step == 0 and a.dapt_steps > 0:
        if os.path.exists(dapt_pt) and dapt_recipe(torch.load(dapt_pt, map_location='cpu').get('recipe')) == dapt_recipe(recipe):
            d = torch.load(dapt_pt, map_location=dev)
            model.load_state_dict(d['model'])
            log(f'dapt: reusing {dapt_pt} (best book_bpc {d["book_bpc"]:.3f} at dapt step {d["dapt_step"]})')
            del d
        else:
            run_dapt(model, cfg, a, book, book_held, held, dev, rng, log, dapt_pt, recipe)

    def lr_at(i):
        if i < a.warmup:
            return a.lr * (i + 1) / a.warmup
        f = (i - a.warmup) / max(1, a.steps - a.warmup)
        return a.lr * (0.1 + 0.45 * (1 + math.cos(math.pi * min(f, 1.0))))

    def save(path, **extra):
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(),
                    'step': step, 'best': best, 'best_step': best_step, 'bad': bad,
                    'recipe': recipe, 'config': cfg.to_dict(),
                    'names': a.names, **extra}, path + '.tmp')
        os.replace(path + '.tmp', path)

    def sample(n=None, head=None):
        with open(os.path.join(a.out, 'samples.txt'), 'a', encoding='utf-8') as f:
            f.write(f'=== {head or f"step {step}"}\n')
            for r in held_rows[:n or a.n_samples]:
                turns = r['turns']
                k = next((i for i, t in enumerate(turns) if t['who'] == 'laurie'), None)
                if k is None:
                    continue
                prefix = bs_mod.render(turns[:k], a.names)[:-1]   # drop blank line
                f.write(prefix + f'{PROMPT} {reply(model, prefix, dev, temperature=a.sample_temp)}\n'
                        f'  [book: {turns[k]["text"]}]\n\n')

    if step == 0:
        vl = evaluate(model, held, a.micro_bs, dev)
        log(f'eval step 0 heldout_loss {vl:.4f} heldout_bpc {vl / math.log(2):.3f}')
        sample()

    order = []
    model.train()
    t0 = time.time()
    stopped = a.patience > 0 and bad >= a.patience
    while step < a.steps and not stopped:
        for gp in opt.param_groups:
            gp['lr'] = lr_at(step)
        tot, cnt = 0.0, 0
        parts = []
        for _ in range(a.accum):
            if len(order) < a.micro_bs:
                order += rng.sample(range(len(train)), len(train))
            parts.append([train[order.pop()] for _ in range(a.micro_bs)])
        # weighted mean over all trained bytes in the step: sum(w*ce) / sum(w)
        # (w is 1 on every trained byte unless --boundary_w is on)
        w_all = sum(w.sum().item() for part in parts for _, _, w in part)
        for part in parts:
            l, c, lw = loss_sum(model, *collate(part, dev))
            (lw / w_all).backward()
            tot, cnt = tot + l.item(), cnt + c.item()   # logged bpc: unweighted
        tot /= max(cnt, 1)
        bl = 0.0
        if a.mix > 0:
            bx, by = book_batch(book, a.mix_bs, mix_ctx, rng, dev)
            lb = torch.nn.functional.cross_entropy(
                model(bx).reshape(-1, cfg.vocab), by.reshape(-1))
            (a.mix * lb).backward()
            bl = lb.item()
        if not math.isfinite(tot) or not math.isfinite(bl):
            raise RuntimeError(f'non-finite loss at step {step}')
        gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
        step += 1
        if step % a.log_every == 0 or step == 1:
            dt = (time.time() - t0) / (a.log_every if step > 1 else 1)
            t0 = time.time()
            mem = (torch.cuda.max_memory_allocated() / 2**30) if dev.startswith('cuda') else 0
            log(f'step {step} loss {tot:.4f} bpc {tot / math.log(2):.3f} '
                f'book_bpc {bl / math.log(2):.3f} gnorm {gn:.2f} lr {lr_at(step):.2e} {dt:.2f}s/step mem {mem:.2f}G')
        if step % a.eval_every == 0 or step == a.steps:
            vl = evaluate(model, held, a.micro_bs, dev)
            tag = ''
            if vl < best:
                best, best_step, bad = vl, step, 0
                save(os.path.join(a.out, 'best.pt'), heldout_loss=vl)
                tag = ' (best)'
                sample()
            else:
                bad += 1
            log(f'eval step {step} heldout_loss {vl:.4f} '
                f'heldout_bpc {vl / math.log(2):.3f}{tag}')
            if a.patience > 0 and bad >= a.patience:
                stopped = True
                log(f'early stop: {bad} evals without a new best')
            save(last)
    best_pt = os.path.join(a.out, 'best.pt')
    if os.path.exists(best_pt):
        model.load_state_dict(torch.load(best_pt, map_location=dev)['model'])
        sample(a.n_final_samples, f'best step {best_step}')
    if a.decode_temps and a.decode_n > 0:
        vocab = set(words(book.decode('utf-8', 'replace')))
        for r in train_rows:
            for t in r['turns']:
                vocab.update(words(t['text']))
        decode_sweep(model, a, held_rows, vocab, bs_mod, dev, log,
                     os.path.join(a.out, 'samples.txt'))
    log(f'done best heldout_bpc {best / math.log(2):.3f} at step {best_step}')


if __name__ == '__main__':
    main()
