"""Pretrain the NSA+COBS byte LM. fp32 only (GTX 970 has no fast fp16).

    python train/pretrain.py --out runs/r2            # fiction, ~30M, ~44 h budget
    python train/pretrain.py --out runs/r1 --data enwik8 --size 20m --steps 6000 \\
        --grad_ckpt                                   # the finished enwik8 run
    python train/pretrain.py --out /tmp/s --tiny --data synthetic --steps 3

Without --steps the run is time-budgeted: steps --time_from..--time_to are
timed, then the total is fixed at --hours * 0.95 / (s/step) and saved in the
checkpoint, so a resume keeps the same schedule. Warmup is longer than the
timing window, so the lr schedule is the same as with that --steps given.

Saves last.pt (resumes from it), samples.txt and log.txt into --out.
"""
import argparse, io, json, math, os, re, subprocess, sys, time, urllib.request, zipfile

# fewer fragmentation OOMs on the 4 GB card; must be set before CUDA init
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from model import Config, COBSLM  # noqa: E402
from model.diagnostics import (selector_report, format_report,  # noqa: E402
                               branch_ablation, format_ablation,
                               selector_swap, format_swap,
                               selector_budget, format_budget,
                               selector_paired, format_paired)

ENWIK8 = 'http://mattmahoney.net/dc/enwik8.zip'
DEFAULT_DATA_DIR = os.path.expanduser('~/.cache/cobs-data')

# model sizes, head dim 64 throughout
SIZES = {
    '20m': dict(d_model=384, n_layers=12, n_heads=6, n_kv_heads=2, ffn=1152),  # 20.83M
    '30m': dict(d_model=512, n_layers=11, n_heads=8, n_kv_heads=2, ffn=1344),  # 30.20M
}


def heldout_snippets(root=ROOT, n=48):
    """Whitespace-collapsed n-byte snippets from the middle of every long
    held-out SFT turn (both speakers)."""
    path = os.path.join(root, 'data', 'sft_heldout.jsonl')
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding='utf-8') as f:
        for line in f:
            for t in json.loads(line)['turns']:
                w = re.sub(r'\s+', ' ', t['text']).strip().encode('utf-8')
                if len(w) >= 2 * n:
                    mid = len(w) // 2
                    out.append(w[mid - n // 2: mid + n // 2])
    return out


def leak_check(blob, snippets):
    """Held-out SFT text must not appear anywhere in the pretraining corpus."""
    flat = re.sub(rb'\s+', b' ', blob)
    hits = [s for s in snippets if s in flat]
    if hits:
        raise RuntimeError(f'{len(hits)} held-out SFT snippets found in the '
                           f'pretraining corpus, e.g. {hits[0]!r}; refusing to train')
    return len(snippets)


def load_fiction(data_dir, root=ROOT):
    """fiction_{train,val}.txt from data/build_fiction.py (fiction-corpus).
    Built on first use if missing and data_dir is the default cache."""
    d = os.path.join(data_dir, 'fiction')
    tr, va = (os.path.join(d, f'fiction_{s}.txt') for s in ('train', 'val'))
    if not (os.path.exists(tr) and os.path.exists(va)):
        script = os.path.join(root, 'data', 'build_fiction.py')
        if not os.path.exists(script) or \
                os.path.abspath(data_dir) != os.path.abspath(DEFAULT_DATA_DIR):
            raise FileNotFoundError(f'{tr} / {va} missing: run data/build_fiction.py')
        print(f'building fiction corpus with {script}', flush=True)
        subprocess.run([sys.executable, '-I', script], check=True)
    blobs = []
    for fn in (tr, va):
        with open(fn, 'rb') as f:
            blobs.append(f.read())
    n = leak_check(blobs[0] + b'\n' + blobs[1], heldout_snippets(root))
    print(f'fiction train {len(blobs[0])} bytes, val {len(blobs[1])} bytes; '
          f'leak check: 0 of {n} held-out snippets found', flush=True)
    return tuple(torch.frombuffer(bytearray(b), dtype=torch.uint8) for b in blobs)


def load_data(kind, data_dir):
    if kind == 'synthetic':          # smoke tests: repeated random snippets
        g = torch.Generator().manual_seed(0)
        base = torch.randint(32, 127, (4096,), generator=g, dtype=torch.uint8)
        d = base.repeat(64)
        return d[:200_000], d[200_000:230_000]
    if kind == 'fiction':
        return load_fiction(data_dir)
    path = os.path.join(data_dir, 'enwik8')
    if not os.path.exists(path):
        os.makedirs(data_dir, exist_ok=True)
        print(f'downloading {ENWIK8}', flush=True)
        raw = urllib.request.urlopen(ENWIK8, timeout=120).read()
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            with open(path + '.tmp', 'wb') as f:
                f.write(z.read('enwik8'))
        os.replace(path + '.tmp', path)
    with open(path, 'rb') as f:
        d = torch.frombuffer(bytearray(f.read()), dtype=torch.uint8)
    return d[:90_000_000], d[90_000_000:95_000_000]   # standard train / valid


def batch(data, bs, ctx, device, gen=None):
    ix = torch.randint(len(data) - ctx - 1, (bs,), generator=gen)
    x = torch.stack([data[i:i + ctx] for i in ix]).long()
    y = torch.stack([data[i + 1:i + ctx + 1] for i in ix]).long()
    return x.to(device), y.to(device)


@torch.no_grad()
def evaluate(model, data, a, device, n):
    model.eval()
    g = torch.Generator().manual_seed(1234)
    tot = 0.0
    for _ in range(n):
        x, y = batch(data, a.eval_bs, a.ctx, device, g)
        tot += model(x, y)[1].item()
    model.train()
    return tot / n


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--data', default='fiction', choices=['fiction', 'enwik8', 'synthetic'])
    p.add_argument('--data_dir', default=DEFAULT_DATA_DIR)
    p.add_argument('--size', default='30m', choices=sorted(SIZES))
    p.add_argument('--steps', type=int, default=None,
                   help='total steps; default: fixed from --hours after timing')
    p.add_argument('--hours', type=float, default=44.0,
                   help='wall-clock budget for the training steps (GOAL: < 48 h)')
    p.add_argument('--time_from', type=int, default=20)
    p.add_argument('--time_to', type=int, default=60)
    p.add_argument('--micro_bs', type=int, default=None,
                   help='default 2 without grad ckpt, 4 with it')
    p.add_argument('--accum', type=int, default=None,
                   help='default 16 // micro_bs (16 sequences per step)')
    p.add_argument('--eval_bs', type=int, default=4)
    p.add_argument('--ctx', type=int, default=1024)
    p.add_argument('--lr', type=float, default=6e-4)
    p.add_argument('--warmup', type=int, default=300)
    p.add_argument('--wd', type=float, default=0.1)
    p.add_argument('--rank', type=int, default=4)
    p.add_argument('--top_k', type=int, default=16)
    p.add_argument('--log_every', type=int, default=20)
    p.add_argument('--eval_every', type=int, default=500)
    p.add_argument('--eval_iters', type=int, default=20)
    p.add_argument('--save_every', type=int, default=250)
    p.add_argument('--max_bad_steps', type=int, default=5,
                   help='non-finite loss/grad steps in a row before giving up')
    p.add_argument('--paired_iters', type=int, default=50,
                   help='val batches for the paired selector test (finished ckpt)')
    p.add_argument('--long_sample', type=int, default=2500,
                   help='bytes of the extra prose-prompt sample (finished ckpt)')
    # off by default: no recompute. Without it micro_bs 2 fits (30m: 2.39 GiB
    # peak measured on the GTX 970 by train/bench.py, 6.87 s/step vs 8.15 s
    # for micro_bs 1), but micro_bs 4 at ctx 1024 needs ~4.8 GB even at 20m (OOM).
    p.add_argument('--grad_ckpt', action=argparse.BooleanOptionalAction,
                   default=False)
    p.add_argument('--tiny', action='store_true', help='small config for CPU')
    p.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    a = p.parse_args()
    if a.micro_bs is None:
        a.micro_bs = 4 if a.grad_ckpt else 2
    if a.accum is None:
        a.accum = max(1, 16 // a.micro_bs)
    if a.steps is None and not (0 <= a.time_from < a.time_to < a.warmup):
        raise SystemExit('time budget needs time_from < time_to < warmup')

    os.makedirs(a.out, exist_ok=True)
    torch.manual_seed(0)
    dev = a.device
    if a.tiny:
        cfg = Config(d_model=64, n_layers=2, n_heads=4, n_kv_heads=2, ffn=128,
                     ctx=a.ctx, block=16, top_k=2, window=32, rank=a.rank)
    else:
        cfg = Config(ctx=a.ctx, rank=a.rank, top_k=a.top_k, grad_ckpt=a.grad_ckpt,
                     **SIZES[a.size])
    model = COBSLM(cfg).to(dev)
    decay = [p_ for n, p_ in model.named_parameters() if p_.dim() >= 2]
    other = [p_ for n, p_ in model.named_parameters() if p_.dim() < 2]
    opt = torch.optim.AdamW([{'params': decay, 'weight_decay': a.wd},
                             {'params': other, 'weight_decay': 0.0}],
                            lr=a.lr, betas=(0.9, 0.95))
    step = 0
    skipped = 0          # steps dropped for a non-finite loss or grad norm
    budgeted = a.steps is None      # total not known until timed
    if budgeted:
        a.steps = 10**9
    ck = os.path.join(a.out, 'last.pt')
    if os.path.exists(ck):
        s = torch.load(ck, map_location=dev)
        old = {k: v for k, v in s.get('config', {}).items() if k != 'grad_ckpt'}
        new = {k: v for k, v in cfg.to_dict().items() if k != 'grad_ckpt'}
        if old != new:
            raise RuntimeError(f'{ck} holds a different model {old}; this run '
                               f'wants {new}. Move the old run out of --out first.')
        model.load_state_dict(s['model'])
        opt.load_state_dict(s['opt'])
        step = s['step']
        if 'rng' in s:       # same batch order as an uninterrupted run
            torch.set_rng_state(s['rng'].cpu())
        skipped = s.get('skipped', 0)
        if budgeted:
            if s.get('steps'):                 # budget fixed by an earlier timing
                a.steps, budgeted = s['steps'], False
            elif step >= a.time_from:          # old ckpt without a saved total
                raise RuntimeError(f'{ck} has no saved step total; pass --steps')
        print(f'resumed from step {step}', flush=True)

    train_d, val_d = load_data(a.data, a.data_dir)
    logf = open(os.path.join(a.out, 'log.txt'), 'a')

    def log(msg):
        print(msg, flush=True)
        logf.write(msg + '\n')
        logf.flush()

    log(f'config {json.dumps(cfg.to_dict())}')
    log(f'params {model.n_params() / 1e6:.2f}M device {dev} data {a.data} '
        f'micro_bs {a.micro_bs} accum {a.accum} grad_ckpt {a.grad_ckpt} '
        f'tokens/step {a.micro_bs * a.accum * a.ctx} '
        f'steps {"budget %.1f h" % a.hours if budgeted else a.steps}')

    def lr_at(s):
        if s < a.warmup:
            return a.lr * (s + 1) / a.warmup
        f = (s - a.warmup) / max(1, a.steps - a.warmup)
        return a.lr * (0.1 + 0.45 * (1 + math.cos(math.pi * min(f, 1.0))))

    def save():
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(),
                    'step': step, 'config': cfg.to_dict(),
                    'steps': None if budgeted else a.steps,
                    'rng': torch.get_rng_state(), 'skipped': skipped},
                   ck + '.tmp')
        os.replace(ck + '.tmp', ck)

    def prose_offset(n_p):
        # start of a paragraph in mid-val prose, not the front matter / table
        # of contents at val[0] (which made every periodic sample a CHAPTER list)
        at = min(10_000, max(0, len(val_d) // 2 - n_p))
        raw = bytes(val_d[at:at + 4096].to(torch.uint8).tolist())
        cut = raw.find(b'\n\n')
        return at + (cut + 2 if 0 <= cut < len(raw) - n_p - 2 else 0)

    def sample():
        n_p = 128
        off = prose_offset(n_p)
        model.eval()
        prompt = val_d[off:off + n_p].long()[None].to(dev)
        out = model.generate(prompt, 256)[0, prompt.shape[1]:].cpu()
        model.train()
        txt = bytes(out.to(torch.uint8).tolist()).decode('utf-8', 'replace')
        with open(os.path.join(a.out, 'samples.txt'), 'a') as f:
            f.write(f'=== step {step} prompt val[{off}:{off + n_p}]\n{txt}\n\n')

    def long_sample():
        # finished ckpt only: a long continuation of a prose prompt (not the
        # front matter at val[0]) so copy rate and distinct-2 can be scored.
        # Header '=== step N long ...' still matches eval/score.py --pretrain.
        n_p, n = 512, a.long_sample
        if n <= 0:
            return
        off = prose_offset(n_p)
        prompt = val_d[off:off + n_p].long()[None].to(dev)
        torch.manual_seed(1234)
        model.eval()
        with torch.no_grad():
            out = model.generate(prompt, n)[0, prompt.shape[1]:].cpu()
        model.train()
        txt = bytes(out.to(torch.uint8).tolist()).decode('utf-8', 'replace')
        with open(os.path.join(a.out, 'samples.txt'), 'a') as f:
            f.write(f'=== step {step} long {n} bytes, prompt val[{off}:{off + n_p}]\n'
                    f'{txt}\n\n')
        log(f'long sample step {step}: {n} bytes after val[{off}:{off + n_p}] '
            f'-> samples.txt')

    def final_report(tag, ablate=False):
        vl = evaluate(model, val_d, a, dev, a.eval_iters)
        log(f'eval step {step} val_loss {vl:.4f} val_bpc {vl / math.log(2):.3f}{tag}')
        # COBS vs mean-only vs oracle block selection on one val sequence
        xs, _ = batch(val_d, 1, a.ctx, dev, torch.Generator().manual_seed(99))
        log(format_report(step, selector_report(model, xs)))
        if ablate:
            # val loss with each branch switched off (same val batches as eval)
            res = branch_ablation(
                model, lambda: evaluate(model, val_d, a, dev, a.eval_iters))
            log(format_ablation(step, res))
            # same model, top-k picker swapped: cobs vs mean-only vs oracle
            res = selector_swap(
                model, lambda: evaluate(model, val_d, a, dev, a.eval_iters))
            log(format_swap(step, res))
            # same swap at tighter test-time budgets, where picks are forced
            at = model.blocks[0].attn
            ks = tuple(k for k in (4, 8) if k < at.top_k) or (1,)   # (1,) for --tiny
            res = selector_budget(
                model, lambda: evaluate(model, val_d, a, dev, a.eval_iters), ks)
            log(format_budget(step, res, a.ctx, at.block, at.top_k))
            # paired per-sequence test: is the cobs vs mean-only gap > noise?
            # scored on forced-choice positions only, more val sequences
            g = torch.Generator().manual_seed(4321)
            bs = [batch(val_d, a.eval_bs, a.ctx, dev, g)
                  for _ in range(a.paired_iters)]
            res = selector_paired(model, bs, ks + (at.top_k,))
            log(format_paired(step, res))

    if step >= a.steps:
        # finished checkpoint in --out: a re-run would otherwise do nothing.
        # Report on the trained model (incl. the selector diagnostic) instead.
        log(f'checkpoint already at step {step} >= --steps {a.steps}: '
            f'report only, no training')
        final_report(' (finished ckpt)', ablate=True)
        sample()
        long_sample()
        log('done')
        return

    def sync():
        if dev.startswith('cuda'):
            torch.cuda.synchronize()

    model.train()
    t0 = time.time()
    t_from = None
    bad = 0
    while step < a.steps:
        if budgeted and step == a.time_from:
            sync()
            t_from = time.time()
        for gp in opt.param_groups:
            gp['lr'] = lr_at(step)
        tot = 0.0
        for _ in range(a.accum):
            x, y = batch(train_d, a.micro_bs, a.ctx, dev)
            loss = model(x, y)[1] / a.accum
            loss.backward()
            tot += loss.item()
        gn = torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        if not (math.isfinite(tot) and math.isfinite(gn.item())):
            # Skip the update: clipping a NaN/inf norm would write NaN
            # into every weight. Give up only if it keeps happening.
            opt.zero_grad(set_to_none=True)
            skipped += 1
            bad += 1
            log(f'skip step {step}: loss {tot} gnorm {gn.item()} '
                f'({bad} in a row, {skipped} total)')
            if bad >= a.max_bad_steps:
                raise RuntimeError(f'non-finite loss/grad for {bad} steps '
                                   f'in a row at step {step}')
            continue
        bad = 0
        opt.step()
        opt.zero_grad(set_to_none=True)
        step += 1
        if budgeted and step == a.time_to and t_from is not None:
            sync()
            dt = (time.time() - t_from) / (a.time_to - a.time_from)
            a.steps = max(step + 1, int(a.hours * 3600 * 0.95 / dt))
            budgeted = False
            log(f'timing steps {a.time_from}-{a.time_to}: {dt:.3f}s/step -> '
                f'steps {a.steps} ({a.steps * dt / 3600:.1f} h of steps, '
                f'{a.steps * a.micro_bs * a.accum * a.ctx / 1e6:.0f}M tokens)')
            save()
        if step % a.log_every == 0 or step == 1:
            dt = (time.time() - t0) / (a.log_every if step > 1 else 1)
            t0 = time.time()
            mem = (torch.cuda.max_memory_allocated() / 2**30) if dev.startswith('cuda') else 0
            eta = '' if budgeted else f' eta {(a.steps - step) * dt / 3600:.1f}h'
            log(f'step {step} loss {tot:.4f} bpc {tot / math.log(2):.3f} '
                f'gnorm {gn:.2f} lr {lr_at(step):.2e} {dt:.2f}s/step '
                f'mem {mem:.2f}G{eta}')
        if step % a.eval_every == 0 or step == a.steps:
            final_report('', ablate=step == a.steps)
            sample()
        if step % a.save_every == 0 or step == a.steps:
            save()
    log('done')


if __name__ == '__main__':
    main()
