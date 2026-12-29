"""Generate human-readable CSV summaries from immutable result records."""

from __future__ import annotations

import csv
from io import StringIO
from pathlib import Path

from radar_v2 import files

PUBLIC = Path(__file__).resolve().parents[2] / "evidence/interventions-v2.1"
PAIRS = {
    "T1": ("Starlette", "HTTPX", "GET", "allow_redirects"),
    "T2": ("Flask", "Werkzeug", "url_for", "before_first_request"),
    "T3": ("Jinja", "MarkupSafe", "upper", "contextfilter"),
    "T4": ("pandas", "SQLAlchemy", "read_sql", "iteritems"),
}
CELLS = [f"{i:03b}" for i in range(8)]


def document(rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def panel(splits, calendar=False):
    """The first eight outcome columns are always in physical order."""
    rows = []
    for group, part in splits.items():
        for r in part.get("cases", []):
            if calendar:
                client, library = "TypeScript", r["package"]
                cs, ds = r["compilers"], r["libraries"]
                name = "-".join(map(str, r["years"]))
            else:
                client, library, *names = PAIRS[r["family"]]
                cs, ds = r["clients"], r["dependencies"]
                name = names[r["operation"]]
            bits = r["signature"]
            rows.append(
                dict(
                    group=group,
                    client=client,
                    library=library,
                    operation_or_years=name,
                    client_0=cs[0],
                    client_1=cs[1],
                    library_0=ds[0],
                    library_1=ds[1],
                    **{"failure_" + s: bits[i] for i, s in enumerate(CELLS)},
                    invariant_trigger={"x": client, "y": library, "unknown": "neither"}[
                        r["truth"]
                    ],
                    deployed_failure=bits[-1],
                    client_reversion=int(bits[-1] == "1" and bits[3] == "0"),
                    library_reversion=int(bits[-1] == "1" and bits[5] == "0"),
                    context_reversion=int(bits[-1] == "1" and bits[6] == "0"),
                    **{
                        f"{name}_{label}": result[j]["label"]
                        for name, result in sorted(r["predictions"].items())
                        for j, label in enumerate(("default", "swapped"))
                    },
                )
            )
    return document(rows)


def integer_fields(metrics):
    return {
        f"{k}_{label}": v[label]
        for k, v in sorted(metrics.items())
        if isinstance(v, dict) and set(v) >= {"n", "d"}
        for label in ("n", "d")
    }


def decisions(groups):
    rows = []
    for group, panel in groups.items():
        for policy, summary in sorted(panel["methods"].items()):
            for role in ("canonical", "swapped"):
                data = summary[role].get("total", summary[role])
                rows.append(
                    dict(
                        group=group,
                        policy=policy,
                        library_slot="y" if role == "canonical" else "x",
                        cases=data["tables"],
                        cells=data["cell_queries"],
                        **integer_fields(data),
                    )
                )
    return document(rows)


def historical(folder, extended=False):
    report = files.read(folder / "summary.json")
    rows = []
    for key, versions in sorted(report.items()):
        if extended:
            versions = [versions["reference"], *versions["versions"][2:]]
        for v in versions:
            rows.append(
                dict(
                    family=key,
                    version=v["version"],
                    stable=v["stable"],
                    failures_271828=v["failures_out_of_five"][0],
                    failures_314159=v["failures_out_of_five"][1],
                    trials_per_run=5,
                    **{
                        field: "|".join(
                            sorted({str(d.get(field, "")) for d in v["details"]})
                        )
                        for field in (
                            "dtype",
                            "first_preserved",
                            "literal_none",
                            "missing",
                            "second_type",
                        )
                    },
                )
            )
    return document(rows)


def primary(root):
    doc = files.read(root / "main" / "report.json")
    additions = files.read(root / "extra" / "extras.json")
    table = []
    for seed, acquisition in doc["acquisitions"].items():
        for group in ("compatibility", "historical"):
            for kind, policies in [
                ("registered", acquisition[group]["policies"]),
                ("exploratory", {k: v[group] for k, v in additions[seed].items()}),
            ]:
                for method, policy in sorted(policies.items()):
                    m = policy["metrics"]
                    table.append(
                        dict(
                            group=group,
                            acquisition=seed,
                            kind=kind,
                            method=method,
                            presentations=m["exact"]["d"],
                            cell_queries=m["cells_per_core"]["n"],
                            total_actions=policy["cost"]["total"],
                            **integer_fields(
                                {
                                    k: v
                                    for k, v in m.items()
                                    if not k.endswith("per_core")
                                }
                            ),
                        )
                    )
    return document(table)


def learning(root):
    doc = files.read(root / "main" / "report.json")
    table = []
    for seed, methods in doc["secondary"].items():
        for method, splits in methods.items():
            for sample, panels in splits.items():
                for study, d in panels.items():
                    for group, counts in d.items():
                        table.append(
                            dict(
                                group=study,
                                subset=group,
                                acquisition=sample,
                                seed=seed,
                                method=method,
                                **counts,
                            )
                        )
    return document(table)


def build(root):
    from scripts.replication import interop

    py = files.read(root / "paired" / "transfer.json")
    annual = files.read(root / "calendar" / "calendar.json")
    output = {
        "primary.csv": primary(root),
        "learning.csv": learning(root),
        "follow-up.csv": historical(root / "follow-up"),
        "maintenance.csv": historical(root / "patches", extended=True),
        "interop.csv": interop.table(files.read(root / "interop" / "report.json")),
    }
    groups = {}
    if py["status"] == "FINITE_TRANSFER_ONLY":
        groups["python"] = py
        output["paired-releases.csv"] = panel({"python": py})
    if annual["status"] == "FINITE_CALENDAR_ONLY":
        cal = {k: annual[k] for k in ("adjacent", "longer")}
        groups.update(cal)
        output["calendar.csv"] = panel(cal, True)
    if groups:
        output["release-policies.csv"] = decisions(groups)
    return output


def compare(root, dest=PUBLIC, write=False):
    values = build(root)
    if write:
        dest.mkdir(parents=True, exist_ok=True)
        for key, data in values.items():
            if not (dest / key).exists():
                with (dest / key).open("xb") as stream:
                    stream.write(data)
    files.require(
        set(values) == {p.name for p in dest.glob("*.csv")}
        and all((dest / k).read_bytes() == v for k, v in values.items()),
        "CSV summaries differ",
    )
    return {k: files.sha(dest / k) for k in sorted(values)}
