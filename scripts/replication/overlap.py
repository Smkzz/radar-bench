"""Post-hoc count-vector overlap check. Read archived outcomes, never train."""

import json
from pathlib import Path
import tempfile

from radar_v2 import acquire, design, fit, learned
from radar_v2.files import digest, lock, read, require
from scripts.replication import records


def partition(rows, vectors, methods, training):
    """Distinguish repeated displays from distinct inputs and from new positives."""
    seen, new = {}, {}
    for i, (row, x) in enumerate(zip(rows, vectors, strict=True)):
        _, _, work, swap = row
        single = work in ("w00", "w01")
        label = ("x" if (work == "w00") != swap else "y") if single else "unknown"
        key = tuple(x)
        group = seen if key in training else new
        if key in training:
            require(training[key] == label, "target changed on a repeated input")
        predictions = {k: v[i] for k, v in methods.items()}
        state = (label, predictions)
        require(
            key not in group or state == group[key][0], "inconsistent count mapping"
        )
        group.setdefault(key, (state, []))[1].append(i)

    def totals(group):
        return dict(
            distinct=len(group),
            displays=sum(len(indices) for _, indices in group.values()),
            single_displays=sum(
                len(indices)
                for (target, _), indices in group.values()
                if target != "unknown"
            ),
            correct={
                method: sum(
                    len(indices)
                    for (target, output), indices in group.values()
                    if output[method] == target
                )
                for method in methods
            },
            correct_distinct={
                method: sum(
                    output[method] == target for (target, output), _ in group.values()
                )
                for method in methods
            },
        )

    return dict(in_fit=totals(seen), unseen=totals(new))


def analyze(main):
    panels = {s: design.matrix(acquire.panel(main, s)) for s in acquire.SEEDS}
    receipt = read(main / "model.json")
    manifests = lock()["families"]
    learned.analyze_model(receipt, panels, manifests)
    rows, features = learned.vectors(panels)
    require(digest(features) == receipt["features"], "input alignment")
    result = {}
    for run in receipt["seeds"]:
        training = {}
        for batch in fit.samples(run["seed"]):
            for x, y in batch:
                key = tuple(x)
                label = fit.OUTPUTS[y]
                require(training.setdefault(key, label) == label, "training conflict")
        by_panel = {}
        for panel in ("compatibility", "historical"):
            for acquisition in acquire.SEEDS:
                keep = [
                    i
                    for i, (s, family, _, _) in enumerate(rows)
                    if acquisition == s and manifests[family]["panel"] == panel
                ]
                by_panel[f"{panel}/{acquisition}"] = partition(
                    [rows[i] for i in keep],
                    [features[i] for i in keep],
                    {
                        k: [run[k][i] for i in keep]
                        for k in ("untrained", "trained", "nearest")
                    },
                    training,
                )
        result[str(run["seed"])] = by_panel
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        target = Path(work) / "study"
        records.restore(records.PUBLIC, target)
        print(json.dumps(analyze(target / "main"), indent=2, sort_keys=True))
