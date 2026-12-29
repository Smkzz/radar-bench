"""Exploratory finite map of model decisions and matched random-initialization control."""

from __future__ import annotations

import argparse
from collections import Counter
import itertools
from pathlib import Path
import shutil
import tempfile

from radar_v2 import design, engine, fit, learned
from radar_v2.files import (
    HERE,
    canonical,
    decode,
    digest,
    lock,
    read,
    require,
    sha,
    write,
)
from radar_transfer.analysis import report as verify_transfer

MODES = ("pretrained", "reinitialized")
METHODS = ("trained", "untrained", "nearest")


def program(mode):
    source = (HERE / "fit.py").read_text()
    require(mode in MODES, "initialization control")
    if mode == "pretrained":
        return source
    marker = (
        "            self.linear = torch.nn.Linear(pretrained.config.hidden_size, 3)\n"
    )
    require(source.count(marker) == 1, "fit program changed")
    # Keep the same head, RNG stream after initialization and token mapping.
    return source.replace(
        marker,
        marker
        + """
            with torch.random.fork_rng(devices=[]):
                torch.manual_seed(seed + 1000)
                self.base = GPTNeoXForCausalLM(pretrained.config).gpt_neox
""",
    )


def vectors():
    stable = [list(t) for t in itertools.product((0, 5), repeat=8)]
    corrupted = []
    intended = []
    for label, bits in design.GOLD.values():
        if label == "other" or bits is None:
            continue
        for position in range(8):
            row = [int(v) * 5 for v in bits]
            row[position] = 1 if row[position] == 0 else 4
            corrupted.append(row)
            intended.append(label if label in ("x", "y") else "unknown")
    require(len({tuple(row) for row in stable + corrupted}) == 328, "finite count grid")
    return stable + corrupted, intended


def execute(mode, folder, destination):
    info = learned.model_inputs(folder)
    features, _ = vectors()
    image = lock()["runner_image"]
    require(not destination.exists(), "preserve original grid output")
    with tempfile.TemporaryDirectory(prefix="radar-grid-") as work:
        work = Path(work)
        for sub in ("base", "wheels", "fit"):
            (work / sub).mkdir()
            (work / sub).chmod(0o755)
        for name in info["files"]:
            shutil.copyfile(folder / name, work / name)
            (work / name).chmod(0o444)
        path = work / "fit" / "fit.py"
        path.write_text(program(mode))
        path.chmod(0o444)
        mounts = {
            "/model": work / "base",
            "/wheels": work / "wheels",
            "/fit": work / "fit",
        }
        with engine.isolated(
            image,
            ["python", "-I", "-B", "/fit/fit.py"],
            mounts,
            memory=4608,
            cores=2,
            seconds=1200,
        ) as (n, image_id):
            receipt = decode(engine.execute(n, canonical(features), timeout=1200))
    write(
        destination,
        dict(
            mode=mode,
            code=digest(program(mode)),
            features=digest(features),
            results=receipt,
            inputs=sha(learned.MODEL),
            limits=engine.limits(4608, 2, 1200),
            image=image,
            image_id=image_id,
            network="none",
            cleanup="verified",
            status="COMPLETED",
        ),
    )


def audit(mode, raw, baseline):
    features, _ = vectors()
    require(
        raw["status"] == "COMPLETED"
        and raw["mode"] == mode
        and raw["image"] == baseline["image"]
        and raw["image_id"] == baseline["image_id"]
        and raw["network"] == "none"
        and raw["cleanup"] == "verified"
        and canonical(raw["limits"]) == canonical(engine.limits(4608, 2, 1200)),
        "model grid runtime",
    )
    require(
        raw["code"] == digest(program(mode))
        and raw["features"] == digest(features)
        and raw["inputs"] == sha(learned.MODEL),
        "model grid provenance",
    )
    results = raw["results"]
    require(
        results["torch"] == baseline["torch"]
        and results["tokens"] == baseline["tokens"],
        "model grid environment",
    )
    require(
        [r["seed"] for r in results["seeds"]] == list(fit.SEEDS), "model grid seeds"
    )
    for run, base in zip(results["seeds"], baseline["seeds"], strict=True):
        batches = list(fit.samples(run["seed"]))
        require(
            run["training_digest"] == digest(batches) == base["training_digest"]
            and run["examples"] == base["examples"] == 960
            and run["trained_parameters"] == base["trained_parameters"]
            and run["seed"] == base["seed"],
            "model training drift",
        )
        require(
            run["initial_sha256"] != run["trained_sha256"] and len(run["losses"]) == 80,
            "model optimization",
        )
        for field in ("initial_sha256", "trained_sha256", "losses"):
            require(
                (run[field] == base[field]) == (mode == "pretrained"),
                "training repeat mismatch or initialization control did not change",
            )
        for method in METHODS:
            require(
                len(run[method]) == len(features)
                and set(run[method]) <= set(fit.OUTPUTS),
                "prediction coverage",
            )
        require(
            run["nearest"] == [fit.nearest(row, batches) for row in features],
            "nearest signature",
        )
    return results["seeds"]


def classify(signature):
    return {"00001111": "x", "00110011": "y"}.get(signature, "unknown")


def tally(targets, predictions):
    predictions = list(predictions)
    pairs = list(zip(targets, predictions, strict=True))
    single = [(a, b) for a, b in pairs if a != "unknown"]
    return dict(
        n=len(pairs),
        correct=sum(a == b for a, b in pairs),
        singles=len(single),
        correct_single=sum(a == b for a, b in single),
        wrong_side=sum(a != b and b != "unknown" for a, b in single),
        nonsingles=len(pairs) - len(single),
        false_single=sum(a == "unknown" and b != "unknown" for a, b in pairs),
        predictions=dict(Counter(predictions)),
    )


def reverse(signature):
    return "".join(
        signature[design.CELLS.index(design.oriented(s, True))] for s in design.CELLS
    )


def analyze(run, paired):
    features, intended = vectors()
    signatures = ["".join(str(v // 5) for v in row) for row in features[:256]]
    core = {bits for label, bits in design.GOLD.values() if label != "other" and bits}
    other = [s for s in signatures if s not in core]
    nearest = [
        s
        for s in other
        if min(
            sum(a != b for a, b in zip(s, single, strict=True))
            for single in ("00001111", "00110011")
        )
        == 1
    ]
    require(len(other) == 247 and len(nearest) == 16, "finite grid subsets")
    samples = [tuple(x) for batch in fit.samples(run["seed"]) for x, _ in batch]
    unique = set(samples)
    require(
        len(unique)
        == len({(tuple(x), y) for batch in fit.samples(run["seed"]) for x, y in batch}),
        "contradictory samples",
    )
    out = dict(
        training_count=len(samples),
        distinct_vectors=len(unique),
        stable_vectors_in_fit=sum(tuple(v) in unique for v in features[:256]),
        corrupted_vectors_in_fit=sum(tuple(v) in unique for v in features[256:]),
    )
    if paired is not None:
        signatures_paired = [row["signature"] for row in paired["cases"]]
        out["paired_in_fit"] = [
            sum(
                tuple(int(i) * 5 for i in (reverse(s) if flip else s)) in unique
                for s in signatures_paired
            )
            for flip in (False, True)
        ]
    for method in METHODS:
        lookup = dict(zip(signatures, run[method][:256], strict=True))

        def summarize(group):
            return tally([classify(s) for s in group], [lookup[s] for s in group])

        result = dict(
            all_tables=summarize(signatures),
            stable_core=summarize(sorted(core)),
            out_of_class=summarize(other),
            one_cell_away=summarize(nearest),
            one_trial_flipped=tally(intended, run[method][256:]),
            slot_asymmetry=sum(
                lookup[s] != design.decoded(lookup[reverse(s)], True)
                for s in signatures
            ),
        )
        if paired is not None:
            gold = [r["truth"] for r in paired["cases"]]
            require(
                gold == [classify(s) for s in signatures_paired],
                "transfer contrast mismatch",
            )
            answers = [lookup[s] for s in signatures_paired]
            swapped = [
                design.decoded(lookup[reverse(s)], True) for s in signatures_paired
            ]
            result["paired"] = dict(
                canonical=tally(gold, answers),
                swapped=tally(gold, swapped),
                changed=sum(a != b for a, b in zip(answers, swapped, strict=True)),
            )
        out[method] = result
    return out


def evaluate(directory, transfer, output):
    baseline = read(directory / "model.json")
    status = verify_transfer(transfer, verify=True)
    paired = (
        read(transfer / "transfer.json") if status == "FINITE_TRANSFER_ONLY" else None
    )
    return {
        mode: {
            str(run["seed"]): analyze(run, paired)
            for run in audit(mode, read(output / (mode + ".json")), baseline)
        }
        for mode in MODES
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("transfer", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--execute", type=Path, metavar="MODEL_DIR")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    analysis = args.output / "model-grid.json"
    if args.execute:
        for mode in MODES:
            execute(mode, args.execute, args.output / (mode + ".json"))
        write(analysis, evaluate(args.directory, args.transfer, args.output))
    require(
        canonical(read(analysis))
        == canonical(evaluate(args.directory, args.transfer, args.output)),
        "finite grid score mismatch",
    )
    print("Model grid verified")


if __name__ == "__main__":
    main()
