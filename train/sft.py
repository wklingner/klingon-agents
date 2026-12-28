"""Fine-tune the pretrained NSA+COBS byte LM on Laurie's dialogue.

    python train/sft.py --init runs/r1/last.pt --out runs/sft1 [--names]

Data: data/sft_train.jsonl (train) and data/sft_heldout.jsonl (eval only,
never trained on). Text comes from render() in data/build_sft.py:
"Them: ...\\nLaurie: ...\\n" + a blank line. The loss is on Laurie's text
and the newline that ends it (the bytes after "Laurie:"), nothing else.

Saves last.pt (resumes from it), best.pt (lowest held-out loss),
samples.txt and log.txt into --out. The held-out set picks best.pt, so the
held-out number of best.pt is slightly optimistic; see notes.
"""
import argparse, importlib.util, json, math, os, random, sys, time

os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from model import Config, COBSLM  # noqa: E402

IGNORE = -100        # F.cross_entropy default ignore_index
PROMPT = 'Laurie:'


def load_build_sft():
    spec = importlib.util.spec_from_file_location(
        'build_sft', os.path.join(ROOT, 'data', 'build_sft.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def encode(turns, names, bs_mod):
    """Bytes of render(turns, names) and per-byte 'train on this' flags.

    flag[i] is True when byte i is part of Laurie's reply after "Laurie:"
    (the space, his text and the newline). Checked against render().
    """
    data, flags = bytearray(), []
    for t in turns:
        lab = bs_mod.label(t, names)
        head = (lab + ':').encode('utf-8')
        body = (' ' + t['text'] + '\n').encode('utf-8')
        data += head + body
        flags += [False] * len(head) + [t['who'] == 'laurie'] * len(body)
    data += b'\n'
    flags.append(False)
    assert bytes(data) == bs_mod.render(turns, names).encode('utf-8')
    return bytes(data), flags


def to_example(turns, names, bs_mod, ctx):
    data, flags = encode(turns, names, bs_mod)
    data, flags = data[:ctx + 1], flags[:ctx + 1]
    x = torch.tensor(list(data[:-1]), dtype=torch.long)
    y = torch.tensor(list(data[1:]), dtype=torch.long)
    m = torch.tensor(flags[1:], dtype=torch.bool)   # flag of the target byte
    y[~m] = IGNORE
    return x, y


def collate(exs, device):
    T = max(len(x) for x, _ in exs)
    xs = torch.zeros(len(exs), T, dtype=torch.long)       # pad byte 0 at end
    ys = torch.full((len(exs), T), IGNORE, dtype=torch.long)
    for i, (x, y) in enumerate(exs):
        xs[i, :len(x)], ys[i, :len(y)] = x, y
    return xs.to(device), ys.to(device)


def load_rows(path):
    with open(path, encoding='utf-8') as f:
        return [json.loads(l) for l in f if l.strip()]


def loss_sum(model, xs, ys):
    """Summed loss and count of trained bytes (padding-independent)."""
    logits = model(xs)
    l = torch.nn.functional.cross_entropy(
        logits.reshape(-1, logits.size(-1)), ys.reshape(-1),
        ignore_index=IGNORE, reduction='sum')
    return l, (ys != IGNORE).sum()


@torch.no_grad()
def evaluate(model, exs, bs, device):
    model.eval()
    tot, n = 0.0, 0
    for i in range(0, len(exs), bs):
        l, c = loss_sum(model, *collate(exs[i:i + bs], device))
        tot, n = tot + l.item(), n + c.item()
    model.train()
    return tot / max(n, 1)


@torch.no_grad()
def reply(model, prefix, device, max_new=200):
    """Generate Laurie's next line after prefix + 'Laurie:'; stop at newline."""
    model.eval()
    idx = torch.tensor([list((prefix + PROMPT).encode('utf-8'))],
                       dtype=torch.long, device=device)
    out = bytearray()
    for _ in range(max_new):
        idx = model.generate(idx, 1)
        b = idx[0, -1].item()
        if b == 10:
            break
        out.append(b)
    model.train()
    return out.decode('utf-8', 'replace').strip()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--init', help='pretrained checkpoint (pretrain.py last.pt)')
    p.add_argument('--train', default=os.path.join(ROOT, 'data', 'sft_train.jsonl'))
    p.add_argument('--heldout', default=os.path.join(ROOT, 'data', 'sft_heldout.jsonl'))
    p.add_argument('--names', action='store_true',
                   help='speaker names (Jo, Amy, ...) instead of "Them"')
    p.add_argument('--steps', type=int, default=300)
    p.add_argument('--micro_bs', type=int, default=4)
    p.add_argument('--accum', type=int, default=4)
    p.add_argument('--lr', type=float, default=1e-4)
    p.add_argument('--warmup', type=int, default=20)
    p.add_argument('--wd', type=float, default=0.1)
    p.add_argument('--log_every', type=int, default=10)
    p.add_argument('--eval_every', type=int, default=25)
    p.add_argument('--n_samples', type=int, default=3)
    p.add_argument('--grad_ckpt', action=argparse.BooleanOptionalAction, default=True)
    p.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
    p.add_argument('--seed', type=int, default=0)
    a = p.parse_args()

    os.makedirs(a.out, exist_ok=True)
    torch.manual_seed(a.seed)
    rng = random.Random(a.seed)
    dev = a.device
    last = os.path.join(a.out, 'last.pt')
    src = last if os.path.exists(last) else a.init
    if not src:
        raise SystemExit('need --init (or an existing last.pt in --out)')
    s = torch.load(src, map_location=dev)
    cfg = Config(**s['config'])
    cfg.grad_ckpt = a.grad_ckpt
    model = COBSLM(cfg).to(dev)
    model.load_state_dict(s['model'])

    decay = [q for q in model.parameters() if q.dim() >= 2]
    other = [q for q in model.parameters() if q.dim() < 2]
    opt = torch.optim.AdamW([{'params': decay, 'weight_decay': a.wd},
                             {'params': other, 'weight_decay': 0.0}],
                            lr=a.lr, betas=(0.9, 0.95))
    step, best = 0, float('inf')
    if src == last:          # resume SFT; pretrain optimizer state is not reused
        opt.load_state_dict(s['opt'])
        step, best = s['step'], s.get('best', best)

    bs_mod = load_build_sft()
    train_rows, held_rows = load_rows(a.train), load_rows(a.heldout)
    overlap = {r['id'] for r in train_rows} & {r['id'] for r in held_rows}
    assert not overlap, f'held-out rows in training set: {sorted(overlap)[:5]}'
    train = [to_example(r['turns'], a.names, bs_mod, cfg.ctx) for r in train_rows]
    held = [to_example(r['turns'], a.names, bs_mod, cfg.ctx) for r in held_rows]

    logf = open(os.path.join(a.out, 'log.txt'), 'a')

    def log(msg):
        print(msg, flush=True)
        logf.write(msg + '\n')
        logf.flush()

    log(f'sft init {src} step {step} names {a.names} config {json.dumps(cfg.to_dict())}')
    log(f'train {len(train_rows)} conversations '
        f'{sum((y != IGNORE).sum().item() for _, y in train)} trained bytes; '
        f'heldout {len(held_rows)} conversations '
        f'{sum((y != IGNORE).sum().item() for _, y in held)} bytes')

    def lr_at(i):
        if i < a.warmup:
            return a.lr * (i + 1) / a.warmup
        f = (i - a.warmup) / max(1, a.steps - a.warmup)
        return a.lr * (0.1 + 0.45 * (1 + math.cos(math.pi * min(f, 1.0))))

    def save(path, **extra):
        torch.save({'model': model.state_dict(), 'opt': opt.state_dict(),
                    'step': step, 'best': best, 'config': cfg.to_dict(),
                    'names': a.names, **extra}, path + '.tmp')
        os.replace(path + '.tmp', path)

    def sample():
        with open(os.path.join(a.out, 'samples.txt'), 'a', encoding='utf-8') as f:
            f.write(f'=== step {step}\n')
            for r in held_rows[:a.n_samples]:
                turns = r['turns']
                k = next((i for i, t in enumerate(turns) if t['who'] == 'laurie'), None)
                if k is None:
                    continue
                prefix = bs_mod.render(turns[:k], a.names)[:-1]   # drop blank line
                f.write(prefix + f'{PROMPT} {reply(model, prefix, dev)}\n'
                        f'  [book: {turns[k]["text"]}]\n\n')

    if step == 0:
        vl = evaluate(model, held, a.micro_bs, dev)
        log(f'eval step 0 heldout_loss {vl:.4f} heldout_bpc {vl / math.log(2):.3f}')
        sample()

    order = []
    model.train()
    t0 = time.time()
    while step < a.steps:
        for gp in opt.param_groups:
            gp['lr'] = lr_at(step)
        tot, cnt = 0.0, 0
        parts = []
        for _ in range(a.accum):
            if len(order) < a.micro_bs:
                order += rng.sample(range(len(train)), len(train))
            parts.append([train[order.pop()] for _ in range(a.micro_bs)])
        n_all = sum((y != IGNORE).sum().item() for part in parts for _, y in part)
        for part in parts:        # mean over all trained bytes in the step
            l, c = loss_sum(model, *collate(part, dev))
            (l / n_all).backward()
            tot, cnt = tot + l.item(), cnt + c.item()
        tot /= max(cnt, 1)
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
            vl = evaluate(model, held, a.micro_bs, dev)
            tag = ''
            if vl < best:
                best = vl
                save(os.path.join(a.out, 'best.pt'), heldout_loss=vl)
                tag = ' (best)'
            log(f'eval step {step} heldout_loss {vl:.4f} '
                f'heldout_bpc {vl / math.log(2):.3f}{tag}')
            sample()
            save(last)
    log(f'done best heldout_bpc {best / math.log(2):.3f}')


if __name__ == '__main__':
    main()
