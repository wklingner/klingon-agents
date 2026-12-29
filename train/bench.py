"""Time the dense-mask selection branch against model/sel_gather.py.

    .venv/bin/python3 train/bench.py                  # cpu, and cuda if there
    .venv/bin/python3 train/bench.py --devices cuda --sizes 30m

Branch: selection attention only (mask build + SDPA vs sel_gather).
Step: one micro-batch forward+backward through the whole model, times
accum = 16 // micro_bs, plus one clip + AdamW step. The "gather" model is
attention.py's forward with only the selection lines replaced (in memory;
the file is not changed), i.e. the edit cobs-architect would make.
"""
import argparse, inspect, math, os, sys, textwrap, time

os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch
import torch.nn.functional as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'train'))
from model import Config, COBSLM, attention  # noqa: E402
from model.sel_gather import sel_gather  # noqa: E402
from pretrain import SIZES  # noqa: E402

GATHER = '''\
        o_sel = sel_gather(q, k, v, idx, vals, L)
        if return_aux:
            sel = torch.zeros(B, self.hkv, T, nb, dtype=torch.bool, device=dev)
            sel.scatter_(-1, idx, torch.isfinite(vals))
            aux = {'sel': sel, 'scores': s}
'''


def gather_forward():
    """NSACobsAttention.forward with the dense selection lines swapped out."""
    src = textwrap.dedent(inspect.getsource(attention.NSACobsAttention.forward))
    a = src.index('        sel = torch.zeros(B')
    b = src.index('    g = torch.sigmoid(self.gate(x))')
    ns = dict(vars(attention), sel_gather=sel_gather)
    exec(src[:a] + GATHER + '\n' + src[b:], ns)
    return ns['forward']


def dense_sel(q, k, v, idx, vals, L, g):
    """The selection lines of attention.py, on their own."""
    B, _, T, _ = q.shape
    Hkv, nb = k.shape[1], T // L
    sel = torch.zeros(B, Hkv, T, nb, dtype=torch.bool, device=q.device)
    sel.scatter_(-1, idx, torch.isfinite(vals))
    has = sel.any(-1)
    tok = sel.repeat_interleave(L, dim=-1)
    eye = torch.eye(T, dtype=torch.bool, device=q.device)
    tok = tok | (eye & ~has[..., None])
    tok = tok[:, :, None].expand(B, Hkv, g, T, T).reshape(B, Hkv * g, T, T)
    o = F.scaled_dot_product_attention(
        q, k.repeat_interleave(g, 1), v.repeat_interleave(g, 1), attn_mask=tok)
    return o * has[..., None].repeat_interleave(g, 1).to(o.dtype)


def timed(fn, dev, reps):
    """Median seconds over reps (after one warmup) and peak cuda GiB."""
    cuda = dev == 'cuda'
    ts = []
    try:
        for i in range(reps + 1):
            if cuda:
                torch.cuda.synchronize()
                torch.cuda.reset_peak_memory_stats()
            t0 = time.perf_counter()
            fn()
            if cuda:
                torch.cuda.synchronize()
            if i:
                ts.append(time.perf_counter() - t0)
    except torch.OutOfMemoryError:
        return None, None
    mem = torch.cuda.max_memory_allocated() / 2**30 if cuda else None
    return sorted(ts)[len(ts) // 2], mem


def fmt(t, mem, unit=1.0):
    if t is None:
        return 'OOM'
    return f'{t * unit:8.2f}' + ('' if mem is None else f' ({mem:.2f}G)')


def bench_branch(size, B, dev, reps, chunk_list):
    c, T, L = SIZES[size], 1024, 32
    H, Hkv = c['n_heads'], c['n_kv_heads']
    D = c['d_model'] // H
    torch.manual_seed(0)
    q, k, v = (torch.randn(B, h, T, D, device=dev, requires_grad=True)
               for h in (H, Hkv, Hkv))
    t = torch.arange(T, device=dev)
    avail = (torch.arange(T // L, device=dev) + 1) * L - 1 <= t[:, None]
    s = torch.randn(B, Hkv, T, T // L, device=dev).masked_fill(~avail, -math.inf)
    vals, idx = s.topk(16, dim=-1)

    old = lambda: dense_sel(q, k, v, idx, vals, L, H // Hkv)
    with torch.no_grad():
        ref = old()
        diff = (ref - sel_gather(q, k, v, idx, vals, L)).abs().max().item()
        del ref
    assert diff <= 1e-5, diff
    variants = [('dense', old)] + [
        (f'gather c{n}', lambda n=n: sel_gather(q, k, v, idx, vals, L, n))
        for n in chunk_list]
    for name, fn in variants:
        def fwd():
            with torch.no_grad():
                fn()

        def fb():
            torch.autograd.grad(fn().sum(), (q, k, v))

        print(f'{size} B={B} {name:12s} fwd {fmt(*timed(fwd, dev, reps), 1e3)} ms'
              f'   fwd+bwd {fmt(*timed(fb, dev, reps), 1e3)} ms', flush=True)


def bench_step(size, dev, reps, micro_bs_list):
    old_fwd = attention.NSACobsAttention.forward
    new_fwd = gather_forward()
    torch.manual_seed(0)
    model = COBSLM(Config(ctx=1024, **SIZES[size])).to(dev)
    opt = torch.optim.AdamW(model.parameters(), lr=1e-5)
    data = torch.randint(0, 256, (16, 1025), device=dev)

    # optimizer part of a step, timed once on real gradients
    model(data[:1, :-1], data[:1, 1:])[1].backward()

    def update():
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()

    t_opt = timed(update, dev, reps)[0]
    opt.zero_grad(set_to_none=True)
    print(f'{size} clip+AdamW {t_opt:.3f} s', flush=True)

    # gather must give the same loss and grads in the whole model
    ref = None
    for fwd in (old_fwd, new_fwd):
        attention.NSACobsAttention.forward = fwd
        loss = model(data[:1, :-1], data[:1, 1:])[1]
        loss.backward()
        g = torch.cat([p.grad.flatten() for p in model.parameters()]).cpu()
        opt.zero_grad(set_to_none=True)
        if ref is None:
            ref = (loss.item(), g)
        else:
            print(f'{size} whole model: loss diff {abs(loss.item() - ref[0]):.1e}, '
                  f'max grad diff {(g - ref[1]).abs().max().item():.1e}', flush=True)
    del ref, g, loss

    for ckpt in (True, False):
        for mb in micro_bs_list:
            for name, fwd in (('dense', old_fwd), ('gather', new_fwd)):
                attention.NSACobsAttention.forward = fwd
                model.c.grad_ckpt = ckpt
                x, y = data[:mb, :-1], data[:mb, 1:]

                def micro():
                    opt.zero_grad(set_to_none=True)
                    model(x, y)[1].backward()

                if dev == 'cuda':
                    opt.zero_grad(set_to_none=True)
                    torch.cuda.empty_cache()
                t, mem = timed(micro, dev, reps)
                opt.zero_grad(set_to_none=True)
                step = None if t is None else t * (16 // mb) + t_opt
                print(f'{size} grad_ckpt={int(ckpt)} micro_bs={mb} {name:6s} '
                      f'micro {fmt(t, mem)} s   step(16 seqs) '
                      f'{fmt(step, None)} s', flush=True)
    attention.NSACobsAttention.forward = old_fwd


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--devices', nargs='+',
                   default=['cpu'] + (['cuda'] if torch.cuda.is_available() else []))
    p.add_argument('--sizes', nargs='+', default=['20m', '30m'])
    p.add_argument('--micro_bs', nargs='+', type=int, default=[1, 2, 4])
    p.add_argument('--chunks', nargs='+', type=int, default=[64, 128, 256])
    p.add_argument('--reps', type=int, default=3)
    p.add_argument('--only', choices=['branch', 'step'])
    a = p.parse_args()
    for dev in a.devices:
        extra = (torch.cuda.get_device_name(0) if dev == 'cuda'
                 else f'{torch.get_num_threads()} threads')
        print(f'== {dev}: {extra}, torch {torch.__version__}, ctx 1024', flush=True)
        for size in a.sizes:
            if a.only != 'step':
                for B in a.micro_bs:
                    bench_branch(size, B, dev, a.reps, a.chunks)
            if a.only != 'branch':
                bench_step(size, dev, a.reps, a.micro_bs)


if __name__ == '__main__':
    main()
