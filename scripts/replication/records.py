"""Pack or verify the public Radar Bench 2.1 evidence with standard Python."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from radar_v2 import analysis, acquire
from radar_v2.files import canonical, digest, lock, read, require, sha, write
from radar_transfer import analysis as transfer
from radar_calendar import analysis as annual
from scripts.replication import (
    certify,
    extras,
    follow_up,
    patches,
    tables,
    windows,
    interventions,
    model_grid,
    review,
    recovery,
)

PUBLIC = Path(__file__).resolve().parents[2] / "evidence/interventions-v2.1"
ARCHIVE = "records.zip"
INDEX = "records.json"


def audit_repetitions(path, *, original=False):
    """Compare exit codes including the original lower-assurance engineering runs."""
    details = {}
    comparisons = [
        ("preliminary", "main", 5, sorted(lock()["families"]), acquire.SEEDS),
        ("transfer-setup", "paired", 7, ["T1", "T2", "T3", "T4"], acquire.SEEDS[:1]),
    ]
    for first, later, fields, keys, seeds in comparisons:
        if (first == "preliminary") != original:
            continue
        detail = {}
        for seed in seeds:
            initial_dir = path / first / f"run-{seed}"
            require(
                len(list(initial_dir.iterdir())) == len(keys),
                "unexpected preliminary file",
            )
            for key in keys:
                name = key + ".json"
                initial = initial_dir / name
                if not initial.is_file():
                    blocked = read(initial_dir / (key + ".blocked.json"))
                    require(
                        blocked["status"] == "BLOCKED"
                        and blocked["family"] == key
                        and blocked["seed"] == seed,
                        "incomplete setup record",
                    )
                    detail[f"{seed}/{key}"] = dict(
                        status="BLOCKED", comparable_trials=0
                    )
                    continue
                a = read(initial)
                b = read(path / later / f"run-{seed}" / name)
                require(
                    a["inputs"] == b["inputs"]
                    and a["family"] == b["family"] == key
                    and a["seed"] == b["seed"] == seed
                    and a["status"] == b["status"] == "COMPLETED"
                    and a["evidence_digest"] == digest(a["rows"]),
                    "incomparable engineering runs",
                )
                pairs = list(zip(a["rows"], b["rows"], strict=True))
                # Primary columns include stderr digests. These can vary with memory
                # addresses or source locations. Compare exits and trial identity.
                fields_equal = [u[:fields] == v[:fields] for u, v in pairs]
                detail[f"{seed}/{key}"] = dict(
                    status="COMPLETED",
                    comparable_trials=len(pairs),
                    mismatched_rows=fields_equal.count(False),
                )
        details[first] = dict(
            families=detail,
            blocked=sum(v["status"] == "BLOCKED" for v in detail.values()),
            compared=sum(v["comparable_trials"] for v in detail.values()),
            differing=sum(v.get("mismatched_rows", 0) for v in detail.values()),
        )
    return details


def audit_files(root):
    from scripts.replication import interop, previous

    main = root / "main"
    paired = root / "paired"
    extra = root / "extra"
    grid = root / "grid"
    status = analysis.verify(main)
    paired_status = transfer.report(paired, verify=True)
    calendar_status = annual.report(root / "calendar", verify=True)
    settings = interop.verify(root / "calendar", root / "interop")
    follow_up.verify(root / "follow-up")
    patches.verify(root / "follow-up", root / "patches")
    require(
        canonical(extras.analyze(main, extra))
        == canonical(read(extra / "extras.json")),
        "extra controls",
    )
    require(
        canonical(certify.analyze(main, extra))
        == canonical(read(extra / "certificate.json")),
        "early stopping",
    )
    require(
        canonical(model_grid.evaluate(main, paired, grid))
        == canonical(read(grid / "model-grid.json")),
        "finite grid scores",
    )
    require(
        canonical(review.analyze(main, paired))
        == canonical(read(root / "review.json")),
        "independent review",
    )
    require(
        canonical(recovery.result(main, paired))
        == canonical(read(root / "recovery.json")),
        "recovery totals",
    )
    base = read(main / "report.json")
    exits = Counter()
    for seed in acquire.SEEDS:
        panels = acquire.panel(main, seed)
        for group in panels.values():
            exits.update(str(row[3]) for row in group["rows"])
    return dict(
        suite=base["suite"],
        main=status,
        paired_correction=previous.verify(main),
        paired=paired_status,
        annual=calendar_status,
        settings=settings["status"],
        release_checks=dict(
            paired=windows.python_pairs(paired),
            calendar=windows.typechecks(root / "calendar"),
            extra_compiler_checks=settings["checks"],
            neighboring_trials=windows.historical(root / "follow-up"),
            extra_maintenance_trials=windows.historical(
                root / "patches", extended=True
            ),
        ),
        independent=interventions.validate_study(main),
        process_exits=dict(exits),
        engineering_comparisons=audit_repetitions(root),
        repeated_model_receipt_identical=sha(main / "model.json")
        == sha(root / "repeat-model.json"),
    )


def safe_name(name):
    path = PurePosixPath(name)
    return (
        len(path.parts) > 0
        and not path.is_absolute()
        and ".." not in path.parts
        and str(path) == name
        and "\\" not in name
        and ":" not in name
        and name.endswith((".json", ".json.gz"))
    )


def pack(source, public):
    """Preserve native JSON and gzip files byte-for-byte, with a portable container."""
    require(source.is_dir(), "the evidence root must exist")
    report = audit_files(source)
    require(not (public / INDEX).exists(), "preserve existing index")
    public.mkdir(exist_ok=True, parents=True)
    summaries = tables.compare(source, public, write=True)
    return save(source, public, report, summaries)


def save(source, public, report, summaries):
    files = {}
    for path in sorted(source.rglob("*")):
        if path.is_dir():
            continue
        name = path.relative_to(source).as_posix()
        require(
            path.is_file() and not path.is_symlink() and safe_name(name),
            "only study records are archived",
        )
        files[name] = dict(sha256=sha(path), size=path.stat().st_size)
    require(not (public / INDEX).exists(), "preserve existing index")
    public.mkdir(exist_ok=True, parents=True)
    require(
        sum(v["size"] for v in files.values()) <= 100_000_000, "record archive size"
    )
    with ZipFile(public / ARCHIVE, "x") as archive:
        for name in files:
            meta = ZipInfo(name, date_time=(2026, 12, 29, 0, 0, 0))
            meta.external_attr = 0o100644 << 16
            archive.writestr(
                meta,
                (source / name).read_bytes(),
                compress_type=ZIP_DEFLATED,
                compresslevel=9,
            )
    write(
        public / INDEX,
        dict(
            archive=ARCHIVE,
            sha256=sha(public / ARCHIVE),
            files=files,
            summaries=summaries,
            audit=report,
        ),
    )
    return report


def restore(public, dest):
    record = read(public / INDEX)
    require(
        record["archive"] == ARCHIVE and sha(public / ARCHIVE) == record["sha256"],
        "archive checksum",
    )
    require(not dest.exists(), "extract into a new directory")
    files = record["files"]
    require(all(safe_name(name) for name in files), "unexpected record name")
    with ZipFile(public / ARCHIVE) as archive:
        require(sorted(archive.namelist()) == sorted(files), "record index differs")
        require(
            sum(entry.file_size for entry in archive.infolist()) <= 100_000_000,
            "record archive size",
        )
        dest.mkdir(parents=True)
        for name, pin in files.items():
            raw = archive.read(name)
            require(
                len(raw) == pin["size"]
                and hashlib.sha256(raw).hexdigest() == pin["sha256"],
                "changed file " + name,
            )
            file = dest / name
            file.parent.mkdir(parents=True, exist_ok=True)
            with file.open("xb") as stream:
                stream.write(raw)
    return record


def verify(public):
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "evidence"
        stored = restore(public, target)
        actual = audit_files(target)
        require(
            stored["summaries"] == tables.compare(target, public),
            "table inventory differs",
        )
        require(
            canonical(stored["audit"]) == canonical(actual),
            "offline replication differs",
        )
        return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", default=PUBLIC, type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("verify")
    sub.add_parser("extract").add_argument("target", type=Path)
    sub.add_parser("pack").add_argument("source", type=Path)
    args = parser.parse_args()
    if args.action == "pack":
        audit = pack(args.source, args.public)
    elif args.action == "extract":
        stored = restore(args.public, args.target)
        print(len(stored["files"]), "files restored. Run verify for a fresh rescore.")
        return
    else:
        audit = verify(args.public)
    print(
        json.dumps(
            {k: v for k, v in audit.items() if k != "engineering_comparisons"},
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
