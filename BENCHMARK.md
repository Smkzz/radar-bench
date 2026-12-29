# Benchmark card

## Purpose

Radar Bench evaluates how an investigator responds to a downstream failure.
The legacy suites have important limitations in the evidence supplied and
the attribution paths available. See the [research correction](docs/CORRECTION.md)
before interpreting the historical results.

## Research suite · interventions-v2.1

| Field | Definition |
|---|---|
| Distribution | [Source checkout](radar_v2/README.md) with its own CLI, data, procedure and identifiers |
| Unit | One 2 × 2 × 2 table of observed failure responses per workload and library. Five fresh processes per cell |
| Primary sample | Eight purposefully selected release boundaries, split evenly between Python and JavaScript. Ten designed workloads and two challenges each |
| Secondary evidence | Five previously exposed incidents, a compact classifier and a separate [paired-release study](radar_transfer/PROTOCOL.md) |
| Target | Observed response patterns, selective naming of a component and routing under an explicit fictional agreement |
| Evidence | One vector of five binary observations per requested cell. A separate agreement query can return no assignment |
| Replication | Two acquisition orders and intermittent draw schedules. Paired slot swaps and card variants never count as additional incidents |
| Scope | Controlled discrimination and finite remeasurement. No repair correctness, human ownership, deployability or population estimate |

Read the [corrected protocol](radar_v2/PROTOCOL.md), [blocked 2.0 study](docs/MARKED_AMENDMENT.md), [runtime amendment](docs/INTERVENTION_RUNTIME.md)
and [additional design checks](docs/INTERVENTION_SENSITIVITY.md). The reference
investigators receive the relation vocabulary in advance. The full design is
a positive control. A high score can arise from recognizing a small fixed
set of signatures. See [the stopping bound](docs/SINGLE_TRIGGER.md).

## Current package suite

The current package suite is `decisive-v1.2`: five historical executable cases
and twenty constructed executable safety twins. It uses Docker Linux/x86-64 with
evaluation networking denied. Historical wheelhouses are external,
`RECONSTRUCT_ONLY` inputs. The package version is `1.1.1`; the v1.2 suite
contract remains the immutable `1.1.0` contract for the released archive. The corrected checkout
repairs scoring and verification without changing the historical cases.

`decisive-v1.1` is the preserved corrected historical reference suite. It keeps
the five sealed cases, frozen `v0.4`/`v0.5` baselines, and the canonical negative
result available for regression verification.

## Lanes and scoring

The reference suite runs three immutable lanes:

1. `static-v0.4`
2. `naive-deterministic`
3. `agentic-v0.5-frozen`

The strict result schema records each numerator, denominator, and evaluability
status. Action-owner metrics use eligible labels only. Useful-experiment rate
uses executed attempts. The mandatory case gates are the SciPy-side resolution
for scikit-learn #30512 and unresolved semantic intent for pandas #45601.

The v1.2 host validates and reads the evaluator bundle before starting the
candidate. It sends candidate observations separately and scores final predictions
after execution. Each run
uses fresh opaque episode IDs and records experiment receipts, cleanup, and
network denial.

## Scientific result and boundary

The five historical comparisons reproduce specific changes in behavior. The
frozen heuristic made zero component attributions and failed the mandatory
SciPy case. Its adapters supplied no supported component, a prerequisite
for issuing an attribution. This explains both the missing attributions and
the perfect abstention count. The evidence supports stopping that pipeline.
See the [versioned scoring notes](docs/SCORING.md). This is not a population estimate, a hidden
test, a production-readiness claim, or evidence to build an autonomous
attribution service.

## Reproduction

Follow [docs/QUICKSTART.md](docs/QUICKSTART.md) for the release-wheel v1.2
workflow and [docs/REPRODUCIBILITY.md](docs/REPRODUCIBILITY.md) for clean-clone
and regression procedures. Missing inputs remain blocked; live execution is
never replaced by the canonical reference result.
