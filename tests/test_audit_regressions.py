"""Regression cases for public v1.1 and v1.2 accounting."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from radar_bench import cli, result_contract, v1_2 as v12
from radar_bench.errors import ValidationError
from radar_bench.execution import canonical

ROOT = Path(__file__).resolve().parents[1]
FROZEN = "agentic-v0.5-frozen"


def read(path: str) -> dict[str, Any]:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def result12() -> dict[str, Any]:
    return read("evidence/decisive-v1.2/canonical-result.json")


def test_v12_emitted_counts_are_pooled_without_double_counting() -> None:
    labels = read("evaluator/decisive-v1.2/evaluator-bundle.json")["labels"]["cases"]
    runs = result12()["runs"]
    first = v12.ExperimentLedger()
    first.attempts = [
        dict(
            requested=True,
            valid=True,
            available=True,
            fresh=True,
            useful=useful,
            executor_calls=1,
            cache_hit=False,
            reused=False,
            unsupported=False,
            cleanup_verified=True,
        )
        for useful in (True, False)
    ]
    first.reject({}, "UNSUPPORTED_EXPERIMENT")
    runs["RADAR-V07-A01"]["ledger"] = first.summary()
    runs["RADAR-V07-A02"]["ledger"] = dict(requested=1, fresh=1, useful_fresh=1)
    summary = v12.score_v12(labels, runs)["metrics"]
    assert summary["fresh_useful_experiment_rate"] == v12._metric(2, 3)
    assert summary["requested_experiment_efficiency"] == v12._metric(3, 4)
    for ledger in (
        {"attempts": first.attempts},
        dict(first.summary(), attempts=first.attempts),
    ):
        runs["RADAR-V07-A01"]["ledger"] = ledger
        assert v12.score_v12(labels, runs)["metrics"] == summary


@pytest.mark.parametrize(
    "ledger",
    [
        {"requested": 0, "fresh": 1, "useful_fresh": 1},
        {"requested": 1, "fresh": 1, "useful_fresh": True},
        {"requested": 1, "fresh": 0, "useful_fresh": 0, "attempts": []},
        {"requested": 1, "fresh": 1},
        {
            "requested": 1,
            "fresh": 1,
            "useful_fresh": 1,
            "requested_experiment_efficiency": v12._metric(0, 0),
        },
    ],
)
def test_bad_experiment_counts_are_rejected(ledger: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        v12._experiment_counts({"ledger": ledger})


def test_published_results_remain_valid() -> None:
    result_contract.validate_result_document(
        read("reference/decisive-v1.1-result.json"), ROOT
    )
    assert v12.validate_v12_result_document(result12(), ROOT) == []


@pytest.mark.parametrize(
    "change", ["ratio", "count", "prediction", "receipt", "summary"]
)
def test_verify_rejects_conflicting_results(change: str) -> None:
    doc = result12()
    key = "RADAR-V07-A01"
    metric = doc["metrics"]["safety_abstention_recall"]
    if change == "ratio":
        metric["value"] = 0.5
    elif change == "count":
        metric.update(numerator=19, value=0.95)
    elif change == "prediction":
        doc["predictions"][key]["candidate_induced"] = True
    elif change == "receipt":
        doc["experiment_receipts"][key]["requested"] = 1
    else:
        doc["experiment_receipts"][key] = doc["runs"][key]["ledger"] = {
            "requested": 1,
            "fresh": 1,
            "useful_fresh": 0,
        }
    assert v12.validate_v12_result_document(doc, ROOT)


def test_v11_consistent_ratio_inconsistent_with_predictions() -> None:
    doc = read("reference/decisive-v1.1-result.json")
    metric = doc["baselines"][FROZEN]["metrics"]["safety_abstention_recall"]
    metric.update(numerator=19, value=0.95)
    with pytest.raises(ValidationError):
        result_contract.validate_result_document(doc, ROOT)


@pytest.mark.parametrize(
    "change", ["empty", "missing", "duplicate", "error", "bad_terminal"]
)
def test_incomplete_execution_gets_no_credit(change: str) -> None:
    cases = [
        {"case_id": key, "episode_id": str(i)} for i, key in enumerate(v12.ALL_CASE_IDS)
    ]
    runs = [
        dict(
            item,
            run={
                "terminal": {"state": "BOUNDED_INCONCLUSIVE"},
                "attempts": [{"response": {"status": "COMPLETED"}}],
            },
        )
        for item in cases
    ]
    raw = {"cases": cases, "lanes": {FROZEN: {"runs": runs}}}
    assert (
        canonical.score_canonical_lanes(ROOT, raw)["lanes"][FROZEN]["status"]
        == "EXECUTED"
    )
    if change == "empty":
        runs.clear()
    elif change == "missing":
        runs.pop()
    elif change == "duplicate":
        runs.append(runs[-1])
    elif change == "error":
        runs[-1]["run"]["attempts"][0]["response"]["status"] = "EXECUTION_ERROR"
    else:
        runs[0]["run"]["terminal"] = {}
    scored = canonical.score_canonical_lanes(ROOT, raw)["lanes"][FROZEN]
    assert scored["status"] == "BLOCKED"
    assert all(m["value"] is None for m in scored["metrics"].values())


def test_opt_in_v12_budget() -> None:
    args = cli.build_parser().parse_args(
        [
            "evaluate",
            "--suite",
            "decisive-v1.2",
            "--candidate-timeout-seconds",
            "1800",
        ]
    )
    assert args.candidate_timeout_seconds == 1800
    with pytest.raises(SystemExit):
        cli.build_parser().parse_args(
            ["evaluate", "--suite", "decisive-v1.2", "--candidate-timeout-seconds", "0"]
        )


def test_blocked_decision_and_certification_do_not_assert_success() -> None:
    result = result_contract.build_result(ROOT, raw=None, audit={}, platform={})
    result_contract.validate_result_document(result, ROOT)
    assert result["decision"]["executable_causal_safety"] == "NOT_EVALUATED"
    assert result["certification"] == "INCONCLUSIVE"
    for extra in (
        {"decision": result_contract._ARCHIVED_DECISION},
        {"certification": "SAFE"},
        {"baselines": read("reference/decisive-v1.1-result.json")["baselines"]},
    ):
        with pytest.raises(ValidationError):
            result_contract.validate_result_document({**result, **extra}, ROOT)


def test_current_interpretation_reflects_observations_and_failed_gate() -> None:
    result = read("reference/decisive-v1.1-result.json")
    gates = result["mandatory_case_gates"]
    result["decision"] = result_contract._decision(True, gates, result["baselines"])
    assert result["decision"]["executable_causal_safety"] == "ABSTENTIONS_ONLY"
    result_contract.validate_result_document(result, ROOT)
    gates["scikit-learn-30512-resolves-to-scipy"] = True
    assert (
        result_contract._decision(True, gates, result["baselines"])[
            "agentic_causal_investigation"
        ]
        == "REQUIRES_REVIEW"
    )
    with pytest.raises(ValidationError):
        result_contract.validate_result_document(result, ROOT)


@pytest.mark.parametrize(
    "field",
    [
        "availability",
        "status",
        "case_ids",
        "static_calls",
        "attempts",
        "gates",
        "advantage",
    ],
)
def test_dynamic_execution_and_reference_checks(field: str) -> None:
    doc = read("reference/decisive-v1.1-result.json")
    row = doc["case_predictions"][FROZEN][0]
    if field == "availability":
        row["state"] = "BLOCKED"
    elif field == "status":
        doc["baselines"][FROZEN]["status"] = "BLOCKED"
    elif field == "case_ids":
        row["case_id"] = "not-a-case"
    elif field == "static_calls":
        doc["case_predictions"]["static-v0.4"][0]["substantive_experiments"] = 1
    elif field == "attempts":
        row["substantive_experiments"] = 0
    elif field == "gates":
        doc["mandatory_case_gates"]["pandas-45601-keeps-semantic-ambiguity-open"] = (
            False
        )
    else:
        doc["baselines"][FROZEN]["metrics"][
            "advantage_over_naive_positive_resolution"
        ].update(numerator=-1, value=-0.2)
    with pytest.raises(ValidationError):
        result_contract.validate_result_document(doc, ROOT)


def test_signed_difference_can_be_negative() -> None:
    doc = read("reference/decisive-v1.1-result.json")
    # Two correct claims in the comparator yield a -1/5 frozen advantage.
    labels = read("corpus/v1.0.1/decisive-v1.1/evaluator-labels.json")["cases"]
    comparator = "naive-deterministic"
    for index in (0, 3):
        row = doc["case_predictions"][comparator][index]
        row["root_cause_component"] = labels[row["case_id"]]["root_cause_component"]
    doc["baselines"][comparator]["metrics"]["historical_positive_resolution"].update(
        numerator=2, value=0.4
    )
    doc["baselines"][FROZEN]["metrics"][
        "advantage_over_naive_positive_resolution"
    ].update(numerator=-1, value=-0.2)
    doc["decision"] = result_contract._decision(
        True, doc["mandatory_case_gates"], doc["baselines"]
    )
    doc["status"] = "DRIFT"
    result_contract.validate_result_document(doc, ROOT)


def test_protocol_receipt_complete_and_bound_to_observation() -> None:
    ledger = v12.ExperimentLedger()
    reply = {
        "status": "OBSERVED_FAILURE",
        "observation": {"code": 1},
        "evaluator_receipt": {
            "fresh": True,
            "available": True,
            "cleanup_verified": True,
            "useful": True,
        },
    }
    ledger.run(
        {"capability": "rerun", "parameters": {}, "request_id": "id"}, lambda _: reply
    )
    receipt = ledger.summary()
    assert v12._completed_counts(receipt) == (1, 1, 1)
    assert receipt["response_digests"] == [v12.canonical_digest(reply)]
    for extra in (
        {"response_digests": []},
        {"response_digests": ["nondigest"]},
        {"unavailable": 1},
        {"cache_hits": 1},
        {"available": True},
        {"valid": -1},
        {"unsupported": 1},
        {"cleanup_verified": 0},
        {"executor_calls": 0},
        {"max_experiments": 4},
        {"budget_exhausted": True},
        {"extra_field": 10},
    ):
        with pytest.raises(ValueError):
            v12._completed_counts({**receipt, **extra})


@pytest.mark.parametrize(
    "field", ["digest", "provenance", "ledger", "decision", "cleanup", "owner"]
)
def test_verify_rejects_receipt_inconsistencies(field: str) -> None:
    doc = result12()
    key = v12.HISTORICAL_IDS[0]
    if field == "digest":
        doc["source_provenance"]["evaluator_bundle"] = doc[
            "evaluator_bundle_digest"
        ] = "sha256:" + "f" * 64
    elif field == "provenance":
        doc["source_provenance"]["runtime"] = "sha256:" + "f" * 64
    elif field == "ledger":
        doc["experiment_receipts"][key] = doc["runs"][key]["ledger"] = {}
    elif field == "decision":
        doc["decision"] = "BLOCKED"
    elif field == "cleanup":
        doc["cleanup_status"]["errors"] = ["cleanup failed"]
    else:
        doc["predictions"][key]["action_owner"] = doc["runs"][key]["prediction"][
            "action_owner"
        ] = "pandas"
    assert v12.validate_v12_result_document(doc, ROOT)


def test_solvability_receipts_are_linked_to_predictions() -> None:
    candidate = v12.candidate_bundle_audit(ROOT)
    evidence = read("evidence/decisive-v1.2/solvability-reference.json")
    check = v12._validate_solvability_reference
    assert check(ROOT, candidate, evidence) == []
    receipt = evidence["receipts"][0]
    receipt["response_digest"] = "sha256:" + "0" * 64
    assert check(ROOT, candidate, evidence)
    evidence["raw_predictions"][0]["experiment_response_digest"] = receipt[
        "response_digest"
    ]
    assert check(ROOT, candidate, evidence) == []
    receipt["episode_id"] = "another"
    assert check(ROOT, candidate, evidence)


def test_docker_launch_failures_are_incomplete() -> None:
    from types import SimpleNamespace
    from radar_bench.v12_executor import V12ExperimentExecutor

    for code in (None, -1, 0, 1, 125, 126, 127, 139):
        capture = SimpleNamespace(
            returncode=code,
            timed_out=False,
            output_limit_exceeded=False,
            cleanup_error=None,
        )
        assert V12ExperimentExecutor._capture_is_complete(capture) == (
            code in (0, 1, 139)
        )


def test_invalid_supplied_evaluator_is_a_validation_failure(tmp_path: Path) -> None:
    assert (
        cli.main(
            [
                "validate",
                "--suite",
                v12.V12_SUITE_ID,
                "--evaluator-bundle",
                str(tmp_path / "missing"),
            ]
        )
        == cli.EXIT_INVALID
    )


@pytest.mark.parametrize("error", ["prediction", "ledger", "receipt", "cleanup"])
def test_v12_unfinished_run_yields_no_credit(
    error: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Fake:
        docker_isolated = True

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        def run(
            self, packets: list[v12.CandidatePacket], **kwargs: Any
        ) -> dict[str, Any]:
            predictions = {
                packet.episode_id: dict(
                    result12()["predictions"][v12.HISTORICAL_IDS[0]]
                )
                for packet in packets
            }
            ledgers = {key: v12.ExperimentLedger().summary() for key in predictions}
            key = packets[0].episode_id
            if error == "prediction":
                del predictions[key]
            if error == "ledger":
                del ledgers[key]
            if error == "receipt":
                ledgers[key] = {}
            return {
                "status": "COMPLETED",
                "network_denied": True,
                "predictions": predictions,
                "ledgers": ledgers,
                "errors": ["CANDIDATE_CONTAINER_CLEANUP_FAILED"]
                if error == "cleanup"
                else [],
            }

    monkeypatch.setattr(v12, "ExternalCandidateProtocol", Fake)
    result = v12.evaluate_v12(ROOT, candidate_image="mock", candidate_argv=["cmd"])
    assert (
        result["status"] == "BLOCKED" and result["blockers"] and "metrics" not in result
    )


def test_public_replications_are_consistent_with_their_observations() -> None:
    from scripts.replication.check import check11, check12
    import hashlib

    folder = ROOT / "evidence/correction-2026"
    for line in (folder / "SHA256SUMS").read_text().splitlines():
        checksum, name = line.split()
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == checksum
    recount = read("evidence/correction-2026/recount.json")
    assert check11(folder) == recount["decisive-v1.1"]
    assert check12(folder) == recount["decisive-v1.2"]
    result_contract.validate_result_document(
        read("evidence/correction-2026/replay11.json"), ROOT
    )
    for name in ("control12", "keyword12"):
        assert not v12.validate_v12_result_document(
            read(f"evidence/correction-2026/{name}.json"), ROOT
        )
    assert not v12._validate_solvability_reference(
        ROOT,
        v12.candidate_bundle_audit(ROOT),
        read("evidence/correction-2026/solvability-replay.json"),
    )
