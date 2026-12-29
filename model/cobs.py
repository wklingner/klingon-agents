"""COBS block selector (arxiv 2607.09052).

Each block of L keys is summarised by its mean key k_bar and a rank-r factor
of its within-block covariance, xi_i = sqrt(lambda_i) u_i. The log softmax
mass a query q puts on the block is estimated with a second-order cumulant
expansion:

    ln m_b ~= ln L + q.k_bar + 1/2 * sum_i (xi_i . q)^2

(q already carries the 1/sqrt(d) logit scale). Selection is not
differentiable, so all of this runs under no_grad on detached keys.
"""
import torch


@torch.no_grad()
def block_stats(k, block, rank):
    """k: (B, H, T, D) NoPE keys, T a multiple of `block`.

    Returns k_bar (B, H, nb, D) and xi (B, H, nb, r, D).
    rank <= 0 or rank >= block means full covariance: then xi holds the
    centred keys / sqrt(L), which gives the exact quadratic term.
    """
    B, H, T, D = k.shape
    nb = T // block
    x = k.detach().float().reshape(B, H, nb, block, D)
    k_bar = x.mean(dim=3)
    xc = (x - k_bar.unsqueeze(3)) / block ** 0.5          # (B,H,nb,L,D)
    if rank <= 0 or rank >= min(block, D):
        return k_bar, xc
    # Gram trick: eigendecompose the L x L matrix, not the D x D one.
    gram = xc @ xc.transpose(-1, -2)                      # (B,H,nb,L,L)
    w = _top_eigvecs(gram, rank).to(xc.dtype)             # (…,L,r)
    # xi_i = Xc^T w_i equals sqrt(lambda_i) u_i (no division by lambda).
    xi = (w.transpose(-1, -2) @ xc)                       # (B,H,nb,r,D)
    return k_bar, xi


# Counts blocks where even the jittered float64 eigh failed (fallback used).
EIGH_FALLBACKS = 0


def _top_eigvecs(gram, rank):
    """Top-`rank` eigenvectors of PSD Gram matrices (…, L, L), robustly.

    float32 LAPACK/cuSOLVER eigh can fail to converge on (near-)zero or
    highly degenerate Gram matrices, e.g. a block of identical (padding)
    keys. Eigenvectors are scale-invariant, so each matrix is divided by its
    trace, moved to float64, and given a tiny *graded* diagonal jitter
    (1e-9 * i/L) that breaks exact eigenvalue ties without changing any
    eigenvector of a well-separated spectrum. If that still fails, the
    blocks are retried one by one and any block that fails gets the first
    `rank` unit vectors (xi = its first r centred keys); such blocks have no
    usable covariance anyway, and the selection stays valid.
    """
    global EIGH_FALLBACKS
    L = gram.shape[-1]
    g = torch.nan_to_num(gram.double(), nan=0.0, posinf=0.0, neginf=0.0)
    g = 0.5 * (g + g.transpose(-1, -2))
    tr = g.diagonal(dim1=-2, dim2=-1).sum(-1).clamp_min(1e-30)
    g = g / tr[..., None, None]
    jit = 1e-9 * torch.arange(1, L + 1, device=g.device, dtype=g.dtype) / L
    g = g + torch.diag_embed(jit)
    try:
        return torch.linalg.eigh(g)[1][..., -rank:]
    except RuntimeError:
        pass
    flat = g.reshape(-1, L, L)
    out = torch.zeros(flat.shape[0], L, rank, device=g.device, dtype=g.dtype)
    for i in range(flat.shape[0]):
        try:
            out[i] = torch.linalg.eigh(flat[i])[1][:, -rank:]
        except RuntimeError:
            EIGH_FALLBACKS += 1
            out[i] = torch.eye(L, rank, device=g.device, dtype=g.dtype)
    return out.reshape(*g.shape[:-2], L, rank)


@torch.no_grad()
def cobs_scores(q, k_bar, xi, avail):
    """Per-KV-head block scores for top-k.

    q: (B, Hkv, G, T, D) NoPE queries, already scaled by 1/sqrt(D).
    k_bar: (B, Hkv, nb, D), xi: (B, Hkv, nb, r, D).
    avail: (T, nb) bool, True where block b is complete before query t.
    Each query head's estimated log-masses are softmax-normalised over the
    available blocks, then summed over the GQA group.
    Returns (B, Hkv, T, nb) with -inf on unavailable blocks.
    """
    q = q.detach().float()
    lin = torch.einsum('bhgtd,bhnd->bhgtn', q, k_bar)
    proj = torch.einsum('bhgtd,bhnrd->bhgtnr', q, xi)
    log_m = lin + 0.5 * proj.pow(2).sum(-1)
    log_m = log_m.masked_fill(~avail, float('-inf'))
    p = torch.softmax(log_m, dim=-1).nan_to_num(0.0)      # rows w/o blocks
    s = p.sum(dim=2)
    return s.masked_fill(~avail, float('-inf'))


@torch.no_grad()
def oracle_scores(q, k, block, avail):
    """Like cobs_scores, but from the exact NoPE block log-masses.

    q: (B, Hkv, G, T, D) scaled queries, k: (B, Hkv, Tb, D) NoPE keys.
    Diagnostics only (dense T x Tb logits)."""
    q = q.detach().float()
    logits = torch.einsum('bhgtd,bhsd->bhgts', q, k.detach().float())
    *lead, T, Tb = logits.shape
    log_m = torch.logsumexp(logits.reshape(*lead, T, Tb // block, block), -1)
    log_m = log_m.masked_fill(~avail, float('-inf'))
    p = torch.softmax(log_m, dim=-1).nan_to_num(0.0)
    s = p.sum(dim=2)
    return s.masked_fill(~avail, float('-inf'))


@torch.no_grad()
def exact_log_mass(q, k, block):
    """Reference: ln sum_r exp(q.k_r) per block. q (…,T,D), k (…,T',D)."""
    logits = q @ k.transpose(-1, -2)
    *lead, T, Tk = logits.shape
    return torch.logsumexp(logits.reshape(*lead, T, Tk // block, block), -1)
