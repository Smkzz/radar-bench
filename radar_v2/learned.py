"""The secondary test uses pre-trained public weights and compact observation counts."""

from __future__ import annotations

import math
import os
from pathlib import Path
import random
import shutil
import tempfile
from urllib.parse import urlparse
from urllib.request import urlopen

from . import SUITE, fit
from .acquire import panel, SEEDS
from .design import matrix, oriented, CELLS, WORKLOADS
from .engine import isolated, execute, limits, check_identity
from .files import (
    HERE,
    canonical,
    decode,
    digest,
    lock,
    read,
    require,
    sha,
    verify_file,
    write,
)

MODEL = HERE / "model-inputs.json"


def model_inputs(folder, fetch=False):
    data = read(MODEL)
    for name, record in data["files"].items():
        require(
            len(Path(name).parts) == 2
            and Path(name).parts[0] in ("base", "wheels")
            and not Path(name).is_absolute()
            and ".." not in Path(name).parts,
            "model input path",
        )
        url = urlparse(record["url"])
        require(
            url.scheme == "https"
            and url.netloc
            in ("download.pytorch.org", "files.pythonhosted.org", "huggingface.co"),
            "model distribution origin",
        )
        path = folder / name
        if not path.exists() and fetch:
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                staged = Path(temp) / path.name
                left = record["size"]
                with (
                    urlopen(record["url"], timeout=180) as src,
                    staged.open("xb") as out,
                ):
                    while chunk := src.read(1024 * 1024):
                        left -= len(chunk)
                        require(left >= 0, "unexpected model input size")
                        out.write(chunk)
                verify_file(staged, record)
                os.link(staged, path)
        verify_file(path, record)
    return data


def vectors(panels):
    """No card variants. Triaging is out of scope for this second-stage diagnostic."""
    rows = [
        (seed, f, w, b)
        for seed in SEEDS
        for f in sorted(panels[seed])
        for w in WORKLOADS
        for b in (False, True)
    ]
    random.Random("fixed-presentation-310").shuffle(rows)
    features = [
        [sum(panels[s][f][w][oriented(cell, b)]) for cell in CELLS]
        for s, f, w, b in rows
    ]
    return rows, features


def analyze_model(receipt, panels, manifests):
    rows, features = vectors(panels)
    require(
        receipt["suite"] == SUITE
        and receipt["mode"] == "blinded-counts"
        and receipt["model_inputs"] == sha(MODEL)
        and receipt["code"] == sha(HERE / "fit.py"),
        "model identity",
    )
    require(
        receipt["features"] == digest(features) and receipt["mapping"] == digest(rows),
        "model alignment",
    )
    require(
        receipt["status"] == "COMPLETED"
        and receipt["cleanup"] == "verified"
        and receipt["network"] == "none"
        and canonical(receipt["limits"]) == canonical(limits(4608, 2, 1200))
        and receipt["image"] == lock()["runner_image"],
        "model execution",
    )
    require(
        [entry["seed"] for entry in receipt["seeds"]] == list(fit.SEEDS), "model seeds"
    )
    result = {}
    check_identity(receipt["image"], receipt["image_id"])
    for entry in receipt["seeds"]:
        batches = list(fit.samples(entry["seed"]))
        require(
            digest(batches) == entry["training_digest"] and entry["examples"] == 960,
            "training schedule",
        )
        require(
            len(entry["losses"]) == 80
            and all(math.isfinite(x) and x >= 0 for x in entry["losses"]),
            "missing training losses",
        )
        require(
            entry["initial_sha256"] != entry["trained_sha256"]
            and entry["trained_parameters"] > 0,
            "unchanged classifier",
        )
        require(
            entry["nearest"] == [fit.nearest(x, batches) for x in features],
            "nearest signature rescore failed",
        )
        by_model = {}
        for method in ("untrained", "trained", "nearest"):
            predictions = entry[method]
            require(
                len(predictions) == len(rows)
                and all(v in fit.OUTPUTS for v in predictions),
                "incomplete classifier",
            )
            by_seed = {}
            for seed in SEEDS:
                by_split = {}
                for split in ("compatibility", "historical"):
                    groups = {
                        "single": [],
                        "familiar_negatives": [],
                        "conditional": [],
                        "stress": [],
                    }
                    for (s, key, w, flip), y in zip(rows, predictions, strict=True):
                        if s != seed or manifests[key]["panel"] != split:
                            continue
                        label = (
                            ("y" if flip else "x")
                            if w == "w00"
                            else ("x" if flip else "y")
                            if w == "w01"
                            else "unknown"
                        )
                        group = (
                            "single"
                            if w in ("w00", "w01")
                            else "conditional"
                            if w in ("w05", "w06")
                            else "stress"
                            if w in ("w10", "w11")
                            else "familiar_negatives"
                        )
                        groups[group].append((label, y))
                    by_split[split] = {
                        name: dict(
                            n=len(pairs),
                            correct=sum(a == b for a, b in pairs),
                            false_single=sum(
                                a == "unknown" and b != "unknown" for a, b in pairs
                            ),
                            wrong_slot=sum(
                                a != "unknown" and b != "unknown" and a != b
                                for a, b in pairs
                            ),
                            withheld=sum(b == "unknown" for _, b in pairs),
                        )
                        for name, pairs in groups.items()
                    }
                by_seed[str(seed)] = by_split
            by_model[method] = by_seed
        result[str(entry["seed"])] = by_model
    return result


def learn(folder: Path, directory: Path, output: Path):
    require(not output.exists(), "preserve existing training evidence")
    info = model_inputs(folder)
    panels = {s: matrix(panel(directory, s)) for s in SEEDS}
    rows, features = vectors(panels)
    image = lock()["runner_image"]
    with tempfile.TemporaryDirectory(prefix="radar-ml-") as tmp:
        tmp = Path(tmp)
        for sub in ("base", "wheels", "fit"):
            (tmp / sub).mkdir()
            (tmp / sub).chmod(0o755)
        for name in info["files"]:
            shutil.copyfile(folder / name, tmp / name)
            (tmp / name).chmod(0o444)
        shutil.copyfile(HERE / "fit.py", tmp / "fit/fit.py")
        (tmp / "fit/fit.py").chmod(0o444)
        mounts = {
            "/model": tmp / "base",
            "/wheels": tmp / "wheels",
            "/fit": tmp / "fit",
        }
        with isolated(
            image,
            ["python", "-I", "-B", "/fit/fit.py"],
            mounts,
            memory=4608,
            cores=2,
            seconds=1200,
        ) as (n, image_id):
            receipt = decode(execute(n, canonical(features), timeout=1200))
    receipt.update(
        suite=SUITE,
        status="COMPLETED",
        mode="blinded-counts",
        image=image,
        image_id=image_id,
        model_inputs=sha(MODEL),
        code=sha(HERE / "fit.py"),
        features=digest(features),
        mapping=digest(rows),
        cleanup="verified",
        network="none",
        limits=limits(4608, 2, 1200),
    )
    analyze_model(receipt, panels, lock()["families"])
    write(output, receipt)
