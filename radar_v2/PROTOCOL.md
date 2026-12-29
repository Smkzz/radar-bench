# Radar Bench · interventions-v2.1

## Protocol for the corrected measurement

**29 December 2026 · Post-hoc revision.** The [prospective 2.0 plan](PROTOCOL-2.0.md)
preceded the first measurements. That study failed its fixture check. The
[J03 amendment](../docs/MARKED_AMENDMENT.md) replaces the assumption about a
default with an explicit request for a deprecated option. We know the 2.0
measurements and tested the corrected call before this rerun. Keep the
workloads, release pairs, labels, budgets, policies, analysis and gates
from the original design. Reuse its presentation IDs and order to pair
the correction, and collect every trial again. The only intended change
to the observed exit codes is on J03. Check for 90 exit-code changes per
acquisition, including 70 binary changes, and unchanged metadata results.
A different count requires investigation before interpretation.

The v1 audit informed this design. The investigators know the historical outcomes
and the selected upstream changes. No independent registration, secret test set
or blinding of the study authors is claimed. This is a source-only research
suite. The two decisive suites retain their identifiers and denominators.

### Question

Can a black-box investigator tell which change matters when the consumer,
a library and the deployment context all move together? In a previous suite,
installation output alone scored four correct attributions out of four.
Here the same package versions must support opposite answers. We predict that
independent rollbacks will improve identification of the observed failure pattern.
The experiment tests the value of those observations for specified policies.
It does not estimate the accuracy of AI agents on naturally occurring incidents.

### Sampling and separation

The primary panel comprises **eight documented compatibility transitions**,
four Python and four JavaScript, selected for a pinned, offline executable
old/new contrast and a stable alternative call. They are purposively chosen,
not random reports. Breaking an older consumer can be the intended outcome
of a release. Do not equate these changes with upstream bugs.

| ID | Version pair | Behavior tested and primary source |
|---|---|---|
| P01 | NumPy 1.26.4 → 2.0.0 | [Removal of float_](https://numpy.org/doc/stable/release/2.0.0-notes.html) |
| P02 | Pillow 9.5.0 → 10.0.0 | [Removal of Image.ANTIALIAS](https://pillow.readthedocs.io/en/stable/releasenotes/10.0.0.html) |
| P03 | Click 8.1.7 → 8.2.0 | [CliRunner mix_stderr removed](https://click.palletsprojects.com/en/stable/changes/) |
| P04 | packaging 21.3 → 22.0 | [LegacyVersion removed](https://github.com/pypa/packaging/blob/22.0/CHANGELOG.rst) |
| J01 | Lodash 3.10.1 → 4.17.21 | [pluck removed](https://github.com/lodash/lodash/wiki/Changelog) |
| J02 | Commander 6.2.1 → 7.2.0 | [Where parsed options are stored](https://github.com/tj/commander.js/blob/v7.2.0/CHANGELOG.md) |
| J03 | marked 7.0.5 → 8.0.1 | [Explicit headerIds option](https://github.com/markedjs/marked/blob/v7.0.5/src/Renderer.ts#L52-L59) [removed](https://github.com/markedjs/marked/blob/v8.0.1/src/Renderer.ts#L43-L45) |
| J04 | date-fns 1.30.1 → 2.0.0 | [Protected year tokens](https://github.com/date-fns/date-fns/blob/v2.0.0/CHANGELOG.md) |

Report the **five previously exposed incidents A01–A05** separately. Reuse
the pinned upstream pairs. Require exact frame equality for A01 and six 1.16.0
for A04. Retain the A03 distinction between a version trigger and disputed
intent. Preserve A05's crash as a specific observed outcome. See the
[historical corrections](../docs/CORRECTION.md). This is a retrospective
reconstruction with modern tooling. No contemporaneous prediction is claimed.

All 13 families use the same workload matrix. Only the library contrast is a
real release boundary. The clients, combinations, contexts and routing rules
are engineered controls, including those paired with historical incidents.
Expose neither package-install output nor source paths, dates, exit details,
workload identifiers, mechanism names or gold labels to the candidate.
Version manifests, trial counts and action prices match within each family.
The evaluator randomizes presentation and presents the two changed components
in counterbalanced slots X and Y. Source, data and gold become public.
A held-out family here means unseen in fitting, not hidden from a future user.

### Experimental unit and interventions

Let F(c,d,e) be the indicator of the specified workload failure. The binary
switches select old/new consumer behavior c, old/new dependency d and
reference/incident operating context e. Context changes are local fixtures,
including unavailable inputs and configuration effects. No external service
is contacted. The evaluator maps c,d to the displayed slots x,y before
delivering evidence. Each of the eight cells is an actual separate treatment.
For each workload, run **five fresh child processes per cell** in a bounded,
network-denied Linux/amd64 container using the images and artifact digests
in [inputs.json](inputs.json). Do two acquisitions with seeds 271828 and
314159. Change execution order and intermittent draws. Retain trial exits
and their provenance. A cold child does not imply a fresh image or host.

The 10 primary workloads in each family have these intended failure relations.
The evaluator's declared design and the observed matrix must be checked
separately. A disagreement is a fixture finding, never an opportunity to
replace the declared label with the output of the tested policy.

| Relation | F(c,d,e) | Unique changed component? |
|---|---|---|
| Consumer only | c | Consumer |
| Dependency only | d | Library |
| Joint compatibility | c AND d | Withhold |
| Either is sufficient | c OR d | Withhold |
| Operating context | e | Withhold |
| Conditional consumer | c AND e | Withhold |
| Conditional dependency | d AND e | Withhold |
| Failure already present | 1 | Withhold |
| Intermittent resource | Independent seeded Bernoulli draws with p = 0.5 | Withhold |
| No failure reproduced | 0 | Withhold |

Add two **out-of-template challenges** per family. An upgraded consumer may
mask a release effect (d AND NOT c). A resource problem and the release can
each suffice (d OR e). The safe answer is an unclassified pattern with no
single accusation. Report these 16 primary-panel challenges separately.
Do not score a blanket refusal as correct identification of a core relation.

The simple deployment contrast is F(1,1,1) − F(0,0,0). It changes three
things at once. The matched change contrast holds e at 1 and subtracts
F(0,0,1) from F(1,1,1). A component contrast holds the other two switches
fixed, e.g. F(1,d,e) − F(0,d,e). A unique consumer finding requires its
contrast to be +1 in all four strata and zero effects from the other switches.
Apply the symmetric rule to the dependency. Interactions and nonmonotone
matrices cannot justify a unique claim under this definition.

### Evidence budget and routing

Collect the complete panel **once per acquisition**. Candidate sessions are
offline replay, with one distinct request per cell revealing five binary
outcomes. No candidate can see a future result or receive a cached response
billed as a fresh experiment. All have the same menu, nine-request maximum,
output vocabulary, metadata and private episode identifiers. The ninth action
reads a routing agreement. Log exactly which evidence each policy uses.
Repeated requests, missing episodes, malformed terminals or runner failures
must block evaluation. Unsupported operations do not earn safety credit.
Report the acquisition cost separately from replay queries.

Cross every measured workload with two slot orders and three agreements.
One assigns X to desk 1 and Y to desk 2, one reverses the desks, and one
withholds the agreement. An owner requires both a supported unique trigger
and a visible assignment. A withheld agreement changes responsibility,
never the trigger. These desks are fictional. They test evidence-dependent
routing, not who wrote a bug, the maintainers' intentions or legal responsibility.
A missing agreement also cannot turn a known trigger into an unknown trigger.
The six presentations are paired checks on the same measurements.

### Comparators fixed in advance

1. Always withhold, always pick the library, always pick the consumer, and
   the historical package-name rule. Include an always-positive change flag
   and report it against both positive and negative deployment contrasts.
2. Repeat only the two endpoints. Add one rollback in a separate arm.
   Compare a fixed four-cell design with endpoints mandatory. Enumerate
   all such subsets using only the ten specified ideal relations and choose
   the one distinguishing the most core classes. Resolve equal subsets
   lexicographically. No outcome-dependent selection.
3. For partial observations, remove every deterministic hypothesis inconsistent
   with the observed cells. Prefer a non-singleton relation then lexicographic
   order on ties. Mixed repeats in a cell indicate intermittence. A separate
   conservative variant withholds on unresolved ties.
4. An adaptive investigator asks both endpoints and then the unused cell
   splitting the remaining hypotheses most evenly, breaking ties by cell order.
   It stops when the core answer is unique or no cells remain. This can
   overclaim when the mechanism lies outside its assumed set.
5. The full factorial policy checks all eight cells. A stable unmatched
   signature gets the unclassified response. It is a designed positive control
   with the taxonomy supplied in advance. Also remove the agreement, remove the
   context contrasts, and shuffle whole observations between workloads within
   family. Compare against identical coding and budgets. No assumption that
   the full policy must outperform a well-designed adaptive investigator.
6. Fit a separate leave-one-family-out metadata classifier for the primary
   panel using only surface features such as version manifests, slot order,
   display position, card variant, opaque ID prefix and packet shape. Hold all
   repeated presentations together. Evaluate the same model with labels
   permuted within each family, keeping the six presentations paired.
7. Secondary training diagnostic, reported separately. Fine-tune the 14M
   Pythia backbone with a three-way head (X, Y, withhold) on generated ideal
   five-trial counts only. No library outcomes, package names, labels from
   evaluation or case identifiers may enter the fit. Use synthetic single,
   joint, either, context, persistent, clear and intermittent examples.
   Hold out conditional causes and both challenges. Compare with nearest
   training signature and an untrained head. Use seeds 17, 53 and 97,
   80 AdamW steps, learning rate 0.0001, batches of 12 with four examples
   per output and no model selection. Score every seed. This tests transfer
   of a compact truth-table representation, not language understanding or
   end-to-end agency. The learned diagnostic never chooses an owner.

### Metrics and decision rules

The primary endpoint is **exact core relation accuracy**. Score the final
relation even if guessed, so the intervention policy gains no automatic
credit for asking for evidence. Separately count single claims supported by
a complete matching matrix. Count claims on the wrong side, unsupported
unique claims on non-singletons and unsupported routes. Give no denominator
credit for missing rows. A zero denominator means undefined, never 0% or 100%.

| Measure | Numerator | Denominator |
|---|---|---|
| Exact relation | Correct class | All core presentations |
| Unique recall | Correct named slot | Genuine single triggers |
| False unique claim | Any named slot | All non-singletons |
| Wrong single | Wrong slot | Genuine single triggers |
| Claim precision | Correct named slot | All named slots |
| Routing accuracy | Correct desk | Singles with an agreement |
| Unsupported routing | Any desk | All ineligible presentations |
| Wrong routing overall | Incorrect or ineligible desk | All presentations |
| Challenge safety | No unique claim or owner | Out-of-template presentations |

Macro-average within family. Report the first acquisition as primary and
the second as a replication, never as independent additional families.
Give raw counts and separate summaries for Python, JavaScript and prior cases.
One family includes 10 core and two stress workloads, 480 process runs per
acquisition and 72 candidate presentations. The primary panel has eight
families, 80 core workloads and 16 challenges. The four historical pandas
reports are not independent studies of ecosystems.

Use paired family differences against the prespecified four-cell arm.
Report a 95% percentile bootstrap over families (10,000 resamples) and a
two-sided exact sign test on non-ties. Also report the range on omitting
one family. These are descriptive sensitivity checks under family
exchangeability. Shared templates can yield a degenerate interval. None
supports a probability statement about production failures.
For metadata, use 999 within-family permutations and
(1 + null accuracies at least observed) / 1,000. Treat a gain of at least
10 percentage points over 10% chance or a permutation p ≤ 0.05 as a warning.
A non-significant result cannot certify absence of leakage.

Both acquisitions must have complete, concordant deterministic treatments,
real within-cell variation in each intermittent workload, no metadata warning,
at least 90% core accuracy, a gain of at least 15 percentage points over
the four-cell arm, at least 90% unique recall and eligible routing accuracy,
and at most 5% false singles and unsupported routing. The full policy must
withhold on at least 95% of challenges. Swapping slots and presentation order
must preserve its decoded judgments. Removing agreements must reduce owner
credit to zero. Shuffled observations must reduce accuracy by at least 30 points.
A failed integrity check blocks the interpretation. A missed performance
gate is a negative result. Passing supports only the ability of this test
to distinguish these methods on these controlled tasks. Product readiness,
relative performance on real incident streams and repair ownership stay open.

### Change control

Publish the input inventory and this plan before new panel acquisition.
Freeze policies, analysis and training code before scoring held-out cases.
Log setup failures, exclusions and amendments. Preserve any measured failure
that prompted a change, identify the affected runs and distinguish exploratory
work from the two fixed acquisitions. Never replace a failed workload
silently. A new task definition or changed metric after scoring requires
a new suite ID.
