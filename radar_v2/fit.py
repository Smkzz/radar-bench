"""Standalone Pythia experiment. No evaluator module, cases or labels are mounted."""

from __future__ import annotations

import copy
import glob
import hashlib
import json
import os
import random
import subprocess
import sys

SEEDS = (17, 53, 97)
TEMPLATES = (
    "00001111",
    "00110011",
    "00000011",
    "00111111",
    "01010101",
    "11111111",
    "00000000",
)
OUTPUTS = ("x", "y", "unknown")


def samples(seed):
    rng = random.Random(seed)
    prototypes = [[5 * int(v) for v in pattern] for pattern in TEMPLATES]
    for _ in range(80):
        pairs = [(prototypes[k], k) for k in (0, 1) for _ in range(4)]
        for _ in range(4):
            pick = rng.randrange(2, len(prototypes) + 1)
            example = (
                prototypes[pick]
                if pick < len(prototypes)
                else [sum(rng.randrange(2) for _ in range(5)) for _ in range(8)]
            )
            pairs.append((example, 2))
        rng.shuffle(pairs)
        yield pairs


def nearest(values, batches):
    options = {tuple(x): k for batch in batches for x, k in batch}
    distances = [
        (sum((a - b) ** 2 for a, b in zip(values, x)), k) for x, k in options.items()
    ]
    best = min(distances)[0]
    labels = {k for distance, k in distances if distance == best}
    return OUTPUTS[labels.pop()] if len(labels) == 1 else "unknown"


def state_hash(model):
    h = hashlib.sha256()
    for name, value in sorted(model.state_dict().items()):
        h.update(name.encode())
        h.update(value.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def fit_all():
    os.environ["TMPDIR"] = "/work"
    p = subprocess.run(
        [
            sys.executable,
            "-Im",
            "pip",
            "install",
            "--no-deps",
            "--no-index",
            "--no-cache-dir",
            "--disable-pip-version-check",
            "--quiet",
            "--no-compile",
            "--target",
            "/work/site",
            *sorted(glob.glob("/wheels/*.whl")),
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        timeout=300,
    )
    if p.returncode:
        raise RuntimeError("offline model installation failed")
    sys.path.insert(0, "/work/site")
    import torch
    from transformers import GPTNeoXForCausalLM, AutoTokenizer

    torch.use_deterministic_algorithms(True)
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)

    tokenizer = AutoTokenizer.from_pretrained("/model", local_files_only=True)
    symbols = [tokenizer.encode(str(i), add_special_tokens=False) for i in range(6)]
    if not all(len(s) == 1 for s in symbols):
        raise RuntimeError("unexpected token mapping")

    class Head(torch.nn.Module):
        def __init__(self):
            super().__init__()
            pretrained = GPTNeoXForCausalLM.from_pretrained(
                "/model", local_files_only=True, attn_implementation="eager"
            )
            self.base = pretrained.gpt_neox
            self.linear = torch.nn.Linear(pretrained.config.hidden_size, 3)

        def forward(self, rows):
            ids = torch.tensor(
                [
                    [symbols[i][0] for i in row] + [tokenizer.eos_token_id]
                    for row in rows
                ],
                dtype=torch.long,
            )
            hidden = self.base(input_ids=ids, use_cache=False).last_hidden_state
            return self.linear(hidden[:, -1])

    trained = []
    for seed in SEEDS:
        torch.manual_seed(seed)
        batches = list(samples(seed))
        model = Head()
        initial = copy.deepcopy(model).eval()
        optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=0.01)
        losses = []
        model.train()
        for batch in batches:
            x, y = zip(*batch)
            optimizer.zero_grad(set_to_none=True)
            loss = torch.nn.functional.cross_entropy(model(x), torch.tensor(y))
            if not torch.isfinite(loss):
                raise RuntimeError("nonfinite training loss")
            loss.backward()
            optimizer.step()
            losses.append(round(float(loss.detach()), 8))
        trained.append((seed, batches, initial, model.eval(), losses))
    # Fit and lock all three models before reading any blinded evaluation vectors.
    data = json.load(sys.stdin)
    if not all(
        len(row) == 8 and all(type(i) is int and 0 <= i <= 5 for i in row)
        for row in data
    ):
        raise ValueError("the classifier accepts only eight observed failure counts")

    def classify(net):
        with torch.no_grad():
            return [OUTPUTS[k] for k in net(data).argmax(dim=-1).tolist()]

    outputs = []
    for seed, batches, initial, model, losses in trained:
        outputs.append(
            dict(
                seed=seed,
                examples=sum(map(len, batches)),
                losses=losses,
                training_digest=hashlib.sha256(
                    json.dumps(batches, separators=(",", ":")).encode()
                ).hexdigest(),
                initial_sha256=state_hash(initial),
                trained_sha256=state_hash(model),
                trained_parameters=sum(
                    p.numel() for p in model.parameters() if p.requires_grad
                ),
                untrained=classify(initial),
                trained=classify(model),
                nearest=[nearest(row, batches) for row in data],
            )
        )
    print(
        json.dumps(
            {"seeds": outputs, "tokens": symbols, "torch": str(torch.__version__)},
            separators=(",", ":"),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    fit_all()
