"""Test deterministic first-panel investigations against a disjoint second acquisition."""

from __future__ import annotations

from collections import Counter
import itertools
from pathlib import Path

from radar_v2 import policy
from radar_v2.acquire import SEEDS
from radar_v2.design import CELLS, decoded, oriented
from radar_v2.files import canonical, digest, read, require, sha, write
from scripts.replication import alternatives, certificate

from . import SUITE
from .acquire import FAMILIES, HERE, lock, panel

METHODS = (
    *policy.CONSTANTS,
    "endpoints",
    "rollback",
    "fixed_four",
    "conservative_four",
    "incident_only",
    "adaptive",
    "full",
    "free_four",
    "endpoint_five",
    "certificate",
)


def effects(bits):
    """Four signed contrasts per coordinate. No lookup against the ten core classes."""
    require(
        set(bits) == set(CELLS)
        and all(type(v) is int and v in (0, 1) for v in bits.values()),
        "not a binary cube",
    )
    return [
        [bits[s[:j] + "1" + s[j + 1 :]] - bits[s] for s in CELLS if s[j] == "0"]
        for j in range(3)
    ]


def target(bits):
    c, d, e = effects(bits)
    if c == [1] * 4 and not any(d + e):
        return "x"
    if d == [1] * 4 and not any(c + e):
        return "y"
    return "unknown"


def cube(raw, index, operation):
    result = {s: [None] * 5 for s in CELLS}
    for c, d, e, w, i, code, *_ in raw["rows"]:
        if w == operation and c in (index, index + 1):
            cell = f"{c - index}{d}{e}"
            require(result[cell][i] is None, "duplicate transfer trial")
            result[cell][i] = int(code != 0)
    require(all(None not in v for v in result.values()), "missing transfer trial")
    return result


def decide(method, episode, first, flip):
    answers = {}
    while True:
        evidence = {k: v for k, v in answers.items() if k != "agreement"}
        if method == "certificate":
            guess, query = certificate.next_step(evidence)
        elif method in alternatives.PANELS:
            cells = alternatives.PANELS[method]
            guess = alternatives.relation(evidence, False)
            query = next((cell for cell in cells if cell not in evidence), None)
        else:
            guess, _, query = policy.decide(method, episode, answers)
        if query is None:
            break
        require(
            query not in answers and query in (*CELLS, "agreement"),
            "illegal policy request",
        )
        answers[query] = None if query == "agreement" else first[oriented(query, flip)]
    return decoded(guess, flip), [oriented(s, flip) for s in evidence]


def score(guess, queried, gold, second):
    claim = guess in ("x", "y")
    single = gold in ("x", "y")
    prediction = policy.PROFILES.get(guess)
    missing = [s for s in CELLS if s not in queried]
    wrong = (
        [s for s in CELLS if prediction[s] != second[s]]
        if prediction is not None
        else []
    )
    return dict(
        label=guess,
        cells=queried,
        single=single,
        claim=claim,
        hit=single and guess == gold,
        wrong_side=single and claim and guess != gold,
        false=not single and claim,
        correct=(guess if claim else "unknown") == gold,
        complete=claim and len(queried) == 8,
        prediction=prediction is not None,
        missed_cells=wrong,
        unqueried=missing,
        missed_unqueried=[s for s in wrong if s in missing],
    )


def fraction(n, d):
    require(type(n) is int and type(d) is int and 0 <= n <= d, "transfer metric")
    return dict(n=n, d=d, value=n / d if d else None)


def measures(rows):
    n = len(rows)

    def count(k):
        return sum(r[k] for r in rows)

    queries = sum(len(r["cells"]) for r in rows)
    predicted = [r for r in rows if r["prediction"]]
    forecast = sum(len(r["unqueried"]) for r in predicted)
    return dict(
        tables=n,
        accuracy=fraction(count("correct"), n),
        single_recall=fraction(count("hit"), count("single")),
        wrong_side=fraction(count("wrong_side"), count("single")),
        false_single=fraction(count("false"), n - count("single")),
        claim_precision=fraction(count("hit"), count("claim")),
        complete_evidence=fraction(count("complete"), count("claim")),
        mean_queries=queries / n,
        cell_queries=queries,
        template_coverage=fraction(len(predicted), n),
        forecast_errors=fraction(
            sum(len(r["missed_cells"]) for r in predicted), 8 * len(predicted)
        ),
        unqueried_coverage=fraction(forecast, 8 * n - queries),
        unqueried_errors=fraction(
            sum(len(r["missed_unqueried"]) for r in predicted), forecast
        ),
    )


def summarize(cases):
    answer = {}
    for method in METHODS:
        both = [case["predictions"][method] for case in cases]
        answer[method] = dict(
            slot_inconsistencies=sum(a["label"] != b["label"] for a, b in both),
            attribution_inconsistencies=sum(
                (a["label"] if a["claim"] else None)
                != (b["label"] if b["claim"] else None)
                for a, b in both
            ),
        )
        for j, name in enumerate(("canonical", "swapped")):
            answers = [pair[j] for pair in both]
            answer[method][name] = dict(
                total=measures(answers),
                families={
                    k: measures(
                        [
                            v
                            for v, case in zip(answers, cases, strict=True)
                            if case["family"] == k
                        ]
                    )
                    for k in FAMILIES
                },
            )
    return answer


def sources():
    return {
        **{
            p.name: sha(p)
            for p in sorted(HERE.iterdir())
            if p.suffix in (".py", ".json") or p.name == "PROTOCOL.md"
        },
        **{
            m.__name__: sha(Path(m.__file__))
            for m in (policy, alternatives, certificate)
        },
    }


def results(folder):
    data = lock()
    meta = data["artifacts"]
    raw = [panel(folder, seed) for seed in SEEDS]
    changes = []
    cases = []
    counts = [Counter(r[6] for f in p.values() for r in f["rows"]) for p in raw]
    for k, i, w in itertools.product(FAMILIES, range(3), range(2)):
        group = data["families"][k]
        cs = [meta[f]["version"] for f in group["clients"][i : i + 2]]
        ds = [meta[f]["version"] for f in group["dependencies"]]
        upstream = meta[group["dependencies"][0]]["project"]
        first, other = [cube(p[k], i, w) for p in raw]
        inconsistent = [s for s in CELLS if len(set(first[s] + other[s])) != 1]
        if inconsistent:
            changes.append([k, i, w, inconsistent])
            continue
        second = {s: other[s][0] for s in CELLS}
        truth = target(second)
        predictions = {m: [] for m in METHODS}
        for flip in (False, True):
            episode = dict(library_slot="x" if flip else "y", component=upstream)
            for m in METHODS:
                guess, queried = decide(m, episode, first, flip)
                predictions[m].append(score(guess, queried, truth, second))
        cases.append(
            dict(
                family=k,
                operation=w,
                pair=i,
                clients=cs,
                dependencies=ds,
                signature="".join(map(str, second.values())),
                effects=effects(second),
                truth=truth,
                predictions=predictions,
            )
        )
    base = dict(
        suite=SUITE,
        sources=sources(),
        digests=list(map(digest, raw)),
        acquired=[sum(row.values()) for row in counts],
        outcomes=list(map(dict, counts)),
        instability=changes,
    )
    if changes:
        return dict(**base, status="BLOCKED_INTERPRETATION")
    require(len(cases) == 24, "incomplete transfer cases")
    return dict(
        **base,
        status="FINITE_TRANSFER_ONLY",
        cases=cases,
        signatures=dict(Counter(row["signature"] for row in cases)),
        targets=dict(Counter(row["truth"] for row in cases)),
        methods=summarize(cases),
    )


def report(directory, *, verify=False):
    out = directory / "transfer.json"
    value = results(directory)
    if verify:
        require(canonical(value) == canonical(read(out)), "modified transfer report")
    else:
        write(out, value)
    return value["status"]
