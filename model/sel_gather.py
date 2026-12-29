"""Selection branch that gathers only the chosen blocks' keys and values.

Same maths as the dense TxT boolean mask in attention.py, but each query
attends to top_k * L keys instead of T. Plain PyTorch.

Gathered keys/values are large (B*Hkv*T*top_k*L*D each), so queries go in
chunks and each chunk is checkpointed: autograd keeps q, k, v and the block
indices, not the gathered copies, which are rebuilt in backward.
"""
import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint


def _chunk(q, kf, vf, flat, ok, L):
    """q (N,C,G,D); kf, vf (rows,L*D); flat, ok (N,C,kk). -> (N,C,G,D)"""
    N, C, G, D = q.shape
    M = flat.shape[-1] * L
    ix = flat.reshape(-1)
    kg = kf.index_select(0, ix).view(N * C, 1, M, D)
    vg = vf.index_select(0, ix).view(N * C, 1, M, D)
    has = ok.any(-1, keepdim=True)
    # rows with nothing selected attend to everything, then get zeroed
    mask = (ok | ~has).repeat_interleave(L, dim=-1).view(N * C, 1, 1, M)
    qc = q.reshape(N * C, 1, G, D)
    if G == 1:
        # one query row makes backward an outer-product bmm, which fails to
        # compile on the lab (see attention.py); use two identical rows
        qc = qc.expand(-1, -1, 2, -1)
    o = F.scaled_dot_product_attention(qc, kg, vg, attn_mask=mask)
    return o[:, :, :G].reshape(N, C, G, D) * has[..., None].to(o.dtype)


def sel_gather(q, k, v, idx, vals, block, chunk=128):
    """q (B,H,T,D), k and v (B,Hkv,T,D): unscaled NoPE projections.
    idx, vals (B,Hkv,T,kk): top-k of the block scores; -inf marks a block the
    query may not see. Returns o_sel (B,H,T,D), zero where nothing is visible.
    """
    B, H, T, D = q.shape
    Hkv, L = k.shape[1], block
    G, N = H // Hkv, B * Hkv
    nb = T // L
    kf = k[:, :, :nb * L].reshape(N * nb, L * D)
    vf = v[:, :, :nb * L].reshape(N * nb, L * D)
    base = torch.arange(N, device=q.device).view(B, Hkv, 1, 1) * nb
    flat = (idx + base).reshape(N, T, -1)
    ok = torch.isfinite(vals).reshape(N, T, -1)
    qg = q.reshape(B, Hkv, G, T, D).permute(0, 1, 3, 2, 4).reshape(N, T, G, D)
    out = []
    for s in range(0, T, chunk):
        args = (qg[:, s:s + chunk], kf, vf, flat[:, s:s + chunk],
                ok[:, s:s + chunk], L)
        if torch.is_grad_enabled():
            out.append(checkpoint(_chunk, *args, use_reentrant=False))
        else:
            out.append(_chunk(*args))
    o = torch.cat(out, dim=1).view(B, Hkv, T, G, D)
    return o.permute(0, 1, 3, 2, 4).reshape(B, H, T, D)
