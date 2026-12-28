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


def format_report(step, rep):
    """One compact log line."""
    gm = [sum(r['gates'][i] for r in rep) / len(rep) for i in range(3)]
    s = f'selector step {step} gates cmp/sel/win {gm[0]:.2f}/{gm[1]:.2f}/{gm[2]:.2f}'
    rr = [r for r in rep if 'cobs' in r]
    if rr:
        avg = lambda key: sum(r[key] for r in rr) / len(rr)
        s += (f' | top-k mass vs oracle: cobs {avg("cobs"):.3f} '
              f'mean-only {avg("mean"):.3f} (oracle mass {avg("oracle_mass"):.3f})'
              f' | cobs/layer ' + ' '.join(f'{r["cobs"]:.2f}' for r in rr))
    return s
