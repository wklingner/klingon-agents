"""NSA attention with three gated branches and the COBS selector.

  compression: attend to mean-pooled block keys/values      (NoPE)
  selection:   COBS picks top-k blocks, full attention on them (NoPE)
  window:      causal sliding window over recent tokens      (RoPE)

The q/k/v projections are shared. Compression and selection use the raw
(NoPE) q/k; the window branch applies RoPE to the same q/k. A sigmoid gate
per head and branch mixes the outputs, as in NSA.
Pure PyTorch (SDPA + boolean masks), so it runs on CPU and on fp32 GPUs.
"""
import math
import torch
import torch.nn as nn
import torch.nn.functional as F

from .cobs import block_stats, cobs_scores, oracle_scores


def rope_cache(T, D, base, device):
    inv = 1.0 / (base ** (torch.arange(0, D, 2, device=device).float() / D))
    f = torch.outer(torch.arange(T, device=device).float(), inv)
    return f.cos(), f.sin()                                # (T, D/2)


def apply_rope(x, cos, sin):
    x1, x2 = x[..., 0::2], x[..., 1::2]
    out = torch.stack((x1 * cos - x2 * sin, x1 * sin + x2 * cos), dim=-1)
    return out.flatten(-2)


class NSACobsAttention(nn.Module):
    def __init__(self, d_model, n_heads, n_kv_heads, block=32, top_k=16,
                 window=256, rank=4, rope_base=10000.0):
        super().__init__()
        assert d_model % n_heads == 0 and n_heads % n_kv_heads == 0
        self.h, self.hkv = n_heads, n_kv_heads
        self.g = n_heads // n_kv_heads
        self.d = d_model // n_heads
        self.block, self.top_k, self.window = block, top_k, window
        self.rank, self.rope_base = rank, rope_base
        self.q = nn.Linear(d_model, n_heads * self.d, bias=False)
        self.k = nn.Linear(d_model, n_kv_heads * self.d, bias=False)
        self.v = nn.Linear(d_model, n_kv_heads * self.d, bias=False)
        self.o = nn.Linear(n_heads * self.d, d_model, bias=False)
        self.gate = nn.Linear(d_model, 3 * n_heads)
        nn.init.zeros_(self.gate.weight)
        nn.init.constant_(self.gate.bias, 1.0)   # all branches open at start
        # diagnostics only: (cmp, sel, win) multipliers on the gates; None = off
        self.branch_scale = None
        # diagnostics only: 'cobs' (normal), 'mean' (drop covariance term) or
        # 'oracle' (exact block mass) for the selection branch's top-k
        self.selector = 'cobs'

    def _rep(self, x):                         # (B,Hkv,T,D) -> (B,H,T,D)
        return x.repeat_interleave(self.g, dim=1)

    def forward(self, x, return_aux=False):
        B, T, _ = x.shape
        dev = x.device
        L, D = self.block, self.d
        q = self.q(x).view(B, T, self.h, D).transpose(1, 2)      # (B,H,T,D)
        k = self.k(x).view(B, T, self.hkv, D).transpose(1, 2)    # (B,Hkv,T,D)
        v = self.v(x).view(B, T, self.hkv, D).transpose(1, 2)
        scale = 1.0 / math.sqrt(D)
        t_idx = torch.arange(T, device=dev)

        # ---- window branch (RoPE) ----
        cos, sin = rope_cache(T, D, self.rope_base, dev)
        qr, kr = apply_rope(q, cos, sin), apply_rope(k, cos, sin)
        diff = t_idx[:, None] - t_idx[None, :]
        win_mask = (diff >= 0) & (diff < self.window)
        o_win = F.scaled_dot_product_attention(
            qr, self._rep(kr), self._rep(v), attn_mask=win_mask)

        nb = T // L
        aux = {}
        if nb == 0:
            o_cmp = torch.zeros_like(o_win)
            o_sel = torch.zeros_like(o_win)
        else:
            Tb = nb * L
            # block b is usable by query t once all its keys are <= t
            avail = ((torch.arange(nb, device=dev) + 1) * L - 1)[None, :] \
                <= t_idx[:, None]                                # (T,nb)

            # ---- compression branch (NoPE, mean-pooled, differentiable) ----
            k_cmp = k[:, :, :Tb].reshape(B, self.hkv, nb, L, D).mean(3)
            v_cmp = v[:, :, :Tb].reshape(B, self.hkv, nb, L, D).mean(3)
            kc, vc = self._rep(k_cmp), self._rep(v_cmp)
            if nb == 1:
                # one block: a matmul over nb (forward pc @ v, and the
                # backward of q @ k^T) would be an outer product, which
                # newer torch sends to a Triton kernel that fails to build
                # on the lab. Broadcasting is the same maths.
                lc = (q * kc).sum(-1, keepdim=True) * scale        # (B,H,T,1)
            else:
                lc = (q @ kc.transpose(-1, -2)) * scale            # (B,H,T,nb)
            lc = lc.masked_fill(~avail, float('-inf'))
            pc = torch.softmax(lc, dim=-1).nan_to_num(0.0)
            o_cmp = pc * vc if nb == 1 else pc @ vc

            # ---- selection branch (NoPE, COBS top-k) ----
            qs = (q * scale).view(B, self.hkv, self.g, T, D)
            if self.selector == 'oracle':                       # diagnostics only
                s = oracle_scores(qs, k[:, :, :Tb], L, avail)
            else:
                k_bar, xi = block_stats(k[:, :, :Tb], L, self.rank)
                if self.selector == 'mean':                     # diagnostics only
                    xi = xi[..., :0, :]
                s = cobs_scores(qs, k_bar, xi, avail)           # (B,Hkv,T,nb)
            kk = min(self.top_k, nb)
            vals, idx = s.topk(kk, dim=-1)
            sel = torch.zeros(B, self.hkv, T, nb, dtype=torch.bool, device=dev)
            sel.scatter_(-1, idx, torch.isfinite(vals))
            has = sel.any(-1)                                   # (B,Hkv,T)
            tok = sel.repeat_interleave(L, dim=-1)              # (B,Hkv,T,Tb)
            if Tb < T:
                tok = F.pad(tok, (0, T - Tb))
            # rows with nothing selected attend to themselves, then get zeroed
            eye = torch.eye(T, dtype=torch.bool, device=dev)
            tok = tok | (eye & ~has[..., None])
            tok = tok[:, :, None].expand(B, self.hkv, self.g, T, T)
            tok = tok.reshape(B, self.h, T, T)
            o_sel = F.scaled_dot_product_attention(
                q, self._rep(k), self._rep(v), attn_mask=tok)
            o_sel = o_sel * self._rep(has[..., None].to(o_sel.dtype))
            if return_aux:
                aux = {'sel': sel, 'scores': s}

        g = torch.sigmoid(self.gate(x)).view(B, T, 3, self.h)
        g = g.permute(2, 0, 3, 1).unsqueeze(-1)                 # (3,B,H,T,1)
        if self.branch_scale is not None:
            g = g * torch.tensor(self.branch_scale, dtype=g.dtype,
                                 device=dev).view(3, 1, 1, 1, 1)
        o = g[0] * o_cmp + g[1] * o_sel + g[2] * o_win
        o = self.o(o.transpose(1, 2).reshape(B, T, self.h * D))
        return (o, aux) if return_aux else o
