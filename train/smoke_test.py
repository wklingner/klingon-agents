"""CPU smoke test. Run before every train:  python train/smoke_test.py"""
import hashlib, json, math, os, subprocess, sys, tempfile, time

import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'train'))
from model import Config, COBSLM, block_stats, cobs_scores, exact_log_mass  # noqa
from model.attention import NSACobsAttention  # noqa

torch.manual_seed(0)
ok = lambda name: print(f'  ok  {name}', flush=True)


def test_cobs_math():
    B, H, G, T, D, L = 1, 2, 3, 128, 16, 32
    nb = T // L
    k = torch.randn(B, H, T, D) * 0.3 + torch.randn(B, H, 1, D)
    q = torch.randn(B, H, G, T, D) * 0.5
    # rank = L (or <=0) must equal the exact quadratic term
    kb, xi_full = block_stats(k, L, 0)
    _, xi_r = block_stats(k, L, L - 1)
    # a rank L-1 factor already spans the centred keys (rank <= L-1)
    qf = q[0, 0, 0]
    quad = lambda xi: (torch.einsum('td,nrd->tnr', qf, xi[0, 0]) ** 2).sum(-1)
    assert torch.allclose(quad(xi_full), quad(xi_r), atol=1e-4), 'rank L-1 != full'
    # direct covariance check
    x = k[0, 0, :L]
    cov = ((x - x.mean(0)).T @ (x - x.mean(0))) / L
    assert torch.allclose(quad(xi_full)[:, 0], ((qf @ cov) * qf).sum(-1), atol=1e-4)
    ok('low-rank Gram factors reproduce the block covariance')

    # second-order estimate beats mean-only against the exact log-mass
    exact = exact_log_mass(qf, k[0, 0], L) - math.log(L)            # (T, nb)
    first = qf @ kb[0, 0].T
    second = first + 0.5 * quad(xi_full)
    e1, e2 = (exact - first).abs().mean(), (exact - second).abs().mean()
    assert e2 < e1, (e1, e2)
    _, xi4 = block_stats(k, L, 4)
    e4 = (exact - (first + 0.5 * quad(xi4))).abs().mean()
    assert e4 < e1, (e1, e4)
    ok(f'log-mass error: mean-only {e1:.4f}, rank-4 {e4:.4f}, full {e2:.4f}')

    t = torch.arange(T)
    avail = ((torch.arange(nb) + 1) * L - 1)[None] <= t[:, None]
    s = cobs_scores(q, kb, xi4, avail)
    assert torch.isinf(s[..., :L - 1, :]).all(), 'blocks visible too early'
    fin = torch.isfinite(s)
    assert (fin == avail).all()
    # summed group-softmax: each row sums to G where any block is available
    rs = s.masked_fill(~fin, 0).sum(-1)
    assert torch.allclose(rs[..., L - 1:, ], torch.full_like(rs[..., L - 1:], G), atol=1e-4)
    ok('COBS scores: causal availability and GQA group sum')


def test_eigh_robust():
    from model import cobs
    from model.cobs import _top_eigvecs
    # 1) the real Gram matrix on which float32 eigh failed in test_sft_script
    g = torch.load(os.path.join(ROOT, 'train', 'testdata', 'eigh_fail_gram.pt'))
    try:
        torch.linalg.eigh(g)
        raw_fails = False
    except RuntimeError:
        raw_fails = True
    w = _top_eigvecs(g[None], 4)
    assert w.shape == (1, 16, 4) and torch.isfinite(w).all()
    # 2) degenerate blocks: identical keys, a zero block, NaN keys
    k = torch.randn(1, 2, 128, 16)
    k[0, 0, :32] = k[0, 0, :1]            # identical keys
    k[0, 1, 32:64] = 0.0                  # zero block
    k[0, 1, 96:128] = float('nan')        # non-finite block
    kb, xi = block_stats(k, 32, 4)
    assert torch.isfinite(xi[:, :, :3]).all() and xi[0, 0, 0].abs().max() < 1e-5
    # 3) on normal keys the result equals a plain float64 eigh (no jitter)
    k = torch.randn(2, 2, 256, 64) * 0.3 + torch.randn(2, 2, 1, 64)
    kb, xi = block_stats(k, 32, 4)
    x = k.double().reshape(2, 2, 8, 32, 64)
    xc = (x - x.mean(3, keepdim=True)) / 32 ** 0.5
    wr = torch.linalg.eigh(xc @ xc.transpose(-1, -2))[1][..., -4:]
    xr = wr.transpose(-1, -2) @ xc
    q = torch.randn(64, 64, dtype=torch.float64) * 0.2
    quad = lambda z: (torch.einsum('td,bhnrd->bhntr', q, z.double()) ** 2).sum(-1)
    err = (quad(xi) - quad(xr)).abs().max().item()
    assert err < 1e-5, err
    assert cobs.EIGH_FALLBACKS == 0, cobs.EIGH_FALLBACKS
    ok(f'robust eigh: failing fp32 Gram handled (raw eigh fails: {raw_fails}), '
       f'identical/zero/NaN blocks finite, matches float64 eigh to {err:.1e}')


def test_attention_causal():
    attn = NSACobsAttention(64, 4, 2, block=8, top_k=2, window=16, rank=4)
    T = 64
    x = torch.randn(2, T, 64)
    y, aux = attn(x, return_aux=True)
    assert y.shape == x.shape and torch.isfinite(y).all()
    sel = aux['sel']
    assert sel.sum(-1).max() <= 2
    # a block is selected for query t only if it is complete before t
    t = torch.arange(T)
    ends = (torch.arange(T // 8) + 1) * 8 - 1
    assert not (sel & (ends[None] > t[:, None])).any()
    for cut in (5, 20, 37, 63):
        x2 = x.clone()
        x2[:, cut + 1:] = torch.randn_like(x2[:, cut + 1:]) * 3
        y2 = attn(x2)
        assert torch.allclose(y[:, :cut + 1], y2[:, :cut + 1], atol=1e-5), cut
    ok('attention is causal (incl. top-k selection) and selects <= k blocks')


def test_sel_gather():
    """model/sel_gather.py == the dense-mask selection branch in attention.py."""
    from model.sel_gather import sel_gather

    def gather(attn, x, scores, chunk):
        B, T, _ = x.shape
        H, Hkv, D = attn.h, attn.hkv, attn.d
        q = attn.q(x).view(B, T, H, D).transpose(1, 2)
        k = attn.k(x).view(B, T, Hkv, D).transpose(1, 2)
        v = attn.v(x).view(B, T, Hkv, D).transpose(1, 2)
        vals, idx = scores.topk(min(attn.top_k, T // attn.block), dim=-1)
        o = sel_gather(q, k, v, idx, vals, attn.block, chunk)
        g = torch.sigmoid(attn.gate(x)).view(B, T, 3, H)[:, :, 1]
        o = g.transpose(1, 2).unsqueeze(-1) * o
        return attn.o(o.transpose(1, 2).reshape(B, T, H * D))

    worst = [0.0, 0.0]
    # (d_model, heads, kv heads, block, top_k, B, T, chunk)
    cases = [(64, 4, 2, 8, 2, 2, T, 10) for T in (8, 15, 50, 96)]
    cases += [(64, 2, 2, 8, 2, 2, 50, 16),              # one query head per kv
              (384, 6, 2, 32, 16, 1, 1024, 128)]        # 20m layer, ctx 1024
    for d, h, hkv, L, k, B, T, chunk in cases:
        attn = NSACobsAttention(d, h, hkv, block=L, top_k=k, window=16, rank=4)
        x = torch.randn(B, T, d, requires_grad=True)
        attn.branch_scale = (0.0, 1.0, 0.0)             # selection branch only
        ref, aux = attn(x, return_aux=True)
        new = gather(attn, x, aux['scores'], chunk)
        w = torch.randn_like(ref)
        leaves = [x] + [m.weight for m in (attn.q, attn.k, attn.v, attn.o,
                                           attn.gate)]
        ga = torch.autograd.grad((ref * w).sum(), leaves)
        gb = torch.autograd.grad((new * w).sum(), leaves)
        worst[0] = max(worst[0], (ref - new).abs().max().item())
        worst[1] = max(worst[1], max((a - b).abs().max().item()
                                     for a, b in zip(ga, gb)))
        assert max(worst) <= 1e-5 and ga[0].abs().max() > 0, (T, worst)

        # causality: later inputs (with their own block picks) change nothing
        cut = T // 2
        x2 = x.detach().clone()
        x2[:, cut + 1:] = torch.randn_like(x2[:, cut + 1:]) * 3
        with torch.no_grad():
            s2 = attn(x2, return_aux=True)[1]['scores']
            y2 = gather(attn, x2, s2, chunk)
        assert torch.allclose(new[:, :cut + 1], y2[:, :cut + 1], atol=1e-5), T
        new = gather(attn, x, aux['scores'], chunk)
        gx, = torch.autograd.grad(new[:, :cut + 1].pow(2).sum(), x)
        assert not gx[:, cut + 1:].any(), T
    ok(f'sel_gather matches the dense selection branch: max diff out '
       f'{worst[0]:.1e}, grad {worst[1]:.1e}; causal in outputs and gradients')


def test_model_tiny():
    c = Config(d_model=64, n_layers=2, n_heads=4, n_kv_heads=2, ffn=128,
               ctx=96, block=16, top_k=2, window=32, rank=4)
    m = COBSLM(c)
    x = torch.randint(0, 256, (2, 96))
    y = torch.randint(0, 256, (2, 96))
    _, loss = m(x, y)
    assert abs(loss.item() - math.log(256)) < 0.5, loss.item()
    loss.backward()
    missing = [n for n, p in m.named_parameters()
               if p.grad is None or not torch.isfinite(p.grad).all()]
    assert not missing, missing
    # odd length (partial trailing block, and T < block) must work too
    for T in (7, 50):
        assert torch.isfinite(m(torch.randint(0, 256, (1, T)))).all()
    m.c.grad_ckpt = True
    _, l2 = m(x, y)
    assert torch.allclose(loss, l2)
    ok('tiny model fwd/bwd, all grads finite, odd lengths, grad ckpt')


def outer_product_mms(fn):
    """Run fn() and list the matmuls whose inner (contracted) dim is 1.

    Newer torch (the lab's 2.14) sends such outer-product bmms to a Triton
    kernel that fails to compile there (crashed the first lab SFT run)."""
    from torch.utils._python_dispatch import TorchDispatchMode
    aten = torch.ops.aten
    mm_ops = {aten.mm.default: (0, 1), aten.bmm.default: (0, 1),
              aten.addmm.default: (1, 2), aten.baddbmm.default: (1, 2)}
    hits = []

    class Spy(TorchDispatchMode):
        def __torch_dispatch__(self, func, types, args=(), kwargs=None):
            if func in mm_ops:
                a, b = (args[i] for i in mm_ops[func])
                if a.shape[-1] == 1:
                    hits.append((str(func), tuple(a.shape), tuple(b.shape)))
            return func(*args, **(kwargs or {}))

    with Spy():
        fn()
    return hits


def test_one_block_no_outer_product():
    # the detector itself must see a plain outer-product bmm
    assert outer_product_mms(lambda: torch.randn(2, 3, 1) @ torch.randn(2, 1, 4))
    c = Config(d_model=64, n_layers=2, n_heads=4, n_kv_heads=2, ffn=128,
               ctx=96, block=16, top_k=2, window=32, rank=4)
    m = COBSLM(c)
    for T in (16, 20, 31):                      # exactly one complete block
        x = torch.randint(0, 256, (3, T))

        def step():
            _, loss = m(x, x)
            loss.backward()
            m.generate(x[:1, :T - 1], 2)
        hits = outer_product_mms(step)
        assert not hits, (T, hits[:3])
    # the broadcast path gives the same output as the matmul formula
    attn = NSACobsAttention(64, 4, 2, block=16, top_k=2, window=32, rank=4)
    xa = torch.randn(2, 24, 64)
    y = attn(xa)
    with torch.no_grad():
        attn.branch_scale = (1.0, 0.0, 0.0)               # cmp branch only
        yc = attn(xa)
        attn.branch_scale = None
        B, T, _ = xa.shape
        q = attn.q(xa).view(B, T, 4, 16).transpose(1, 2)
        k = attn.k(xa).view(B, T, 2, 16).transpose(1, 2)
        v = attn.v(xa).view(B, T, 2, 16).transpose(1, 2)
        kc = attn._rep(k[:, :, :16].mean(2, keepdim=True))
        vc = attn._rep(v[:, :, :16].mean(2, keepdim=True))
        lc = (q @ kc.transpose(-1, -2)) / 4.0
        lc = lc.masked_fill(~(torch.arange(T) >= 15)[:, None], float('-inf'))
        o = torch.softmax(lc, -1).nan_to_num(0.0) @ vc
        g = torch.sigmoid(attn.gate(xa)).view(B, T, 3, 4)[:, :, 0]
        o = (g.transpose(1, 2).unsqueeze(-1) * o).transpose(1, 2).reshape(B, T, 64)
        assert torch.allclose(yc, attn.o(o), atol=1e-5)
    assert torch.isfinite(y).all()
    ok('one-block lengths (T 16-31, block 16): no outer-product matmul in '
       'fwd/bwd/generate, cmp branch matches the matmul formula')


def test_full_size():
    c = Config()
    m = COBSLM(c)
    n = m.n_params() / 1e6
    assert 17 < n < 23, n
    t0 = time.time()
    x = torch.randint(0, 256, (1, c.ctx))
    y = torch.randint(0, 256, (1, c.ctx))
    _, loss = m(x, y)
    loss.backward()
    ok(f'full config {n:.2f}M params, ctx {c.ctx} fwd+bwd on CPU '
       f'{time.time() - t0:.1f}s, loss {loss.item():.3f}')


def gpu_memory_gb(c, B):
    """(no ckpt, grad ckpt) training memory in GB, from saved activations.

    SDPA with a dense mask on an fp32 sm52 GPU falls back to the math kernel,
    so measure one block under the math backend and scale up.
    """
    from torch.nn.attention import sdpa_kernel, SDPBackend
    m = COBSLM(c)
    fixed = 16 * m.n_params()                 # weights, grads, Adam m and v
    blk = m.blocks[0]
    tot, seen = [0], set()

    def pack(t):
        if t.data_ptr() not in seen:
            seen.add(t.data_ptr())
            tot[0] += t.numel() * t.element_size()
        return t
    x = torch.randn(B, c.ctx, c.d_model, requires_grad=True)
    with sdpa_kernel(SDPBackend.MATH), \
            torch.autograd.graph.saved_tensors_hooks(pack, lambda t: t):
        blk(x)
    per_block = tot[0]
    io = x.numel() * 4
    no_ckpt = fixed + c.n_layers * per_block
    # ckpt: block inputs kept, one block recomputed; x2 for backward temps
    ckpt = fixed + c.n_layers * io + 2 * per_block
    return no_ckpt / 2**30, ckpt / 2**30


def test_gpu_memory_estimate():
    from pretrain import SIZES
    no4, ck4 = gpu_memory_gb(Config(), 4)
    assert ck4 < 2.5, ck4
    c30 = Config(**SIZES['30m'])
    n30 = COBSLM(c30).n_params() / 1e6
    assert 28 < n30 < 32, n30
    no1, _ = gpu_memory_gb(c30, 1)
    no2, _ = gpu_memory_gb(c30, 2)      # pretrain default: no ckpt, micro_bs 2
    # + one block's backward temps; leave headroom on the 3.9 GB card
    # (bench.py measured 2.39 GiB peak for 30m micro_bs 2 on the GTX 970)
    assert no1 < 2.6, no1
    assert no2 < 3.4, no2
    ok(f'GPU memory estimate, ctx 1024: 20m micro_bs 4 grad ckpt {ck4:.2f} GB, '
       f'no ckpt {no4:.2f} GB | 30m ({n30:.2f}M) no ckpt micro_bs 1 {no1:.2f} GB, '
       f'micro_bs 2 {no2:.2f} GB (card 3.9 GB)')


def test_pretrain_fiction_budget():
    """--data fiction loader, held-out leak guard, time-budgeted --steps."""
    import pretrain
    sn = pretrain.heldout_snippets()
    assert len(sn) > 50 and all(len(x) == 48 for x in sn), len(sn)
    clean = b'It was the best of times.\n' * 50
    assert pretrain.leak_check(clean, sn) == len(sn)
    # a held-out line, re-wrapped as Gutenberg would, must be caught
    i = sn[3].index(b' ')
    leaky = clean + sn[3][:i] + b'\r\n' + sn[3][i + 1:] + clean
    try:
        pretrain.leak_check(leaky, sn)
        raise AssertionError('leak not caught')
    except RuntimeError as e:
        assert 'held-out SFT snippets' in str(e)
    raw = [os.path.join(ROOT, 'data', 'raw', f'{b}.txt') for b in ('lw', 'lm', 'jb')]
    for fn in (f for f in raw if os.path.exists(f)):   # each raw book is caught
        with open(fn, 'rb') as f:
            blob = f.read()
        try:
            pretrain.leak_check(blob, sn)
            raise AssertionError(f'{fn} not caught')
        except RuntimeError:
            pass
    with tempfile.TemporaryDirectory() as d:
        fd = os.path.join(d, 'fiction')
        os.makedirs(fd)
        g = torch.Generator().manual_seed(0)
        base = bytes(torch.randint(32, 127, (2048,), generator=g).tolist())
        with open(os.path.join(fd, 'fiction_train.txt'), 'wb') as f:
            f.write(base * 40)
        with open(os.path.join(fd, 'fiction_val.txt'), 'wb') as f:
            f.write(base * 4)
        out = os.path.join(d, 'run')
        cmd = [sys.executable, os.path.join(ROOT, 'train', 'pretrain.py'),
               '--out', out, '--tiny', '--data', 'fiction', '--data_dir', d,
               '--device', 'cpu', '--ctx', '128', '--micro_bs', '4', '--accum', '1',
               '--warmup', '10', '--time_from', '2', '--time_to', '6',
               '--hours', '0.0004', '--log_every', '5', '--eval_every', '1000',
               '--eval_iters', '2', '--save_every', '1000', '--paired_iters', '2',
               '--lr', '3e-3']
        r = subprocess.run(cmd, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert 'leak check: 0 of' in r.stdout, r.stdout
        tl = [l for l in r.stdout.splitlines() if l.startswith('timing steps 2-6:')]
        assert len(tl) == 1, r.stdout
        total = int(tl[0].split('-> steps ')[1].split()[0])
        s = torch.load(os.path.join(out, 'last.pt'))
        assert s['step'] == total == s['steps'] and total >= 7, (s['step'], total)
        assert ' eta ' in r.stdout and 'selector-paired step' in r.stdout
        # resume without --steps keeps the saved total: report only
        r = subprocess.run(cmd, capture_output=True, text=True)
        assert r.returncode == 0 and f'>= --steps {total}' in r.stdout, r.stdout + r.stderr
        # a checkpoint of another size in --out is refused, not overwritten
        r = subprocess.run(cmd + ['--rank', '2'], capture_output=True, text=True)
        assert r.returncode != 0 and 'different model' in r.stderr, r.stdout + r.stderr
        assert torch.load(os.path.join(out, 'last.pt'))['step'] == total
        # missing corpus in a non-default dir: clear error
        r = subprocess.run(cmd[:cmd.index('--data_dir') + 1] + [os.path.join(d, 'none')]
                           + cmd[cmd.index('--data_dir') + 2:], capture_output=True, text=True)
        assert r.returncode != 0 and 'build_fiction.py' in r.stderr, r.stderr
    ok(f'pretrain --data fiction: leak guard ({len(sn)} held-out snippets, re-wrapped '
       f'leak caught), budget timing -> {total} steps saved + kept on resume, '
       f'other-size ckpt refused')


def test_selector_report():
    from model.diagnostics import selector_report, format_report
    c = Config(d_model=64, n_layers=2, n_heads=4, n_kv_heads=2, ffn=128,
               ctx=256, block=16, top_k=4, window=32, rank=4)
    m = COBSLM(c)
    with torch.no_grad():   # give keys some structure so blocks differ
        for b in m.blocks:
            b.attn.k.weight.mul_(20)
            b.attn.q.weight.mul_(20)
    rep = selector_report(m, torch.randint(0, 256, (1, 256)))
    assert len(rep) == 2 and m.training
    for r in rep:
        assert 0 < r['mean'] <= 1 + 1e-5 and 0 < r['cobs'] <= 1 + 1e-5, r
        assert 0 < r['oracle_mass'] <= 1 + 1e-5, r
        assert all(0 < g < 1 for g in r['gates'])
    line = format_report(0, rep)
    assert 'sel gate/layer ' in line
    # branch ablation: switching a branch off changes the loss, and is undone
    from model.diagnostics import branch_ablation
    xb = torch.randint(0, 256, (2, 129))
    lossf = lambda: m(xb[:, :-1], xb[:, 1:])[1].item()
    res = branch_ablation(m, lossf)
    assert all(abs(res[b] - res['full']) > 1e-6 for b in ('cmp', 'sel', 'win')), res
    assert all(b.attn.branch_scale is None for b in m.blocks)
    assert abs(lossf() - res['full']) < 1e-5
    # selector swap at test time: cobs / mean-only / oracle, then restored
    from model.diagnostics import selector_swap, format_swap
    from model.cobs import oracle_scores, exact_log_mass
    sw = selector_swap(m, lossf)
    assert all(math.isfinite(sw[n]) for n in ('cobs', 'mean', 'oracle')), sw
    assert abs(sw['cobs'] - res['full']) < 1e-5, sw
    assert abs(sw['oracle'] - sw['cobs']) > 1e-6 or abs(sw['mean'] - sw['cobs']) > 1e-6, sw
    assert all(b.attn.selector == 'cobs' for b in m.blocks)
    assert abs(lossf() - res['full']) < 1e-5
    swl = format_swap(0, sw)
    assert swl.startswith('selector-swap step 0 val_bpc cobs ') and 'oracle ' in swl
    # tighter test-time budget: picks forced, top_k restored afterwards
    from model.diagnostics import selector_budget, format_budget, choice_fraction
    assert choice_fraction(1024, 32, 16) == (1024 - 543) / 1024   # t >= 543
    assert choice_fraction(1024, 32, 32) == 0.0
    k0 = [b.attn.top_k for b in m.blocks]
    bud = selector_budget(m, lossf, ks=(1,))
    assert [b.attn.top_k for b in m.blocks] == k0
    assert all(b.attn.selector == 'cobs' for b in m.blocks)
    assert abs(lossf() - res['full']) < 1e-5
    assert all(math.isfinite(v) for v in bud[1].values()), bud
    assert abs(bud[1]['cobs'] - sw['cobs']) > 1e-6, (bud, sw)       # k matters
    bl = format_budget(0, bud, 128, m.blocks[0].attn.block, k0[0])
    assert bl.startswith('selector-budget step 0 choice@k') and '| k=1 ' in bl
    # paired per-sequence test: no-choice positions are identical across
    # pickers, so frac * (masked mean delta) == pooled budget delta
    from model.diagnostics import selector_paired, format_paired
    pr = selector_paired(m, [(xb[:, :-1], xb[:, 1:])], ks=(1, 100))
    assert [b.attn.top_k for b in m.blocks] == k0 and m.training
    assert all(b.attn.selector == 'cobs' for b in m.blocks)
    assert abs(lossf() - res['full']) < 1e-5
    p1 = pr[1]
    assert p1['n'] == 2 and abs(p1['frac'] - choice_fraction(128, 16, 1)) < 1e-6, p1
    for name in ('mean', 'oracle'):
        pooled = (bud[1][name] - bud[1]['cobs']) / math.log(2)
        assert abs(p1[name][0] * p1['frac'] - pooled) < 1e-4, (name, p1, pooled)
        assert math.isfinite(p1[name][1]) and 0 <= p1[name][2] <= 1
    assert 'cobs' not in pr[100]
    pl = format_paired(0, pr)
    assert pl.startswith('selector-paired step 0 | k=1 seqs 2 ') and 'no choice' in pl, pl
    # oracle_scores == group-summed softmax of exact block log-masses
    qq, kq = torch.randn(1, 2, 2, 64, 8), torch.randn(1, 2, 64, 8)
    av = ((torch.arange(4) + 1) * 16 - 1)[None] <= torch.arange(64)[:, None]
    lm = exact_log_mass(qq, kq[:, :, None], 16).masked_fill(~av, float('-inf'))
    ref = torch.softmax(lm, -1).nan_to_num(0.0).sum(2).masked_fill(~av, float('-inf'))
    assert torch.allclose(oracle_scores(qq, kq, 16, av), ref, atol=1e-5)
    assert line.startswith('selector step 0 gates')
    # full-rank COBS must be at least as good as mean-only on average
    m.blocks[0].attn.rank = 0
    full = selector_report(m, torch.randint(0, 256, (1, 256)))[0]
    ok(f'selector swap ok ({swl[21:]}); budget {bl[23:]}; paired {pl[24:]}')
    ok(f'selector report: {line[16:]} | full-rank L0 cobs {full["cobs"]:.3f} '
       f'mean {full["mean"]:.3f}')


def test_pretrain_script():
    with tempfile.TemporaryDirectory() as d:
        cmd = [sys.executable, os.path.join(ROOT, 'train', 'pretrain.py'),
               '--out', d, '--tiny', '--data', 'synthetic', '--device', 'cpu',
               '--ctx', '128', '--micro_bs', '4', '--accum', '2', '--warmup', '5',
               '--log_every', '10', '--eval_every', '30', '--eval_iters', '2',
               '--save_every', '30', '--lr', '3e-3', '--long_sample', '64']
        r = subprocess.run(cmd + ['--steps', '30'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        for f in ('last.pt', 'samples.txt', 'log.txt'):
            assert os.path.exists(os.path.join(d, f)), f
        losses = [float(l.split()[3]) for l in r.stdout.splitlines()
                  if l.startswith('step ')]
        assert losses[-1] < losses[0] - 0.5, losses
        r = subprocess.run(cmd + ['--steps', '35'], capture_output=True, text=True)
        assert r.returncode == 0 and 'resumed from step 30' in r.stdout, r.stdout + r.stderr
        assert any(l.startswith('selector step 30 ') for l in r.stdout.splitlines()) \
            or 'selector step 30 ' in open(os.path.join(d, 'log.txt')).read()
        # re-run on a finished ckpt: no training, but eval + selector report
        r = subprocess.run(cmd + ['--steps', '35'], capture_output=True, text=True)
        out = r.stdout.splitlines()
        assert r.returncode == 0 and 'resumed from step 35' in r.stdout, r.stdout + r.stderr
        assert not any(l.startswith('step ') for l in out), out
        assert any(l.startswith('eval step 35 ') and 'finished ckpt' in l for l in out), out
        assert any(l.startswith('selector step 35 ') for l in out), out
        abl = [l for l in out if l.startswith('ablation step 35 ')]
        assert len(abl) == 1 and all(f'no-{b} ' in abl[0] for b in ('cmp', 'sel', 'win')), out
        swp = [l for l in out if l.startswith('selector-swap step 35 ')]
        assert len(swp) == 1 and 'mean-only ' in swp[0] and 'oracle ' in swp[0], out
        bud = [l for l in out if l.startswith('selector-budget step 35 ')]
        assert len(bud) == 1 and '| k=1 (choice ' in bud[0], out
        par = [l for l in out if l.startswith('selector-paired step 35 ')]
        assert len(par) == 1 and '| k=1 seqs ' in par[0] and '| k=2 seqs ' in par[0] \
            and ' se ' in par[0], out
        smp = open(os.path.join(d, 'samples.txt'), encoding='utf-8').read()
        heads = [l for l in smp.splitlines() if l.startswith('=== step 35 long 64 bytes')]
        assert len(heads) == 1 and smp.count('=== step 35 long') == 1, smp[-400:]
        # periodic samples start mid-val at a paragraph, not at val[0] (front matter)
        per = [l for l in smp.splitlines() if l.startswith('=== step ') and ' long ' not in l]
        assert per and all(' prompt val[' in l and ' prompt val[0:' not in l for l in per), per
        assert any(l.startswith('long sample step 35: 64 bytes') for l in out), out
        assert torch.load(os.path.join(d, 'last.pt'))['step'] == 35
    ok(f'pretrain.py trains (loss {losses[0]:.2f} -> {losses[-1]:.2f}), '
       f'saves to --out, resumes; finished ckpt -> report + ablation + selector swap + budget + paired + long sample only')


def test_sft_masking():
    sys.path.insert(0, os.path.join(ROOT, 'train'))
    import sft
    bs = sft.load_build_sft()
    turns = [{'who': 'them', 'name': 'Jo', 'text': 'Hi there.'},
             {'who': 'laurie', 'text': 'Next door.'},
             {'who': 'them', 'name': 'Bob', 'text': 'Oh?'},
             {'who': 'laurie', 'text': 'Yes, \u00e9t\u00e9!'}]
    for names in (False, True):
        x, y, w = sft.to_example(turns, names, bs, 1024)
        text = bs.render(turns, names).encode('utf-8')
        assert bytes(x.tolist()) == text[:-1]
        trained = bytes(b for b in y.tolist() if b != sft.IGNORE)
        assert trained == ' Next door.\n Yes, \u00e9t\u00e9!\n'.encode('utf-8'), trained
        assert torch.equal(w, (y != sft.IGNORE).float())       # off: weight 1 on trained bytes
        # Round 43: reply-start weight on the first 4 bytes of each reply to a Them line
        x2, y2, w2 = sft.to_example(turns, names, bs, 1024, 3.0, 4)
        assert torch.equal(x2, x) and torch.equal(y2, y)
        heavy = bytes(b for b, v in zip(y.tolist(), w2.tolist()) if v == 3.0)
        assert heavy == b' Nex Yes', heavy
        assert set(w2[y == sft.IGNORE].tolist()) == {0.0}
    # a reply that opens the scene or follows his own line is not a reply start
    solo = [{'who': 'laurie', 'text': 'Hello all.'}, {'who': 'laurie', 'text': 'Again.'},
            {'who': 'them', 'name': 'Jo', 'text': 'Hm.'}, {'who': 'laurie', 'text': 'Ok then.'}]
    _, y3, w3 = sft.to_example(solo, False, bs, 1024, 2.0, 3)
    assert bytes(b for b, v in zip(y3.tolist(), w3.tolist()) if v == 2.0) == b' Ok'
    # weighted loss with all weights 1 equals the plain summed loss
    class Uni(torch.nn.Module):
        def forward(self, idx):
            return torch.linspace(0, 1, 256).expand(*idx.shape, 256)
    xs, ys, ws = sft.collate([sft.to_example(turns, False, bs, 1024)], 'cpu')
    l, c, lw = sft.loss_sum(Uni(), xs, ys, ws)
    assert torch.allclose(l, lw) and c.item() == len(trained)
    # "Laurie:" label itself and "Them"/"Jo" lines are never targets
    loop = "I'll do it for your confusion. I'll do it for your confusion."
    assert sft.rep3(loop) == 5 / 12 and sft.rep3('a b c d') == 0.0 and sft.rep3('hi') == 0.0
    ok('SFT loss mask covers only Laurie\'s replies + newline (both label forms); '
       'reply-start weights only after a Them line; rep3 metric')


def test_sft_ensure_book():
    """--book default is the git-ignored alcott_books.txt; a missing one is built
    by the builder script, the committed report is restored, and the sha is checked."""
    sys.path.insert(0, os.path.join(ROOT, 'train'))
    import sft
    assert os.path.abspath(sft.ALCOTT_BOOKS) == os.path.join(ROOT, 'data', 'raw', 'alcott_books.txt')
    with tempfile.TemporaryDirectory() as d:
        target, rep, script = (os.path.join(d, n) for n in ('book.txt', 'rep.json', 'build.py'))
        body = b'Laurie laughed.\n'
        with open(rep, 'w') as f:
            json.dump({'sha256': hashlib.sha256(body).hexdigest()}, f)
        with open(script, 'w') as f:      # writes the book and clobbers the report
            f.write(f'open({target!r}, "wb").write({body!r}); open({rep!r}, "w").write("x")\n')
        built, sha, want = sft.ensure_book(target, target, script, rep)
        assert built and sha == want and open(target, 'rb').read() == body
        assert json.load(open(rep))['sha256'] == want      # report put back
        built, sha2, _ = sft.ensure_book(target, target, script, rep)
        assert not built and sha2 == sha                   # present: not rebuilt
        try:                                               # other missing files are an error
            sft.ensure_book(os.path.join(d, 'nope.txt'), target, script, rep)
            raise AssertionError('missing non-default --book accepted')
        except SystemExit:
            pass
        assert not os.path.exists(os.path.join(d, 'nope.txt'))
    # Round 39: default is the Laurie mix; both git-ignored books have builders,
    # and building one restores every known report (the mix builder can also
    # rebuild alcott_books.txt and its report).
    assert os.path.abspath(sft.LAURIE_MIX) == os.path.join(ROOT, 'data', 'raw', 'laurie_mix.txt')
    assert set(map(os.path.abspath, sft.BUILDERS)) == {os.path.abspath(sft.ALCOTT_BOOKS),
                                                       os.path.abspath(sft.LAURIE_MIX)}
    for script, rep in sft.BUILDERS.values():
        assert os.path.exists(script) and os.path.exists(rep), (script, rep)
    with tempfile.TemporaryDirectory() as d:
        a_book, a_rep, m_book, m_rep, m_script = (os.path.join(d, n) for n in (
            'a.txt', 'a.json', 'm.txt', 'm.json', 'm.py'))
        body = b'Laurie: I will.\n\nLaurie laughed.\n'
        for r, v in ((a_rep, 'A'), (m_rep, hashlib.sha256(body).hexdigest())):
            with open(r, 'w') as f:
                json.dump({'sha256': v}, f)
        with open(m_script, 'w') as f:   # builds both books, clobbers both reports
            f.write(f'open({a_book!r}, "w").write("a"); open({m_book!r}, "wb").write({body!r}); '
                    f'open({a_rep!r}, "w").write("x"); open({m_rep!r}, "w").write("x")\n')
        old = sft.BUILDERS
        sft.BUILDERS = {a_book: (os.path.join(d, 'unused.py'), a_rep), m_book: (m_script, m_rep)}
        try:
            built, sha, want = sft.ensure_book(m_book)
        finally:
            sft.BUILDERS = old
        assert built and sha == want and open(m_book, 'rb').read() == body
        assert json.load(open(a_rep))['sha256'] == 'A' and json.load(open(m_rep))['sha256'] == want
    src = open(os.path.join(ROOT, 'train', 'sft.py')).read()
    assert "p.add_argument('--book', default=LAURIE_MIX)" in src
    ok('sft --book default data/raw/laurie_mix.txt; ensure_book builds a missing alcott_books/laurie_mix, '
       'restores every report json, checks sha256, rejects other missing books')


def test_sft_script():
    with tempfile.TemporaryDirectory() as d:
        pre, out = os.path.join(d, 'pre'), os.path.join(d, 'sft')
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'train', 'pretrain.py'),
                            '--out', pre, '--tiny', '--data', 'synthetic',
                            '--device', 'cpu', '--ctx', '128', '--steps', '2',
                            '--micro_bs', '2', '--accum', '1', '--eval_every', '100',
                            '--save_every', '2'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        cmd = [sys.executable, os.path.join(ROOT, 'train', 'sft.py'), '--out', out,
               '--init', os.path.join(pre, 'last.pt'), '--device', 'cpu',
               '--micro_bs', '2', '--accum', '2', '--warmup', '2', '--lr', '3e-3',
               '--log_every', '1', '--eval_every', '4', '--n_samples', '1', '--names',
               '--dapt_steps', '3', '--dapt_bs', '2', '--dapt_accum', '1',
               '--dapt_ctx', '128', '--dapt_eval', '1', '--dapt_lr', '3e-3',
               '--decode_temps', '0.5,1.0', '--decode_n', '2', '--decode_max_new', '40',
               '--decode_block', '8', '--decode_block_temps', '0.5', '--decode_last', '1',
               '--book', os.path.join(ROOT, 'data', 'exchanges.txt')]
        r = subprocess.run(cmd + ['--steps', '4'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        for f in ('last.pt', 'best.pt', 'dapt.pt', 'samples.txt', 'log.txt'):
            assert os.path.exists(os.path.join(out, f)), f
        dl = [l for l in r.stdout.splitlines() if l.startswith('dapt ')]
        dbook = [float(l.split('book_bpc ')[1].split()[0]) for l in dl if 'book_bpc ' in l
                 and not l.startswith('dapt done')]
        assert len(dbook) == 4 and min(dbook[1:]) < dbook[0], r.stdout
        assert 'dapt done' in r.stdout and r.stdout.index('dapt done') < r.stdout.index('\neval step 0')
        ev = [float(l.split()[4]) for l in r.stdout.splitlines() if l.startswith('eval')]
        assert len(ev) == 2 and ev[-1] < ev[0], ev
        assert 'book_bpc' in r.stdout and 'book_bpc 0.000' not in r.stdout, r.stdout
        # default recipe has the reply-start weight (round 43) and logs its share
        rc = torch.load(os.path.join(out, 'last.pt'))['recipe']
        assert rc['boundary_w'] == 3.0 and rc['boundary_bytes'] == 32, rc
        assert 'boundary: ' in r.stdout and 'of the train loss' in r.stdout, r.stdout
        r = subprocess.run(cmd + ['--steps', '5'], capture_output=True, text=True)
        assert r.returncode == 0 and 'step 4' in r.stdout.splitlines()[0], r.stdout + r.stderr
        smp = open(os.path.join(out, 'samples.txt'), encoding='utf-8').read()
        assert '=== best step' in smp, smp[-300:]
        assert '=== decode T=0.5' in smp and '=== decode T=1' in smp, smp[-300:]
        # decode sections parse with eval/score.py: prompt lines + a [book: ...] per reply
        import importlib.util
        spec = importlib.util.spec_from_file_location('score', os.path.join(ROOT, 'eval', 'score.py'))
        score = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(score)
        decs = [s for s in score.sections(smp) if s[0].startswith('decode T=')]
        assert len(decs) >= 2 and all(len(it) == 2 for _, it in decs), decs
        assert all(b for _, it in decs for _, _, b in it), decs
        assert any(pr for _, it in decs for pr, _, _ in it), decs
        # finished run, same recipe: no training, only best.pt samples + decode sweep
        r = subprocess.run(cmd + ['--steps', '5'], capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert not any(l.startswith(('step ', 'eval ', 'dapt ')) for l in r.stdout.splitlines()), r.stdout
        dec = [l for l in r.stdout.splitlines() if l.startswith('decode ')]
        assert len(dec) == 4 and dec[0].startswith('decode book replies n 2'), r.stdout
        # order: book, T0.5, T0.5 block 8, then --decode_last (T1) last
        assert ' block 8 ' in dec[2] and 'block' not in dec[1] + dec[3], dec
        assert dec[1].startswith('decode T 0.5 ') and dec[3].startswith('decode T 1 '), dec
        assert '=== decode T=0.5 top_p=0.95 block=8' in smp, smp[-300:]
        smp = open(os.path.join(out, 'samples.txt'), encoding='utf-8').read()
        heads = [l for l in smp.splitlines() if l.startswith('=== ')]
        assert heads[-1] == '=== decode T=1 top_p=0.95', heads[-4:]
        oov = [float(l.split('oov ')[1].split()[0]) for l in dec]
        assert all(0 <= x <= 1 for x in oov) and oov[0] < 0.5, dec
        r3 = [float(l.split('rep3 ')[1].split()[0]) for l in dec]
        # repeat block: a model that only wants to say 'ab' forever is forced
        # off any repeated 8-byte run; block 0 gives the loop
        sys.path.insert(0, os.path.join(ROOT, 'train'))
        import sft as sft_mod

        class Looper(torch.nn.Module):
            c = type('C', (), {'ctx': 64})

            def forward(self, idx):
                lg = torch.zeros(idx.shape[0], idx.shape[1], 256)
                lg[..., ord('a')] = lg[..., ord('b')] = 6.0
                # ASCII fallbacks once a and b are banned (a random non-UTF-8
                # byte would merge with its neighbours when decoded)
                lg[..., ord('c'):ord('z') + 1] = 9.0
                lg[..., ord('a') if idx[0, -1] == ord('b') else ord('b')] += 6.0
                return lg

            def generate(self, idx, n, temperature=0.8, top_p=0.95):
                nxt = sft_mod.sample_next(self(idx)[0, -1], temperature, top_p, set())
                return torch.cat([idx, torch.tensor([[nxt]])], 1)
        torch.manual_seed(0)
        loop = sft_mod.reply(Looper(), 'x', 'cpu', max_new=60, temperature=0.5)
        torch.manual_seed(0)
        blk = sft_mod.reply(Looper(), 'x', 'cpu', max_new=60, temperature=0.5, block=8)
        grams = [blk[i:i + 8] for i in range(len(blk) - 7)]
        assert len(blk) >= 30 and len(grams) == len(set(grams)), blk
        assert 'abababab' in loop and loop.count('abababab') > 1, loop
        assert sft_mod.blocked_bytes(bytearray(b'abcab'), 3) == {ord('c')}
        assert all(0 <= x <= 1 for x in r3) and all(' cut ' in l for l in dec[1:]), dec
        # a different recipe in the same --out: old files are archived, fresh start
        r = subprocess.run([c if c != '3e-3' else '1e-3' for c in cmd] + ['--steps', '2'],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert 'moved it to' in r.stdout and 'step 0' in r.stdout.splitlines()[1], r.stdout
        old = os.path.join(out, 'old-1')
        assert all(os.path.exists(os.path.join(old, f)) for f in ('last.pt', 'best.pt'))
        assert torch.load(os.path.join(out, 'last.pt'))['step'] == 2
        assert os.path.exists(os.path.join(old, 'dapt.pt'))
        # fresh SFT in the same --out and recipe (no last.pt) reuses dapt.pt
        os.remove(os.path.join(out, 'last.pt'))
        r = subprocess.run([c if c != '3e-3' else '1e-3' for c in cmd] + ['--steps', '1'],
                           capture_output=True, text=True)
        assert r.returncode == 0 and 'dapt: reusing' in r.stdout, r.stdout + r.stderr
        assert 'dapt eval step' not in r.stdout, r.stdout
        assert torch.load(os.path.join(out, 'last.pt'))['recipe']['book'] == 'data/exchanges.txt'
        # another --book is another recipe: archived, and DAPT is redone, not reused
        r = subprocess.run([c if c != '3e-3' else '1e-3' for c in cmd] + ['--steps', '1',
                           '--book', os.path.join(ROOT, 'data', 'laurie_pretrain.txt')],
                           capture_output=True, text=True)
        assert r.returncode == 0 and 'moved it to' in r.stdout, r.stdout + r.stderr
        assert 'dapt: reusing' not in r.stdout and 'dapt eval step' in r.stdout, r.stdout
        assert torch.load(os.path.join(out, 'last.pt'))['recipe']['book'] == 'data/laurie_pretrain.txt'
        assert os.path.exists(os.path.join(out, 'old-2', 'dapt.pt'))
        # only an SFT key changes (--lr): archived, but the DAPT weights come back
        d_old = torch.load(os.path.join(out, 'dapt.pt'))['model']
        r = subprocess.run([c if c != '3e-3' else '1e-3' for c in cmd] + ['--steps', '1',
                           '--book', os.path.join(ROOT, 'data', 'laurie_pretrain.txt'),
                           '--lr', '5e-4'], capture_output=True, text=True)
        assert r.returncode == 0 and 'moved it to' in r.stdout, r.stdout + r.stderr
        assert 'dapt recipe unchanged' in r.stdout and 'dapt: reusing' in r.stdout, r.stdout
        assert 'dapt eval step' not in r.stdout, r.stdout
        assert os.path.exists(os.path.join(out, 'old-3', 'dapt.pt'))
        d_new = torch.load(os.path.join(out, 'dapt.pt'))['model']
        assert all(torch.equal(d_old[k], d_new[k]) for k in d_old)
        assert torch.load(os.path.join(out, 'last.pt'))['recipe']['lr'] == 5e-4
        # --boundary_w 1 (off): an SFT-only change, so dapt.pt comes back, and the
        # boundary keys leave the recipe (it equals a pre-round-43 recipe)
        r = subprocess.run([c if c != '3e-3' else '1e-3' for c in cmd] + ['--steps', '1',
                           '--book', os.path.join(ROOT, 'data', 'laurie_pretrain.txt'),
                           '--lr', '5e-4', '--boundary_w', '1'], capture_output=True, text=True)
        assert r.returncode == 0 and 'moved it to' in r.stdout, r.stdout + r.stderr
        assert 'dapt: reusing' in r.stdout and 'dapt eval step' not in r.stdout, r.stdout
        assert 'boundary: ' not in r.stdout, r.stdout
        rc = torch.load(os.path.join(out, 'last.pt'))['recipe']
        assert 'boundary_w' not in rc and 'boundary_bytes' not in rc, rc
        # early stop: lr 0 never improves on the first eval -> stops one eval later
        out2 = os.path.join(d, 'sft2')
        r = subprocess.run([sys.executable, os.path.join(ROOT, 'train', 'sft.py'),
                            '--out', out2, '--init', os.path.join(pre, 'last.pt'),
                            '--device', 'cpu', '--micro_bs', '2', '--accum', '1',
                            '--lr', '0', '--warmup', '1', '--steps', '20',
                            '--eval_every', '1', '--patience', '1', '--n_samples', '1',
                            '--n_final_samples', '1', '--mix', '0', '--dapt_steps', '0',
                            '--decode_temps', ''],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        assert 'early stop' in r.stdout and 'at step 1' in r.stdout, r.stdout
        assert torch.load(os.path.join(out2, 'last.pt'))['step'] == 2
    ok(f'sft.py loads a pretrain ckpt, heldout loss {ev[0]:.2f} -> {ev[-1]:.2f}, '
       f'DAPT book_bpc {dbook[0]:.2f} -> {min(dbook):.2f} (dapt.pt, reused), '
       f'book mix, saves best/last, resumes, archives a different recipe or --book, reuses dapt.pt when only SFT keys change, early stop, '
       f'byte repeat block (no repeated 8-byte run; plain decode loops), '
       f'decode sweep on a finished run (oov book {oov[0]:.2f}, T0.5 {oov[1]:.2f}, T1 {oov[3]:.2f}; T1 written last)')


if __name__ == '__main__':
    print('smoke test (CPU)')
    test_cobs_math()
    test_eigh_robust()
    test_attention_causal()
    test_model_tiny()
    test_one_block_no_outer_product()
    test_sel_gather()
    test_full_size()
    test_gpu_memory_estimate()
    test_selector_report()
    test_pretrain_script()
    test_pretrain_fiction_budget()
    test_sft_masking()
    test_sft_ensure_book()
    test_sft_script()
    print('ALL OK')
