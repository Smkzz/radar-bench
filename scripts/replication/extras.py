"""Evaluate and check the exploratory external policies. Keep them outside the primary report."""

from __future__ import annotations

import argparse
from pathlib import Path

from radar_v2 import acquire, analysis, design, replay
from radar_v2.files import read, write, lock, require
from scripts.replication import alternatives, design_bounds


def analyze(directory, output, execute=False):
    data = lock()
    study = {"design": design_bounds.audit()}
    script = Path(alternatives.__file__).read_text()
    for seed in acquire.SEEDS:
        mat = design.matrix(acquire.panel(directory, seed))
        rows = read(directory / f"replay-{seed}" / "deck.json")
        design.validate_deck(rows, mat)
        panel = {}
        for name in alternatives.PANELS:
            command = ["python", "-I", "-B", "-u", "-c", script, name]
            destination = output / f"{name}-{seed}.json.gz"
            if execute:
                replay.replay(
                    directory,
                    seed,
                    external=(data["runner_image"], command),
                    path=destination,
                )
            doc = replay.verify_policy(
                replay.unpack(destination), "external", rows, mat, seed
            )
            require(
                doc["command"] == command and doc["image"] == data["runner_image"],
                "exploratory control drift",
            )
            for row, history in zip(rows, doc["histories"], strict=True):
                cells = alternatives.PANELS[name]
                require(
                    [v[2] for v in history[0]] == [*cells, "agreement", None],
                    "wrong exploratory queries",
                )
                observed = {s: design.reply(row, s, mat)["value"] for s in cells}
                verdict = alternatives.relation(observed, name == "one_outlier")
                desk = (design.agreement(row[-1]) or {}).get(verdict)
                require(
                    history[0][-1] == [verdict, desk, None],
                    "wrong exploratory terminal",
                )
            panel[name] = {}
            for split in analysis.PANELS:
                families = [
                    k for k, item in data["families"].items() if item["panel"] == split
                ]
                panel[name][split] = analysis.score_policy(
                    rows, doc, mat, families, seed
                )
        study[str(seed)] = panel
    return study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    results = analyze(args.directory, args.output, args.execute)
    destination = args.output / "extras.json"
    if args.execute:
        write(destination, results)
    require(results == read(destination), "exploratory results disagree")
    print("Exploratory replays verified.")


if __name__ == "__main__":
    main()
