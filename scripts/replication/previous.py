"""Recompute the original block and check the paired correction, without Docker."""

from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import shutil
import subprocess  # nosec B404 - isolated local rescore with this interpreter
import sys
import tempfile

from radar_v2 import SUITE, acquire, design
from radar_v2.files import HERE, canonical, lock, read, require, sha
from scripts.replication import heading, interventions

PUBLIC = HERE.parent / "evidence/interventions-v2.0"
LEGACY = "interventions-v2.0"
STATUS = "BLOCKED_INTERPRETATION"


def frozen_check(main):
    """Run the original scorer from checkout files only. Execute no archived code."""
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "radar_v2"
        target.mkdir()
        for source in HERE.iterdir():
            if (
                source.suffix in (".js", ".py", ".json")
                or source.name == "IMPLEMENTATION.md"
            ):
                shutil.copyfile(source, target / source.name)
        shutil.copyfile(HERE / "PROTOCOL-2.0.md", target / "PROTOCOL.md")
        shutil.copyfile(HERE / "frozen/probe-2.0.js", target / "probe.js")
        init = target / "__init__.py"
        require(
            SUITE == "interventions-v2.1" and init.read_text().count(SUITE) == 1,
            "suite drift",
        )
        init.write_bytes(init.read_bytes().replace(SUITE.encode(), LEGACY.encode()))
        # Supply the archive checker separately. The original source and
        # report both remain byte-identical to their respective inventories.
        shutil.copyfile(
            Path(__file__).with_name("legacy_numbers.py"),
            Path(tmp) / "legacy_numbers.py",
        )
        cmd = (
            "from legacy_numbers import verify; from pathlib import Path; import sys; "
            "print(verify(Path(sys.argv[1])))"
        )
        # The result directory is a separate argument to the fixed program.
        # Only the checkout supplies modules, never the evidence ZIP.
        result = subprocess.run(  # nosec B603 - fixed Python program and shell disabled
            [sys.executable, "-B", "-S", "-E", "-c", cmd, str(main.resolve())],
            cwd=tmp,
            shell=False,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=900,
        )
        require(
            result.returncode == 0 and result.stdout.strip() == STATUS,
            "original rescore changed " + result.stderr[-350:],
        )
    return STATUS


def affected(key, workload, cell):
    """Which old calls on 7.0.5 requested no option despite requiring a heading ID?"""
    c, d, e = map(int, cell)
    return (
        key == "J03"
        and d == 0
        and (
            workload in ("w01", "w03", "w11")
            or (workload == "w02" and c == 1)
            or (workload == "w06" and e == 1)
            or (workload == "w10" and c == 0)
        )
    )


def deviations(original, seed, corrected=None):
    """Recount observed deviations without changing any target or scoring rule."""
    cells = Counter()
    changes = Counter()
    count = 0
    for key in sorted(lock()["families"]):
        name = f"run-{seed}/{key}.json"
        old = read(original / name)
        require(
            old["suite"] == LEGACY and len(old["rows"]) == 480, "original trial count"
        )
        new = None
        if corrected is not None:
            new = read(corrected / name)
            require(
                new["suite"] == SUITE
                and new["inputs"] == old["inputs"]
                and len(new["rows"]) == len(old["rows"]),
                "not a paired comparison",
            )
        for j, (w, c, trial, code, token, _) in enumerate(old["rows"]):
            goal = interventions.predicted_exit(key, w, c, token)
            if code != goal:
                require(
                    affected(key, w, c) and code == 42 and goal in (0, 43, 44),
                    "unexplained original outcome",
                )
                changes[str(goal)] += 1
                if goal == 0:
                    cells[w, c] += 1
            if new is not None:
                v = new["rows"][j]
                require(
                    v[:5] == [w, c, trial, goal, token],
                    "unexpected exit or trial identity in paired rerun",
                )
            count += 1
    require(
        count == 6240
        and changes == {"0": 70, "43": 10, "44": 10}
        and len(cells) == 14
        and set(cells.values()) == {5},
        "J03 discrepancy differs from disclosed record",
    )
    return dict(
        processes=count,
        inconsistent_exit_codes=sum(changes.values()),
        different_binary_outcome=changes["0"],
        replaced_calculation_failure=changes["43"],
        replaced_context_failure=changes["44"],
        unexpected_failures=[
            ["J03", w, c, "unexpected outcome"] for w, c in sorted(cells)
        ],
    )


def audit(path):
    from scripts.replication.records import audit_repetitions

    main = path / "main"
    report = read(main / "report.json")
    require(report["suite"] == LEGACY and report["status"] == STATUS, "wrong study")
    heading.verify(read(PUBLIC / "setup/marked.json"))
    comparisons = audit_repetitions(path, original=True)["preliminary"]
    require(
        (comparisons["compared"], comparisons["differing"], comparisons["blocked"])
        == (12480, 0, 0),
        "unexpected preliminary outcomes",
    )
    status = frozen_check(main)
    runs = {}
    for seed in acquire.SEEDS:
        measured = deviations(main, seed)
        published = report["acquisitions"][str(seed)]
        require(
            sorted(published["fixture_mismatches"]) == measured["unexpected_failures"]
            and not published["checks"]["fixture_integrity"],
            "unreported mismatch",
        )
        runs[str(seed)] = measured
    return dict(
        suite=LEGACY,
        status=status,
        measurements=runs,
        engineering=comparisons,
        heading_sha256=sha(PUBLIC / "setup/marked.json"),
    )


def paired(original, corrected):
    evidence = {}
    new = read(corrected / "report.json")
    old = read(original / "report.json")
    require(new["suite"] == SUITE and old["suite"] == LEGACY, "wrong suite pairing")
    for seed in acquire.SEEDS:
        name = f"replay-{seed}/deck.json"
        earlier = old["acquisitions"][str(seed)]
        later = new["acquisitions"][str(seed)]
        require(
            sha(original / name) == sha(corrected / name), "presentation deck changed"
        )
        require(
            canonical(earlier["metadata"]) == canonical(later["metadata"]),
            "metadata result changed",
        )
        result = deviations(original, seed, corrected)
        require(not later["fixture_mismatches"], "remaining fixture mismatch")
        evidence[str(seed)] = dict(
            changed_exits=result["inconsistent_exit_codes"],
            changed_failures=result["different_binary_outcome"],
            unchanged_exits=result["processes"] - result["inconsistent_exit_codes"],
            same_deck=True,
            same_metadata=True,
        )
    first, second = [
        read(folder / "model.json")["seeds"] for folder in (original, corrected)
    ]
    require(len(first) == len(second) == 3, "model seeds")
    fields = (
        "seed",
        "initial_sha256",
        "trained_sha256",
        "training_digest",
        "examples",
        "losses",
        "trained_parameters",
    )
    for a, b in zip(first, second, strict=True):
        require(all(a[k] == b[k] for k in fields), "model training differed")
    return dict(acquisitions=evidence, matched_fits=len(first), original=old["status"])


def verify(corrected=None):
    from scripts.replication.records import restore

    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "original"
        stored = restore(PUBLIC, target)
        result = audit(target)
        require(
            canonical(result) == canonical(stored["audit"]), "failure report changed"
        )
        return result if corrected is None else paired(target / "main", corrected)


def reuse_decks(output):
    """Stage both fixed decks in a new replay directory. Never replace a replay."""
    from scripts.replication.records import restore

    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "original"
        restore(PUBLIC, target)
        files = [Path(f"replay-{s}/deck.json") for s in acquire.SEEDS]
        for name in files:
            design.validate_deck(read(target / "main" / name), lock()["families"])
            require(not (output / name.parent).exists(), "preserve existing replay")
        for name in files:
            (output / name.parent).mkdir(parents=True)
            shutil.copyfile(target / "main" / name, output / name)
            require(sha(output / name) == sha(target / "main" / name), "changed deck")


def main():
    from scripts.replication.records import save

    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("pack", "decks"):
        sub.add_parser(name).add_argument("path", type=Path)
    sub.add_parser("verify")
    opt = parser.parse_args()
    if opt.action == "decks":
        reuse_decks(opt.path)
        print("Two original presentation decks restored")
        return
    if opt.action == "pack":
        data = audit(opt.path)
        save(opt.path, PUBLIC, data, {})
    else:
        data = verify()
    print(
        json.dumps({k: data[k] for k in ("suite", "status", "measurements")}, indent=2)
    )


if __name__ == "__main__":
    main()
