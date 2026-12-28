"""Selector diagnostics: does COBS pick the blocks that hold attention mass?

For every layer, on real activations, compare three ways of picking top-k
blocks per KV head (group-summed, as in the selection branch):
  cobs:   mean key + rank-r covariance  (what the model uses)
  mean:   mean key only                 (first-order ablation)
  oracle: exact NoPE block mass         (upper bound)
Reported number per selector: captured exact mass / oracle-captured mass,
averaged over queries that have more complete blocks than top_k (otherwise
every block is selected and the ratio is trivially 1).
Also reports the mean sigmoid gate of each branch (cmp, sel, win).
"""
import math
import torch

from .cobs import block_stats, cobs_scores, exact_log_mass


@torch.no_grad()
def layer_stats(attn, h):
    B, T, _ = h.shape
    L, D, Hkv, G = attn.block, attn.d, attn.hkv, attn.g
    gates = torch.sigmoid(attn.gate(h)).view(B, T, 3, attn.h).mean((0, 1, 3))
    nb = T // L
    kk = min(attn.top_k, nb)
    out = {'gates': gates.tolist()}
    if nb <= kk:
        return out
    Tb = nb * L
    dev = h.device
    q = attn.q(h).view(B, T, attn.h, D).transpose(1, 2).float()
    k = attn.k(h).view(B, T, Hkv, D).transpose(1, 2).float()
    qs = q / math.sqrt(D)
    t = torch.arange(T, device=dev)
    avail = ((torch.arange(nb, device=dev) + 1) * L - 1)[None] <= t[:, None]
    # exact block mass over complete blocks, per query head, summed per group
    kr = k[:, :, :Tb].repeat_interleave(G, dim=1)
    lm = exact_log_mass(qs, kr, L).masked_fill(~avail, float('-inf'))
    p = torch.softmax(lm, -1).nan_to_num(0.0)
    p = p.view(B, Hkv, G, T, nb).sum(2)                     # (B,Hkv,T,nb)
    rows = avail.sum(-1) > kk                               # (T,)
    q5 = qs.view(B, Hkv, G, T, D)
    k_bar, xi = block_stats(k[:, :, :Tb], L, attn.rank)
    picks = {
        'cobs': cobs_scores(q5, k_bar, xi, avail),
        'mean': cobs_scores(q5, k_bar, torch.zeros_like(xi[..., :1, :]), avail),
        'oracle': p.masked_fill(~avail, float('-inf')),
    }
    cap = {n: p.gather(-1, s.topk(kk, -1).indices).sum(-1)[..., rows]
           for n, s in picks.items()}
    for n in ('cobs', 'mean'):
        out[n] = (cap[n] / cap['oracle'].clamp_min(1e-9)).mean().item()
    out['oracle_mass'] = (cap['oracle'] / G).mean().item()
    return out


@torch.no_grad()
def selector_report(model, x):
    """Run the model on x (B,T) and return per-layer stats (list of dicts)."""
    was = model.training
    model.eval()
    inputs = []
    hooks = [b.attn.register_forward_pre_hook(
        lambda m, a: inputs.append((m, a[0]))) for b in model.blocks]
    try:
        model(x)
    finally:
        for hk in hooks:
            hk.remove()
        model.train(was)
    return [layer_stats(m, h) for m, h in inputs]


BRANCHES = ('cmp', 'sel', 'win')


@torch.no_grad()
def branch_ablation(model, eval_fn):
    """Val loss with each branch's gate forced to 0 in every layer.

    Gate means alone are not conclusive (the output projection can rescale a
    branch), so this measures what each branch is actually worth.
    Returns {'full': loss, 'cmp': loss_without_cmp, ...}."""
    attns = [b.attn for b in model.blocks]
    res = {'full': eval_fn()}
    try:
        for i, name in enumerate(BRANCHES):
            sc = [1.0, 1.0, 1.0]
            sc[i] = 0.0
            for a in attns:
                a.branch_scale = tuple(sc)
            res[name] = eval_fn()
    finally:
        for a in attns:
            a.branch_scale = None
    return res


SELECTORS = ('cobs', 'mean', 'oracle')


@torch.no_grad()
def selector_swap(model, eval_fn):
    """Val loss of the trained model with its top-k block picker swapped at
    test time: cobs (as trained), mean (covariance term dropped), oracle
    (exact NoPE block mass). Returns {'cobs': loss, 'mean': ..., 'oracle': ...}."""
    attns = [b.attn for b in model.blocks]
    res = {}
    try:
        for name in SELECTORS:
            for a in attns:
                a.selector = name
            res[name] = eval_fn()
    finally:
        for a in attns:
            a.selector = 'cobs'
    return res


def format_swap(step, res):
    ln2 = math.log(2)
    return (f'selector-swap step {step} val_bpc cobs {res["cobs"] / ln2:.3f} | '
            f'mean-only {(res["mean"] - res["cobs"]) / ln2:+.3f} '
            f'oracle {(res["oracle"] - res["cobs"]) / ln2:+.3f}')


def choice_fraction(T, block, k):
    """Share of query positions 0..T-1 whose usable block count exceeds k,
    i.e. where the top-k picker actually has to leave blocks out. Block b is
    usable at t once (b+1)*block-1 <= t, so t has (t+1)//block blocks."""
    return sum(1 for t in range(T) if (t + 1) // block > k) / T


@torch.no_grad()
def selector_budget(model, eval_fn, ks=(4, 8)):
    """selector_swap at smaller test-time top-k budgets. With ctx 1024,
    block 32 and top_k 16, over half the positions have <= 16 usable blocks
    and take all of them, so the picker cannot matter there. A tighter k
    shows whether COBS's ranking beats mean-only where choice is forced.
    Returns {k: {'cobs': loss, 'mean': ..., 'oracle': ...}}."""
    attns = [b.attn for b in model.blocks]
    old = [a.top_k for a in attns]
    res = {}
    try:
        for k in ks:
            for a in attns:
                a.top_k = k
            res[k] = selector_swap(model, eval_fn)
    finally:
        for a, k0 in zip(attns, old):
            a.top_k = k0
    return res


def format_budget(step, res, T, block, k_train):
    ln2 = math.log(2)
    s = (f'selector-budget step {step} choice@k{k_train} '
         f'{choice_fraction(T, block, k_train):.2f}')
    for k, r in res.items():
        s += (f' | k={k} (choice {choice_fraction(T, block, k):.2f}) '
              f'val_bpc cobs {r["cobs"] / ln2:.3f} '
              f'mean-only {(r["mean"] - r["cobs"]) / ln2:+.3f} '
              f'oracle {(r["oracle"] - r["cobs"]) / ln2:+.3f}')
    return s


@torch.no_grad()
def selector_paired(model, batches, ks):
    """Paired per-sequence test of the picker at test-time budgets ks.

    selector_budget gives one pooled number per picker; this says whether a
    gap is larger than the sequence-to-sequence noise. For every k and every
    picker, per-token losses on the same `batches` [(x, y), ...]. Only query
    positions with more than k usable blocks are scored (elsewhere every
    picker takes all blocks, so the losses are identical and only dilute).
    For each sequence: d = mean over those positions of loss(picker) -
    loss(cobs), in bits. Returns {k: {'n', 'frac', 'cobs', 'mean': (d_mean,
    se, share of seqs where cobs is better), 'oracle': (...)}}."""
    ln2 = math.log(2)
    attns = [b.attn for b in model.blocks]
    old_k, was_training = [a.top_k for a in attns], model.training
    model.eval()
    res = {}
    try:
        for k in ks:
            for a in attns:
                a.top_k = k
            per = {}
            for name in SELECTORS:
                for a in attns:
                    a.selector = name
                ls = []
                for x, y in batches:
                    lg = model(x)
                    ls.append(torch.nn.functional.cross_entropy(
                        lg.transpose(1, 2), y, reduction='none').float().cpu())
                per[name] = torch.cat(ls) / ln2                  # [N, T] bits
            T, block = per['cobs'].shape[1], attns[0].block
            m = (torch.arange(T) + 1) // block > k
            r = {'n': per['cobs'].shape[0], 'frac': m.float().mean().item()}
            if m.any():
                r['cobs'] = per['cobs'][:, m].mean().item()
                for name in ('mean', 'oracle'):
                    d = (per[name] - per['cobs'])[:, m].mean(1)
                    se = d.std().item() / math.sqrt(len(d)) if len(d) > 1 else float('nan')
                    r[name] = (d.mean().item(), se, (d > 0).float().mean().item())
            res[k] = r
    finally:
        for a, k0 in zip(attns, old_k):
            a.top_k = k0
            a.selector = 'cobs'
        model.train(was_training)
    return res


def format_paired(step, res):
    s = f'selector-paired step {step}'
    for k, r in res.items():
        s += f' | k={k} seqs {r["n"]} choice-pos {r["frac"]:.2f}'
        if 'cobs' not in r:
            s += ' no choice'
            continue
        s += f' bpc cobs {r["cobs"]:.3f}'
        for name, lab in (('mean', 'mean-only'), ('oracle', 'oracle')):
            d, se, w = r[name]
            s += f' {lab} {d:+.4f} se {se:.4f} (cobs better {w:.2f})'
    return s


def format_ablation(step, res):
    ln2 = math.log(2)
    s = f'ablation step {step} val_bpc full {res["full"] / ln2:.3f} |'
    for n in BRANCHES:
        s += f' no-{n} {(res[n] - res["full"]) / ln2:+.3f}'
    return s


def format_report(step, rep):
    """One compact log line."""
    gm = [sum(r['gates'][i] for r in rep) / len(rep) for i in range(3)]
    s = f'selector step {step} gates cmp/sel/win {gm[0]:.2f}/{gm[1]:.2f}/{gm[2]:.2f}'
    s += ' | sel gate/layer ' + ' '.join(f'{r["gates"][1]:.2f}' for r in rep)
    rr = [r for r in rep if 'cobs' in r]
    if rr:
        avg = lambda key: sum(r[key] for r in rr) / len(rr)
        s += (f' | top-k mass vs oracle: cobs {avg("cobs"):.3f} '
              f'mean-only {avg("mean"):.3f} (oracle mass {avg("oracle_mass"):.3f})'
              f' | cobs/layer ' + ' '.join(f'{r["cobs"]:.2f}' for r in rr))
    return s
