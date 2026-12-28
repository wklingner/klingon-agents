"""Pretrain the NSA+COBS byte LM. fp32 only (GTX 970 has no fast fp16).

    python train/pretrain.py --out runs/r1            # enwik8, ~20M params
    python train/pretrain.py --out /tmp/s --tiny --data synthetic --steps 3

Saves last.pt (resumes from it), samples.txt and log.txt into --out.
"""
import argparse, io, json, math, os, sys, time, urllib.request, zipfile

# fewer fragmentation OOMs on the 4 GB card; must be set before CUDA init
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from model import Config, COBSLM  # noqa: E402
from model.diagnostics import (selector_report, format_report,  # noqa: E402
                               branch_ablation, format_ablation,
                               selector_swap, format_swap,
                               selector_budget, format_budget,
                               selector_paired, format_paired)

ENWIK8 = 'http://mattmahoney.net/dc/enwik8.zip'


def load_data(kind, data_dir):
    if kind == 'synthetic':          # smoke tests: repeated random snippets
        g = torch.Generator().manual_seed(0)
        base = torch.randint(32, 127, (4096,), generator=g, dtype=torch.uint8)
        d = base.repeat(64)
        return d[:200_000], d[200_000:230_000]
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
        x, y = batch(data, a.micro_bs, a.ctx, device, g)
        tot += model(x, y)[1].item()
    model.train()
    return tot / n


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--data', default='enwik8', choices=['enwik8', 'synthetic'])
    p.add_argument('--data_dir', default=os.path.expanduser('~/.cache/cobs-data'))
    p.add_argument('--steps', type=int, default=6000)
    p.add_argument('--micro_bs', type=int, default=4)
    p.add_argument('--accum', type=int, default=4)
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
    p.add_argument('--paired_iters', type=int, default=50,
                   help='val batches for the paired selector test (finished ckpt)')
    # on by default: without it ctx 1024 x micro_bs 4 needs ~4.8 GB (OOM on
    # the GTX 970); with it ~1.1 GB. --no-grad_ckpt turns it off.
    p.add_argument('--grad_ckpt', action=argparse.BooleanOptionalAction,
                   default=True)
    p.add_argument('--tiny', action='store_true', help='small config for CPU')
    p.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    a = p.parse_args()

    os.makedirs(a.out, exist_ok=True)
    torch.manual_seed(0)
    dev = a.device
    if a.tiny:
        cfg = Config(d_model=64, n_layers=2, n_heads=4, n_kv_heads=2, ffn=128,
                     ctx=a.ctx, block=16, top_k=2, window=32, rank=a.rank)
    else:
        cfg = Config(ctx=a.ctx, rank=a.rank, top_k=a.top_k, grad_ckpt=a.grad_ckpt)
    model = COBSLM(cfg).to(dev)
    decay = [p_ for n, p_ in model.named_parameters() if p_.dim() >= 2]
    other = [p_ for n, p_ in model.named_parameters() if p_.dim() < 2]
    opt = torch.optim.AdamW([{'params': decay, 'weight_decay': a.wd},
                             {'params': other, 'weight_decay': 0.0}],
                            lr=a.lr, betas=(0.9, 0.95))
    step = 0
    ck = os.path.join(a.out, 'last.pt')
    if os.path.exists(ck):
        s = torch.load(ck, map_location=dev)
        model.load_state_dict(s['model'])
        opt.load_state_dict(s['opt'])
        step = s['step']
        print(f'resumed from step {step}', flush=True)

    train_d, val_d = load_data(a.data, a.data_dir)
    logf = open(os.path.join(a.out, 'log.txt'), 'a')

    def log(msg):
        print(msg, flush=True)
        logf.write(msg + '\n')
        logf.flush()

    log(f'config {json.dumps(cfg.to_dict())}')
    log(f'params {model.n_params() / 1e6:.2f}M device {dev} '
        f'tokens/step {a.micro_bs * a.accum * a.ctx}')

    def lr_at(s):
        if s < a.warmup:
            return a.lr * (s + 1) / a.warmup
        f = (s - a.warmup) / max(1, a.steps - a.warmup)
        return a.lr * (0.1 + 0.45 * (1 + math.cos(math.pi * min(f, 1.0))))

    def save():
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(),
                    'step': step, 'config': cfg.to_dict()}, ck + '.tmp')
        os.replace(ck + '.tmp', ck)

    def sample():
        model.eval()
        prompt = val_d[:128].long()[None].to(dev)
        out = model.generate(prompt, 256)[0, 128:].cpu()
        model.train()
        txt = bytes(out.to(torch.uint8).tolist()).decode('utf-8', 'replace')
        with open(os.path.join(a.out, 'samples.txt'), 'a') as f:
            f.write(f'=== step {step}\n{txt}\n\n')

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
            bs = [batch(val_d, a.micro_bs, a.ctx, dev, g)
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
        log('done')
        return

    model.train()
    t0 = time.time()
    while step < a.steps:
        for gp in opt.param_groups:
            gp['lr'] = lr_at(step)
        tot = 0.0
        for _ in range(a.accum):
            x, y = batch(train_d, a.micro_bs, a.ctx, dev)
            loss = model(x, y)[1] / a.accum
            loss.backward()
            tot += loss.item()
        if not math.isfinite(tot):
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
                f'gnorm {gn:.2f} lr {lr_at(step):.2e} {dt:.2f}s/step mem {mem:.2f}G')
        if step % a.eval_every == 0 or step == a.steps:
            final_report('', ablate=step == a.steps)
            sample()
        if step % a.save_every == 0 or step == a.steps:
            save()
    log('done')


if __name__ == '__main__':
    main()
