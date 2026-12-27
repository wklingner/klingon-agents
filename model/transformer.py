"""Small byte-level decoder with NSA+COBS attention (~20M params default)."""
from dataclasses import dataclass, asdict
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

from .attention import NSACobsAttention


@dataclass
class Config:
    vocab: int = 256          # raw bytes
    d_model: int = 384
    n_layers: int = 12
    n_heads: int = 6          # head dim 64
    n_kv_heads: int = 2       # GQA group of 3
    ffn: int = 1152           # SwiGLU hidden
    ctx: int = 1024
    block: int = 32           # L, keys per block
    top_k: int = 16           # selected blocks (16 * 32 = 512 tokens, as in paper)
    window: int = 256
    rank: int = 4             # COBS covariance rank (<=0: full)
    rope_base: float = 10000.0
    grad_ckpt: bool = False

    def to_dict(self):
        return asdict(self)


class RMSNorm(nn.Module):
    def __init__(self, d, eps=1e-6):
        super().__init__()
        self.w = nn.Parameter(torch.ones(d))
        self.eps = eps

    def forward(self, x):
        return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + self.eps) * self.w


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.n1, self.n2 = RMSNorm(c.d_model), RMSNorm(c.d_model)
        self.attn = NSACobsAttention(c.d_model, c.n_heads, c.n_kv_heads,
                                     c.block, c.top_k, c.window, c.rank,
                                     c.rope_base)
        self.up = nn.Linear(c.d_model, 2 * c.ffn, bias=False)
        self.down = nn.Linear(c.ffn, c.d_model, bias=False)

    def forward(self, x):
        x = x + self.attn(self.n1(x))
        a, b = self.up(self.n2(x)).chunk(2, dim=-1)
        return x + self.down(F.silu(a) * b)


class COBSLM(nn.Module):
    def __init__(self, c: Config):
        super().__init__()
        self.c = c
        self.emb = nn.Embedding(c.vocab, c.d_model)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.n_layers))
        self.norm = RMSNorm(c.d_model)
        self.apply(self._init)
        for n, p in self.named_parameters():   # scaled residual projections
            if n.endswith('attn.o.weight') or n.endswith('down.weight'):
                nn.init.normal_(p, 0.0, 0.02 / (2 * c.n_layers) ** 0.5)

    @staticmethod
    def _init(m):
        if isinstance(m, nn.Embedding):
            nn.init.normal_(m.weight, 0.0, 0.02)
        elif isinstance(m, nn.Linear) and m.bias is None:
            # bias-free projections; the gate (has bias) keeps its own init
            nn.init.normal_(m.weight, 0.0, 0.02)

    def n_params(self):
        return sum(p.numel() for p in self.parameters())

    def forward(self, idx, targets=None):
        x = self.emb(idx)
        for b in self.blocks:
            if self.c.grad_ckpt and self.training:
                x = checkpoint(b, x, use_reentrant=False)
            else:
                x = b(x)
        logits = self.norm(x) @ self.emb.weight.t()   # tied embeddings
        if targets is None:
            return logits
        loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)),
                               targets.reshape(-1))
        return logits, loss

    @torch.no_grad()
    def generate(self, idx, n, temperature=0.8, top_p=0.95):
        for _ in range(n):
            logits = self(idx[:, -self.c.ctx:])[:, -1] / temperature
            probs = torch.softmax(logits, -1)
            sp, si = probs.sort(-1, descending=True)
            cut = sp.cumsum(-1) - sp > top_p
            sp = sp.masked_fill(cut, 0.0)
            nxt = si.gather(-1, torch.multinomial(sp / sp.sum(-1, keepdim=True), 1))
            idx = torch.cat([idx, nxt], 1)
        return idx
