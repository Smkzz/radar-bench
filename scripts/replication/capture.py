"""Re-run the published policies from a source checkout and save auditable observations.

Run once per suite. Recording wraps the host return values only. Nothing here
injects evidence, predictions or requests into the original investigator.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from unittest.mock import patch

from radar_bench import release, v1_2, v12_executor
from scripts.run_candidate_only_reference import CANDIDATE_PROGRAM, DEFAULT_IMAGE
from scripts.run_protocol_smoke import CANDIDATE_PROGRAM as SMOKE_PROGRAM

ROOT = Path(__file__).resolve().parents[2]


def save(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as file:
        json.dump(value, file, sort_keys=True, indent=2, allow_nan=False)
        file.write("\n")


def legacy11(artifacts: Path, destination: Path) -> None:
    observations = {}
    original_run = release.CanonicalHarness.run

    def record(harness, runtime):
        raw = original_run(harness, runtime)
        if raw["status"] == "COMPLETED":
            observations["exits"] = {
                item["case_id"]: [
                    item["sides"][s]["returncode"] for s in ("control", "candidate")
                ]
                for item in runtime["cases"]
            }
            for lane, data in raw["lanes"].items():
                if "runs" in data:
                    observations[lane] = {
                        row["case_id"]: [
                            {
                                "request": attempt["request"].get(
                                    "type", attempt["request"].get("capability")
                                ),
                                "status": attempt["response"]["status"],
                                "available": attempt.get("available"),
                                "useful": attempt["useful"],
                                "supported_component": attempt["response"][
                                    "result"
                                ].get("supported_component"),
                                **attempt["response"]["observations"],
                            }
                            for attempt in row["run"]["attempts"]
                        ]
                        for row in data["runs"]
                    }
        return raw

    with patch.object(release.CanonicalHarness, "run", record):
        result = release.evaluate_decisive_suite(ROOT, artifact_root=artifacts)
    save(destination / "replay11.json", result)
    save(destination / "observations11.json", observations)
    if result["status"] != "COMPLETED":
        raise SystemExit(result["status"])


def legacy12(artifacts: Path, destination: Path) -> None:
    responses = {}
    original_execute = v12_executor.V12ExperimentExecutor.__call__

    def record(executor, episode, request):
        result = original_execute(executor, episode, request)
        case = executor.episode_to_case[episode]
        if case in responses:
            raise RuntimeError(
                "The reference strategy must request exactly one rerun per case"
            )
        responses[case] = result
        return result

    def run(program):
        return v1_2.evaluate_v12(
            ROOT,
            candidate_timeout_seconds=1800,
            candidate_image=DEFAULT_IMAGE,
            candidate_argv=["python", "-u", "-c", program],
            artifact_root=artifacts,
            evaluator_bundle_path=ROOT / v1_2.V12_EVALUATOR_BUNDLE_RELATIVE,
        )

    # The control reproduces the archived behavior. No claim is made about
    # the exact source of the historical all-abstaining program.
    abstain = run(SMOKE_PROGRAM.replace("requested = False", "requested = True"))
    save(destination / "control12.json", abstain)
    if abstain["status"] != "COMPLETED":
        raise SystemExit(abstain["blockers"])
    with patch.object(v12_executor.V12ExperimentExecutor, "__call__", record):
        keyword = run(CANDIDATE_PROGRAM)
    save(destination / "keyword12.json", keyword)
    save(destination / "observations12.json", responses)
    if keyword["status"] != "COMPLETED":
        raise SystemExit(keyword["blockers"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=["decisive-v1.1", "decisive-v1.2"])
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    (legacy11 if args.suite == "decisive-v1.1" else legacy12)(
        args.artifacts.resolve(), args.destination
    )
    print(args.suite, "COMPLETED")


if __name__ == "__main__":
    main()
