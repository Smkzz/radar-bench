# Radar Bench

[![CI](https://github.com/Smkzz/radar-bench/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Smkzz/radar-bench/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Smkzz/radar-bench)](https://github.com/Smkzz/radar-bench/releases/latest)
[![Python 3.11–3.13](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-blue)](pyproject.toml)
[![Code license: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue)](LICENSE)
[![Data license: CC BY 4.0](https://img.shields.io/badge/data-CC%20BY%204.0-blue)](DATA_LICENSE.md)

> **[Correction to the research findings](docs/CORRECTION.md) · 29 December 2026**
> The historical investigator identified **0/4** components. Its adapters supplied
> no supported component, so 20/20 abstentions provide no evidence of selective
> attribution. The [public notice](https://github.com/Smkzz/radar-bench/issues/24)
> also covers the v1.2 request-counting bug. Use this checkout for the fixes.
> Historical release downloads remain unchanged.

A deployment changed the client, a dependency and the operating context.
The old system passes and the new one fails. Which change can you isolate,
and what evidence would justify routing the incident?

## Radar Bench 2.1 · research suite

**Four carefully chosen tests matched the full eight on the designed
cases.** Both identified all 80 core patterns across eight library
families. The choice of cells matters. Requiring both deployment endpoints
within a fixed four-test budget limited the original comparator to 56/80.
In a separate exercise with real Python packages, the shorter unrestricted
rule gave the correct three-way answer in 24/24 comparisons while predicting
32 of the 96 unobserved configurations incorrectly.

The [intervention study](radar_v2/README.md) runs each combination of
three switches. Investigators choose which observations to request.
An answer can identify a failure pattern without naming a sole component.
A separate service agreement controls routing to a fictional desk.

**What changed.** The [first study](evidence/interventions-v2.0/README.md)
failed an integrity check. A client assumed a library option was on by
default. We preserved both acquisitions, [specified one repair](docs/MARKED_AMENDMENT.md)
and reran all 12,480 process trials. Both corrected acquisitions met the
controlled checks. The benchmark cannot establish production accuracy or
the identity of a responsible maintainer. The original decision to stop
the product stands.

| Question | Where to start |
|---|---|
| What worked and what failed? | [Results and critical review](docs/INTERVENTION_RESULTS.md) and [evidence](evidence/interventions-v2.1/README.md) |
| What did the study promise to test? | [Original plan](radar_v2/PROTOCOL-2.0.md), [revision](radar_v2/PROTOCOL.md) and [study record](docs/STUDY_RECORD.md) |
| Could fewer experiments work? | [Fixed and adaptive designs](docs/INTERVENTION_SENSITIVITY.md) and [when to stop](docs/SINGLE_TRIGGER.md) |
| Does it work on real releases? | [Paired Python packages](docs/PAIRED_RESULTS.md), [year-end TypeScript checks](docs/CALENDAR_RESULTS.md) and [historical recovery](docs/HISTORICAL_RESULTS.md) |
| How can I evaluate my own investigator? | [JSONL interface and example](radar_v2/INTERFACE.md) |

Use Python 3.11–3.13 from the repository root. These commands use the
standard library. Open the resulting HTML locally to inspect individual
decisions. Use a fresh output filename. See the [reproduction guide](radar_v2/README.md)
for new measurements and model training.

```bash
python -m radar_v2 describe
python -m scripts.replication.records verify
python -m scripts.replication.explorer radar-explorer.html
```

The eight primary release transitions are real. The surrounding workloads,
contexts, agreements and intended patterns are constructed. Five historical
incidents are reported separately. None of the panels is a random sample
of production incidents. The design and expected answers are public.
There are no hidden tests.

## Legacy package and decisive suites

The installable CLI covers five historical cases and twenty constructed
safety scenarios. It preserves the original product's negative result.
Read the [benchmark card](BENCHMARK.md) and [limitations](docs/LIMITATIONS.md)
alongside any scores. The earlier label semantics and metrics differ across
suites. An investigator that always abstains can avoid every false accusation.

**Package release: 1.1.1. Current suite: decisive-v1.2.** These identifiers
describe the distributed Python package. The 2.1 research suite runs from
source as a separate module.

| Identifier | Current value | Meaning |
| --- | --- | --- |
| Python package and release tag | `1.1.1` / `v1.1.1` | Installable CLI, packaging, and release engineering; matches `pyproject.toml`, `radar-bench --version`, and `CITATION.cff` |
| Current package suite | `decisive-v1.2` | Candidate/evaluator separation and the external `1.2-jsonl` protocol |
| Current suite contract | `1.1.0` | Immutable corpus contract; also the v1.2 result's `release_version`, not the installed package version |
| Historical reference suite | `decisive-v1.1` | Preserved regression contract, cases, baselines, and original negative conclusion |

`radar-bench list-suites` reports package and suite-contract versions separately.
The v1.2 protocol adds opaque per-run episode IDs, fail-closed external JSONL
input, fresh experiment accounting, and candidate/evaluator separation.
The underlying cases are shared. Compared with decisive-v1.1, decisive-v1.2
changes label semantics, eligible owners and scoring denominators. The
v1.1.1 package release preserves the v1.1.0 package's suite contract.
See [Scoring](docs/SCORING.md) for the differences.
Documentation improvements on `main` do not rewrite published tags or assets.
Use the exact tag and matching release assets for scientific reproduction.

## Try it: install, write a result, verify it

**Requirements:** Python 3.11–3.13. The commands below use a Linux/WSL shell,
`curl`, and `sha256sum`. This first example needs **no Docker, candidate image,
API key, or external benchmark artifacts**. Network access is used only to
download the wheel; installation and the smoke evaluation below are offline.

### 1. Install the verified release wheel

Run in a new directory, **outside any Radar source checkout**. The digest below
is for the published v1.1.1 wheel, not a wheel rebuilt from today's `main`.

```sh
mkdir radar-demo
cd radar-demo
curl --fail --location --output radar_bench-1.1.1-py3-none-any.whl \
  https://github.com/Smkzz/radar-bench/releases/download/v1.1.1/radar_bench-1.1.1-py3-none-any.whl
printf '%s  %s\n' \
  24895de5cc8202a595a0a541188b93d389b5df848787fab2e1ddfe7423118240 \
  radar_bench-1.1.1-py3-none-any.whl | sha256sum --check --strict
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps ./radar_bench-1.1.1-py3-none-any.whl
.venv/bin/radar-bench --version
.venv/bin/radar-bench doctor
.venv/bin/radar-bench list-suites
```

The checksum command must report `OK`; `--version` prints `1.1.1`. `doctor`
reports installation details and runtime requirements; it is not a Docker
readiness or isolation certificate. Checksums establish byte integrity, not
independent trust in the publisher. The release also supplies `SHA256SUMS` and
`SOURCE-PROVENANCE.json`; [the full quickstart](docs/QUICKSTART.md) covers the
matching source, evaluator asset, and provenance checks.

On Windows, create the environment with `python -m venv .venv`, use
`.venv\Scripts\python.exe` and `.venv\Scripts\radar-bench.exe`, and verify the
wheel with `Get-FileHash -Algorithm SHA256` against the digest above. Full
benchmark execution still requires a Linux/x86-64 Docker engine.

### 2. Exercise the fail-closed path

<!-- readme-smoke-command -->
```sh
status=0
.venv/bin/radar-bench evaluate --suite decisive-v1.2 --output result.json || status=$?
test "$status" -eq 4
.venv/bin/radar-bench verify-results result.json
```

This intentionally incomplete evaluation writes a real `result.json`, then
verifies it. Exit code **4 is expected**: the installed wheel deliberately lacks
the source checkout's candidate-only solvability receipt. No candidate runs and
no score is produced. Selected fields from `result.json` are:

<!-- readme-smoke-result -->
```json
{
  "schema_version": "1.2-jsonl",
  "suite_id": "decisive-v1.2",
  "status": "BLOCKED",
  "blockers": ["BLOCKED_INFORMATION_SUFFICIENCY"],
  "network_used": false,
  "candidate_gold_visible": false,
  "candidate_repository_visible": false
}
```

The verifier exits **0** and prints:

<!-- readme-smoke-verification -->
```json
{
  "status": "BLOCKED",
  "suite_id": "decisive-v1.2",
  "valid": true
}
```

**`valid: true` means the receipt satisfies the result contract, not that the
investigator succeeded.** This smoke test demonstrates the complete
command → result file → verification path without claiming a scientific run.

## Run a full evaluation

Use a disposable Linux/x86-64 machine or VM with Docker. For the corrected
evaluation, install this source checkout with `python -m pip install --no-deps .`
and run from it. Follow the [quickstart](docs/QUICKSTART.md) to prepare external
inputs. The corrected CLI budgets 1,800 seconds across all candidate requests.
Use `--candidate-timeout-seconds` to override it. A wheel-only installation cannot provide the
source-side solvability evidence needed for a full run.

Supply your own digest-pinned candidate image implementing the
[JSONL candidate protocol](src/radar_bench/v1_2.py) and its [message schemas](schema/). The image and
artifact paths below are placeholders, not a bundled attribution agent:

```sh
radar-bench artifacts fetch --suite decisive-v1.2 --output-root <artifact-root>
radar-bench artifacts verify --suite decisive-v1.2 --artifact-root <artifact-root>
radar-bench evaluate --suite decisive-v1.2 --artifact-root <artifact-root> \
  --candidate-image registry.example/candidate@sha256:<64-hex-digest> \
  --candidate-argv radar-agent \
  --evaluator-bundle radar-bench-decisive-v1.2-evaluator.json \
  --output result.json
radar-bench verify-results result.json
```

`radar-agent` stands for the executable inside your candidate image. It must
already speak `1.2-jsonl`; configure any candidate-specific flags in an in-image
wrapper. Radar's CLI does not forward an arbitrary `--protocol` flag through
`--candidate-argv`. Do not mount the source checkout or evaluator asset into the
candidate container.

Acquisition may use the network. Evaluation must be **`network-denied`**. A
result is `COMPLETED` only with the required execution and isolation evidence;
missing artifacts, platform support, or a reproducible runtime remain `BLOCKED`.
CLI exit codes are `0` for command success, `2` for invalid input/validation, and
`4` for blocked execution or unavailable external requirements. A completed
execution can still have an unfavorable scientific decision.

For the preserved historical regression, after preparing its external inputs:

```sh
radar-bench artifacts fetch --suite decisive-v1.1 --output-root <artifact-root>
radar-bench artifacts verify --suite decisive-v1.1 --artifact-root <artifact-root>
radar-bench evaluate --suite decisive-v1.1 --artifact-root <artifact-root> --output result.json
radar-bench verify-results result.json
```

If all required historical inputs execute, the frozen reference's expected
completed scientific status is **`UNSAFE`**. A reference file is never substituted
for a fresh execution. To inspect an existing receipt without rerunning code,
use `radar-bench verify-results reference/decisive-v1.1-result.json` in the source
checkout; this checks the retained result, not a new investigation.

## Architecture and evidence flow

```mermaid
flowchart TD
    corpus["Versioned corpus and runtime recipes"] --> host["Host-side evaluator and experiment executor"]
    artifacts["External artifacts: acquired, then verified"] --> host
    gold["Evaluator-only labels and gold"] --> host
    candidate_data["Candidate-visible evidence contract"] --> host
    subgraph sandbox["Bounded candidate container: network denied"]
        candidate["Your investigator: JSONL stdin/stdout"]
    end
    host -->|"Opaque episode IDs, observations, experiment results"| candidate
    candidate -->|"Experiment requests and predictions"| host
    host --> receipt["result.json: execution evidence, blockers or outcomes"]
    receipt --> verifier["verify-results: strict contract validation"]
```

The host supplies only candidate-visible observations; labels and scoring stay
with the evaluator. Requested experiments run through the bounded executor.
The evaluator bundle is **never included in the wheel or sdist and never mounted
into the candidate container**. Repository visibility is not the same as runtime
access control: the gold is publicly available, so memorization remains a
limitation. See [the threat model](docs/THREAT_MODEL.md).

## Research result and limitations

The earlier statement that the experiment validated causal safety is
withdrawn. The original product decision stands
(`AUTONOMOUS_ATTRIBUTION_MVP = DO_NOT_BUILD`). In decisive-v1.1
the deterministic investigator requires a supported component from its adapter,
which supplies none. All attribution attempts therefore end without a claim.
The investigator earned one point by withholding a claim on A03 and identified
zero of the other four components. Its 20/20 safety score alone cannot
establish selective attribution ability. The different v1.2 canonical receipt
records a candidate that abstained throughout and requested no experiments.
The suite is concentrated in Python/pandas, has limited
cross-repository coverage, uses constructed safety cases, exposes public gold,
and has no hidden tests. Do not generalize it to other ecosystems or production
triage without separate validation. The benchmark does not provide automatic
fixes, GitHub comments, issue creation, SaaS tenancy, or external inference.
Read [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for the full scope.

## Repository layout

| Path | Responsibility |
| --- | --- |
| `src/radar_bench/` | CLI, execution controls, result validation, and candidate-safe package resources |
| `candidate/decisive-v1.2/` | Current candidate-visible contract |
| `evaluator/decisive-v1.2/` | Evaluator-only source, distributed separately from the wheel |
| `corpus/v1.1.0/decisive-v1.2/` | Immutable current suite definition |
| `corpus/v1.0.1/` | Historical reproducers and runtime fixtures still used by the current suite |
| `baselines/` and `reference/` | Frozen reference behavior and negative results |
| `evidence/` | Retained scientific and provenance receipts |
| `tests/`, `scripts/`, and `docs/` | Regression tests, release checks, and operating documentation |

Historical folders are intentional reproducibility inputs, not obsolete copies.

## Development and maintenance

Use the transitive, hash-pinned development lock; the installed benchmark itself
has no third-party Python runtime dependencies:

```sh
python -m pip install --require-hashes -r requirements-dev.lock
python -m pip install --no-deps .
python -m pytest -q
python scripts/check_public_state.py
python scripts/check_links.py
```

[CONTRIBUTING.md](CONTRIBUTING.md) documents the full coverage, lint, type,
security, package, and protocol gates. Documentation regression tests exercise
the README smoke path, its expected JSON, command syntax, and version/metadata
alignment so these examples do not silently drift.

## Security, support, and citation

The benchmark executes third-party historical code and downloaded archives.
Use a disposable machine, review inputs, keep credentials outside the workspace,
and do not add mounts or network access. Docker controls are defense in depth,
not a guarantee of multi-tenant isolation. Report sensitive vulnerabilities via
[private GitHub Security Advisories](https://github.com/Smkzz/radar-bench/security/advisories/new),
not a public issue; see [SECURITY.md](SECURITY.md).

Questions and reproducibility help belong in the
[support issue form](https://github.com/Smkzz/radar-bench/issues/new?template=support.yml).
Use [CITATION.cff](CITATION.cff) to cite the exact release and the upstream case
sources used. Contributions must preserve candidate/gold separation, frozen
evidence, and the stated limitations.

## License

Code and documentation are **Apache-2.0**. Benchmark metadata, labels,
annotations, and constructed safety twins are **CC BY 4.0**. See
[LICENSES.md](LICENSES.md), [DATA_LICENSE.md](DATA_LICENSE.md), and [NOTICE](NOTICE).
