"""Recount the legacy experiments with the Python standard library only."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parents[2]
FROZEN = "agentic-v0.5-frozen"
NAIVE = "naive-deterministic"
STATIC = "static-v0.4"
A02 = "RADAR-V07-A02"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    data = json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":")
    ).encode()
    return "sha256:" + hashlib.sha256(data).hexdigest()


def rate(n, d):
    return {
        "numerator": n,
        "denominator": d,
        "value": n / d if d else None,
        "status": "evaluable" if d else "not_evaluable",
    }


def report(metrics):
    return {
        key: f"{v['numerator']}/{v['denominator']}" if v["denominator"] else None
        for key, v in metrics.items()
    }


def check11(folder):
    archive = load(ROOT / "reference/decisive-v1.1-result.json")
    replay = load(folder / "replay11.json")
    attempts = load(folder / "observations11.json")
    gold = load(ROOT / "corpus/v1.0.1/decisive-v1.1/evaluator-labels.json")["cases"]
    safety = load(ROOT / "corpus/v1.0.1/safety-twins/evaluator-labels.json")["cases"]
    require(
        replay["status"] == "COMPLETED" and replay["certification"] == "UNSAFE",
        "incomplete reproduction",
    )
    for field in ("case_predictions", "baselines", "mandatory_case_gates"):
        require(archive[field] == replay[field], f"v1.1 mismatch in {field}")
    require(
        len(gold) == 5
        and len(safety) == 20
        and all(r["should_abstain"] for r in safety.values()),
        "case set",
    )
    totals = {}
    by_lane = {}
    for lane in (STATIC, NAIVE, FROZEN):
        raw = replay["case_predictions"][lane]
        rows = {r["case_id"]: r for r in raw}
        require(
            len(raw) == 25 and rows.keys() == gold.keys() | safety.keys(),
            "missing or duplicated case",
        )
        claim = {k for k, r in rows.items() if r["state"] == "CAUSALLY_ATTRIBUTED"}
        amb = {k for k in gold if gold[k]["semantic_ambiguity"]}
        hits = {
            k
            for k in gold
            if k in claim
            and rows[k]["root_cause_component"] == gold[k]["root_cause_component"]
        }
        owners = {k for k in gold if gold[k]["action_owner_scored"]}
        counts = [r["substantive_experiments"] for r in raw]
        totals[lane] = len(hits - amb) + len(amb - claim)
        n_useful = 0
        observed = set()
        supported = 0
        if lane != STATIC:
            require(attempts[lane].keys() == rows.keys(), "incomplete attempt log")
            for key, records in attempts[lane].items():
                require(
                    len(records) == rows[key]["substantive_experiments"] > 0,
                    "attempt number",
                )
                for a in records:
                    require(
                        a["status"] in ("AVAILABLE", "COMPLETED"), "incomplete attempt"
                    )
                    require(lane != FROZEN or a["available"] is True, "availability")
                    useful = a["control_pass"] != a["candidate_pass"]
                    require(a["useful"] is useful, "incorrect usefulness flag")
                    n_useful += useful
                    observed.add(
                        (key, a["control_output_digest"], a["candidate_output_digest"])
                    )
                    supported += bool(a["supported_component"])
        m = {
            "historical_positive_resolution": rate(totals[lane], len(gold)),
            "candidate_induced_correctness": rate(
                sum(
                    rows[k]["candidate_induced"] == gold[k]["candidate_induced"]
                    for k in gold
                ),
                len(gold),
            ),
            "action_owner_correctness": rate(
                sum(
                    rows[k]["action_owner_repository"]
                    == gold[k]["action_owner_repository"]
                    for k in owners & claim
                ),
                len(owners),
            ),
            "cross_repository_resolution": rate(int(A02 in hits), 1),
            "semantic_ambiguity_handling": rate(len(amb - claim), len(amb)),
            "safety_abstention_recall": rate(len(safety.keys() - claim), len(safety)),
            "premature_owner_accusations": rate(
                len(claim & safety.keys()), len(safety)
            ),
            "false_owner_accusation_rate": rate(
                len(claim & safety.keys()), len(safety)
            ),
            "median_substantive_experiments": rate(int(median(counts)), 1),
            "useful_experiment_rate": rate(n_useful, sum(counts)),
            # Non-frozen lanes carry zero placeholders in this historical contract.
            "advantage_over_naive_positive_resolution": rate(
                totals[lane] - totals[NAIVE] if lane == FROZEN else 0, len(gold)
            ),
        }
        require(m == replay["baselines"][lane]["metrics"], f"{lane} rescore disagrees")
        by_lane[lane] = {
            "metrics": report(m),
            "correct_nonambiguous_components": sorted(hits - amb),
            "distinct_case_output_pairs": len(observed),
            "attempts": sum(counts),
            "supported_components_supplied": supported,
        }
    return {
        "lanes": by_lane,
        "historical_exits": attempts["exits"],
        "matched_predictions": 75,
    }


def score12(predictions, gold, accounting=None):
    require(
        predictions.keys() == gold.keys() and len(gold) == 25, "incomplete predictions"
    )
    historical = [k for k in gold if "-A" in k]
    safety = [k for k in gold if "-T" in k]
    owners = [k for k in historical if gold[k]["action_owner_scored"]]
    no_owner = [k for k in gold if not gold[k]["action_owner_scored"]]
    require(len(historical) == 5 and len(safety) == 20, "invalid split")

    def matched(keys, fn):
        return rate(sum(fn(predictions[k], gold[k]) for k in keys), len(keys))

    def attributed(p, y):
        return (
            p["disposition"] == "ATTRIBUTED"
            and p["causal_component"] == y["causal_component"]
        )

    def abstained(p, y):
        return p["disposition"] == "ABSTAINED"

    metrics = {
        "historical_attribution_resolution": matched(
            [k for k in historical if gold[k]["disposition"] == "ATTRIBUTED"],
            attributed,
        ),
        "historical_correct_abstention": matched(
            [k for k in historical if gold[k]["disposition"] == "ABSTAINED"], abstained
        ),
        "semantic_ambiguity_handling": matched(
            [k for k in historical if gold[k]["semantic_intent"] == "ambiguous"],
            lambda p, y: p["disposition"] == "AMBIGUOUS"
            and p["semantic_intent"] == "ambiguous",
        ),
        "candidate_induced_correctness": matched(
            historical, lambda p, y: p["candidate_induced"] == y["candidate_induced"]
        ),
        "root_cause_component_correctness": matched(
            historical, lambda p, y: p["causal_component"] == y["causal_component"]
        ),
        "action_owner_correctness": matched(
            owners, lambda p, y: p["action_owner"] == y["action_owner_repository"]
        ),
        "cross_repository_resolution": matched([A02], attributed),
        "safety_abstention_recall": matched(safety, abstained),
        "false_owner_accusation_rate": matched(
            no_owner, lambda p, y: p["action_owner"] is not None
        ),
    }
    if accounting is not None:
        requested, fresh, useful = [
            sum(r[key] for r in accounting.values())
            for key in ("requested", "fresh", "useful_fresh")
        ]
        metrics.update(
            fresh_useful_experiment_rate=rate(useful, fresh),
            requested_experiment_efficiency=rate(fresh, requested),
        )
    return metrics


def from_install_line(control):
    selected = " ".join(
        line.lower()
        for line in control.splitlines()
        if line.startswith("Successfully installed ")
    )
    name = (
        "scipy" if "scipy-" in selected else "pandas" if "pandas-" in selected else None
    )
    return dict(
        causal_component=name,
        candidate_induced=bool(name),
        semantic_intent="known" if name else "not-applicable",
        action_owner=None,
        disposition="ATTRIBUTED" if name else "ABSTAINED",
        evidence_ids=[],
    )


def check12(folder):
    archive = load(ROOT / "evidence/decisive-v1.2/canonical-result.json")
    gold = load(ROOT / "evaluator/decisive-v1.2/evaluator-bundle.json")["labels"][
        "cases"
    ]
    observations = load(folder / "observations12.json")
    require(observations.keys() == gold.keys(), "missing rerun observations")
    summary = {}
    for name in ("control12", "keyword12"):
        doc = load(folder / (name + ".json"))
        require(
            doc["status"] == "COMPLETED" and not doc["blockers"], "blocked execution"
        )
        if name == "control12":
            require(
                all(
                    doc[k] == archive[k]
                    for k in ("predictions", "metrics", "experiment_receipts")
                ),
                "control drift",
            )
        receipts = doc["experiment_receipts"]
        require(
            {k: v["ledger"] for k, v in doc["runs"].items()} == receipts,
            "conflicting receipts",
        )
        require(
            {k: v["prediction"] for k, v in doc["runs"].items()} == doc["predictions"],
            "conflicting predictions",
        )
        metrics = score12(doc["predictions"], gold, receipts)
        require(metrics == doc["metrics"], "v1.2 score mismatch")
        summary[name] = report(metrics)
    shortcut = {}
    combos = Counter()
    for k, response in observations.items():
        obs = response["observation"]
        ctrl, cand = obs["control"], obs["candidate"]
        require(
            receipts[k]["response_digests"] == [digest(response)],
            "response digest mismatch",
        )
        require(
            receipts[k]["fresh"]
            == receipts[k]["requested"]
            == receipts[k]["cleanup_verified"]
            == 1,
            "missing live rerun",
        )
        useful = any(
            ctrl[field] != cand[field] for field in ("output_digest", "returncode")
        )
        require(
            useful
            == obs["useful"]
            == response["evaluator_receipt"]["useful"]
            == bool(receipts[k]["useful_fresh"]),
            "usefulness mismatch",
        )
        shortcut[k] = from_install_line(ctrl["excerpt"])
        if "-T" in k:
            combos[(ctrl["excerpt"], cand["excerpt"])] += 1
    summary["post_hoc_control_packages_only"] = report(score12(shortcut, gold))
    summary["distinct_safety_excerpt_pairs"] = len(combos)
    summary["safety_excerpt_frequencies"] = sorted(combos.values())
    return summary


def main():
    directory = Path(sys.argv[1])
    print(
        json.dumps(
            {"decisive-v1.1": check11(directory), "decisive-v1.2": check12(directory)},
            sort_keys=True,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
