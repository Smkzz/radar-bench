"""Host-only experimental design, separate from runtime and policy code."""

from __future__ import annotations

from collections import defaultdict
import random
import secrets

from . import SUITE
from .files import require, lock
from .worker import CELLS, TRIALS, WORKLOADS

CORE = WORKLOADS[:10]
STRESS = WORKLOADS[10:]
SINGLES = {"x", "y"}
DESKS = ("desk1", "desk2")
NOTES = ("first", "second", "absent")
QUERIES = (*CELLS, "agreement")
# Coordinates in consumer, dependency, context order. Entries are written
# independently of policy.py and the runtime's client manifests.
GOLD = {
    "w00": ("x", "00001111"),
    "w01": ("y", "00110011"),
    "w02": ("joint", "00000011"),
    "w03": ("either", "00111111"),
    "w04": ("context", "01010101"),
    "w05": ("x_context", "00000101"),
    "w06": ("y_context", "00010001"),
    "w07": ("persistent", "11111111"),
    "w08": ("intermittent", None),
    "w09": ("clear", "00000000"),
    "w10": ("other", "00110000"),
    "w11": ("other", "01110111"),
}
RELATIONS = {v[0] for v in GOLD.values()} | {"unknown"}
SWAP = {"x": "y", "y": "x", "x_context": "y_context", "y_context": "x_context"}


def decoded(label, flipped):
    return SWAP.get(label, label) if flipped else label


def oriented(cell, flipped):
    return cell[1] + cell[0] + cell[2] if flipped else cell


def agreement(note):
    require(note in NOTES, "unknown service agreement")
    if note == "absent":
        return None
    return dict(zip(("x", "y"), DESKS if note == "first" else DESKS[::-1], strict=True))


def truth(row):
    _, _, w, flip, note = row
    label = decoded(GOLD[w][0], flip)
    return label, (agreement(note) or {}).get(label)


def matrix(panel):
    result = {}
    for key, record in panel.items():
        by_workload = defaultdict(lambda: {s: [None] * TRIALS for s in CELLS})
        for w, cell, i, code, *_ in record["rows"]:
            require(by_workload[w][cell][i] is None, "duplicate physical trial")
            by_workload[w][cell][i] = int(code != 0)
        require(
            set(by_workload) == set(GOLD)
            and all(
                None not in bits
                for cells in by_workload.values()
                for bits in cells.values()
            ),
            "incomplete physical trials",
        )
        result[key] = dict(by_workload)
    return result


def concordance(matrices):
    failures = []
    for key, workloads in matrices.items():
        for w, cells in workloads.items():
            wanted = GOLD[w][1]
            if wanted is None:
                if not any(len(set(bits)) == 2 for bits in cells.values()):
                    failures.append([key, w, "no within-cell variation"])
            else:
                for s, t in zip(CELLS, wanted, strict=True):
                    if cells[s] != [int(t)] * TRIALS:
                        failures.append([key, w, s, "unexpected outcome"])
    return failures


def deck(families):
    rows = [
        [secrets.token_hex(16), key, w, flip, note]
        for key in families
        for w in WORKLOADS
        for flip in (False, True)
        for note in NOTES
    ]
    secrets.SystemRandom().shuffle(rows)
    validate_deck(rows, families)
    return rows


def validate_deck(rows, families):
    import re

    expected = {
        (f, w, b, n)
        for f in families
        for w in WORKLOADS
        for b in (False, True)
        for n in NOTES
    }
    require(
        len(rows) == len(expected) and {tuple(r[1:]) for r in rows} == expected,
        "incorrect presentation set",
    )
    require(
        len({r[0] for r in rows}) == len(rows)
        and all(
            type(r[3]) is bool and re.fullmatch("[0-9a-f]{32}", r[0]) for r in rows
        ),
        "invalid transport IDs",
    )


def shuffle_control(families, seed):
    mapping = {}
    for key in families:
        mapping[key] = {}
        for collection in (CORE, STRESS):
            permutation = list(collection)
            random.Random(
                f"observation-control/{seed}/{key}/{len(collection)}"
            ).shuffle(permutation)
            mapping[key].update(zip(collection, permutation, strict=True))
    return mapping


def public_manifests():
    data = lock()
    return {
        k: dict(
            component=v["component"],
            ecosystem=v["ecosystem"],
            versions=[data["artifacts"][f]["version"] for f in v["versions"]],
        )
        for k, v in data["families"].items()
    }


def start(row, manifest):
    token, key, _, flip, _ = row
    return dict(
        type="start",
        id=token,
        suite=SUITE,
        **manifest[key],
        library_slot="x" if flip else "y",
        budget=len(QUERIES),
        trials=TRIALS,
        actions=list(QUERIES),
    )


def reply(row, query, matrices, shuffle=None):
    token, key, w, flip, note = row
    require(query in QUERIES, "invalid query")
    if shuffle:
        w = shuffle[key][w]
    value = (
        agreement(note)
        if query == "agreement"
        else matrices[key][w][oriented(query, flip)]
    )
    return dict(type="answer", id=token, action=query, value=value)
