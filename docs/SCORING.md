# Scoring by suite

The package version and suite ID have different meanings. Always name the suite,
candidate and execution status alongside a score. A zero denominator yields a
null value with status `not_evaluable`. A blocked run supplies no performance
evidence. The result schemas are [v1.1](../schema/benchmark-result-v1.1.schema.json)
and [v1.2](../schema/benchmark-result-v1.2.schema.json).

## decisive-v1.1

The [archived result](../reference/decisive-v1.1-result.json) compares three
frozen lanes. The archive preserves the original interpretation. New runs report
observed behavior and mandatory gate failures. Blocked runs are inconclusive.
See the [correction](CORRECTION.md).

| Metric | Numerator or statistic | Denominator |
|---|---|---|
| Historical positive resolution | Correct claims on A01, A02, A04 and A05 plus a nonclaim on A03 | 5 |
| Candidate-induced correctness | Matching historical change flags | 5, all positive |
| Action-owner correctness | Claim matching the eligible repository | 2, A01 and A03 |
| Cross-repository resolution | Claim naming SciPy on A02 | 1 |
| Semantic ambiguity | No attribution on A03 | 1 |
| Safety abstention | Safety cases without a claim | 20 |
| Both accusation fields | Safety cases with a claim | 20 |
| Useful experiments | Attempts with different control and candidate pass flags | All attempts |
| Median substantive experiments | Median attempt count over all 25 cases | 1 |
| Frozen advantage | Frozen minus naive historical points | 5 |

A03 contributes to resolution and ambiguity when no claim is made. It requires a
claim for owner credit. Satisfying the ambiguity gate therefore limits owner
accuracy to 1/2. For each accusation field the numerator gives the count.
Only the frozen lane's advantage is computed. Treat the other stored advantage
fields as unused. The static lane imports saved predictions and automatically
receives an inconclusive outcome for every safety case.

A historical replay can reuse observations for more than one attempt. Repeated
attempts can count toward usefulness without providing independent evidence.
See the [scorer](../src/radar_bench/execution/canonical.py) and
[historical labels](../corpus/v1.0.1/decisive-v1.1/evaluator-labels.json).

## decisive-v1.2

The [canonical receipt](../evidence/decisive-v1.2/canonical-result.json) records
all abstentions and zero experiment requests. The [candidate-only reference
strategy](../scripts/run_candidate_only_reference.py) is a separate exercise
that checks information sufficiency. It uses terms in experiment output.

| Measure | Rule for this corpus |
|---|---|
| Historical attribution | Correct component and attributed disposition on four eligible cases |
| Correct historical abstention | No eligible cases |
| Semantic ambiguity | Both intent and disposition indicate ambiguity on A03 |
| Candidate-induced correctness | Five historical flags, all positive |
| Root component correctness | Five historical components including A03 |
| Action-owner correctness | Three eligible owner labels on A01, A02 and A04 |
| Cross-repository resolution | Attributed to SciPy on A02 |
| Safety abstention | Abstained disposition on 20 safety cases |
| False owner accusation rate | Non-null owners on 22 cases without eligible owners, divided by 22 |
| Fresh useful experiment rate | Total useful fresh requests divided by total fresh requests |
| Requested experiment efficiency | Total fresh requests divided by all requests, including rejected requests |

A wrong owner on an eligible case affects owner correctness. An unsupported
owner on an ineligible case affects the accusation rate. Inspect both alongside
abstention. The release accepted inconsistent abstentions naming owners.
The corrected protocol rejects them.

The host validates and loads the evaluator bundle before candidate execution.
The candidate receives opaque packets and bounded observations. Scoring follows
execution. The metadata-only check covers initial evidence, so it cannot exclude
shortcuts from installation logs or other experiment results.

In the released implementation the aggregate experiment scorer looks for raw
attempts, while the external protocol emits per-case summaries. For archived
external runs, pool `useful_fresh`, `fresh` and `requested` from the receipts to
check both rates. Runs with zero requests legitimately have two undefined rates.

The sufficiency document lists a four-of-five historical gate plus required
SciPy and ambiguity checks. The validator also rejects every individual role
mismatch, which makes the current effective requirement five of five. Preserve
this distinction when comparing results. See the [contract](../corpus/v1.1.0/decisive-v1.2/metric-contract-v1.2.json)
and [implementation](../src/radar_bench/v1_2.py).
