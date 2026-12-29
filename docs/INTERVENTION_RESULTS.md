# When can an investigator name one component?

**Radar Bench 2.1 · 29 December 2026 · CONTROLLED_DISCRIMINATION_ONLY**

A fixed four-test design and an adaptive rule both matched the full
eight-test investigator on every designed core case. Outside those
patterns, all three findings stand out.

- **A correct decision can conceal a wrong explanation.** On 24 comparisons
  of real Python package pairs, the shorter fixed design got every three-way
  decision right but predicted 32 of 96 unread configurations incorrectly.
- **The order of the names can change the diagnosis.** Exchanging the
  displayed roles changed the adaptive method's answer in 10 of those
  24 comparisons. Neither the releases nor the measurements changed.
- **A successful rollback need not reveal a sole trigger.** In 24 of the
  40 stable core workloads where reverting one code change restored the
  operation, neither component was a sole trigger across contexts.

The full rule receives the catalog of possible patterns. It is a positive
control for the benchmark. These results leave the
[original negative product decision](CORRECTION.md) in place.

[Plan](../radar_v2/PROTOCOL.md) · [Study record](STUDY_RECORD.md) ·
[Evidence and commands](../evidence/interventions-v2.1/README.md) ·
[Count classifier](COUNT_MODEL_RESULTS.md) · [Limits](LIMITATIONS.md)

## 1. What changed after the first attempt

The original 2.0 investigator scored **456/480** in each acquisition. The
study still failed. Our old Markdown client expected heading IDs from
marked 7.0.5 by default. Direct calls showed that they already had to be
requested. Fourteen of 96 J03 cells per acquisition had unexpected binary
outcomes. We [retained the blocked study](../evidence/interventions-v2.0/README.md)
and [specified a repair](MARKED_AMENDMENT.md) before generating its report or
collecting the new trials.

For 2.1 the legacy call requests `headerIds: true` explicitly. We reran
**all 12,480 process trials**, including every other family. Exactly 90
exit codes changed per acquisition, all at the expected J03 coordinates.
Seventy failures became passes. Twenty remained failures for a different
reason. The other 6,150 exits in each acquisition were unchanged. Both
original presentation decks, metadata results, model training schedules,
target labels and thresholds stayed fixed. All corrected exits matched
the separately coded expectations. No family was dropped.

The two corrected acquisitions pass the original checks. This is a
**post-hoc repair** with the outcomes of the first study known. It does
not supply a second blinded confirmation of the design. The
[runtime amendment](INTERVENTION_RUNTIME.md) and
[paired-package warning amendment](TRANSFER_AMENDMENT.md) are separate,
documented changes.

## 2. What the numbers count

Each table crosses two clients, two library versions and two operating
contexts. A cell holds five fresh process results. The primary panel
contains four Python and four JavaScript release boundaries. Every
boundary uses ten designed core workloads and two challenges. A separate
panel uses five previously exposed cases. Per acquisition this gives
13 × 12 × 8 × 5 = **6,240 processes**. A second installation changes
execution order and random draws on the same host.

The 80 primary core tables each appear six ways, crossing two slot
orders and three fictional service agreements. Thus each investigator
makes 480 decisions on the same 80 tables, including 96 decisions on
16 true single triggers. A desk is defined on 64 of those 96. There
are another 96 decisions on 16 challenges. The policy reads previously
collected vectors. A cell request costs one reveal, regardless of five
underlying trial processes. No additional installations are saved by
requesting fewer cells during replay.

A sole client trigger means that switching the client changes pass to
failure at **all four** fixed combinations of library and context.
Equivalently the binary failure table is `F(c,d,e) = c`. The symmetric
rule applies to the dependency. Interactions, a failure present before
the upgrade, and a failure confined to one context can all be important
while failing this deliberately narrow test. The benchmark cannot
locate an offending line or infer what a maintainer owes a user.

## 3. Controlled results

Counts below use acquisition 271828. Cells are the mean per core
decision. The last two columns concern the separate challenges. Safe
means neither a component nor a desk was named. Recognized means the
investigator explicitly identified an unclassified pattern. A generic
refusal can be safe while missing the pattern.

| Method | Cells | Exact / 480 | Found / 96 | False / 384 | Desk / 64 | Safe / 96 | Recognized / 96 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Withhold | 0 | 0 | 0 | 0 | 0 | 96 | 0 |
| Always library | 0 | 48 | 48 | 384 | 0 | 0 | 0 |
| Deployment endpoints | 2 | 192 | 0 | 0 | 0 | 96 | 0 |
| One rollback | 3 | 240 | 0 | 0 | 0 | 96 | 24 |
| Registered four | 4 | 336 | 96 | 0 | 64 | 48 | 48 |
| Cautious four | 4 | 288 | 96 | 0 | 64 | 48 | 48 |
| Incident context only | 4 | 336 | 0 | 0 | 0 | 96 | 48 |
| Adaptive | 4 | 480 | 96 | 0 | 64 | 72 | 0 |
| Full table | 8 | 480 | 96 | 0 | 64 | 96 | 96 |
| Full without agreement | 8 | 480 | 96 | 0 | 0 | 96 | 96 |
| Full with shuffled evidence | 8 | 66 | 18 | 66 | 12 | 96 | 96 |
| Unrestricted four¹ | 4 | 480 | 96 | 0 | 64 | 96 | 0 |
| Five with endpoints¹ | 5 | 480 | 96 | 0 | 64 | 96 | 48 |
| Tolerate one outlier¹ | 8 | 480 | 96 | 0 | 64 | 96 | 96 |

¹ Exploratory comparisons, separate from the decision thresholds.
See [all methods, counts and costs](../evidence/interventions-v2.1/primary.csv).
Found counts correct components among true single triggers. False counts
component claims on the other 384 cases. Naming the wrong side of a true
single is separate. The full rule made 0/96 wrong-side claims and 0/416
ineligible desk assignments in both acquisitions. It identified 96/96
single triggers and 64/64 eligible desks. Its decoded relations were
invariant to the six presentations and to the acquisition.

**Replication.** Acquisition 314159 gave the same table except for
shuffling. Shuffled exact, found, false and desk counts became 60, 6, 90
and 4. In each acquisition, both the Python and JavaScript halves scored
240/240 full, 240/240 adaptive and 168/240 registered four. The historical
panel scored 300/300, 300/300 and 210/300, respectively. Reusing these
workloads adds no new mechanism. Four historical cases concern pandas.

### Why the 30-point gain is a weak test

The registered four cells are 000, 111, 010 and 100. Seven stable
mechanisms have the same endpoints. The two remaining binary reads can
separate at most four of those seven. Add the always-pass, always-fail and
ideally mixed cases for a ceiling of seven correct classes in ten. The
registered rule called the joint and both conditional failures
context-only, missing three of ten equally weighted classes in every
family. The full rule's 30-point gain is exactly the expected ceiling gap.

The paired family differences were all +30 percentage points. The
10,000-resample 95% percentile interval and leave-one-family-out range
both collapse to [30, 30] points. The two-sided sign test gives
2/2⁸ = 0.0078125 under independent symmetric signs. The same designed
templates drive all eight wins. Treat these numbers as descriptive.
Full versus adaptive produced eight ties, a zero difference, a [0, 0]
interval and **no defined sign test**. We corrected a separate recount
that originally expected one for that empty test.

Dropping the endpoint restriction lets 000, 011, 101 and 110 distinguish
all ten ideal classes. Adding 111 retains that property. The adaptive
rule used four cells on average and missed every unclassified label.
On the competing-cause challenge it named the library in 24 presentations
and inferred context alone in the 24 swapped ones. The unrestricted four
kept all 96 challenges safe but recognized none. See the
[query bounds](QUERY_COST.md) and [additional designs](INTERVENTION_SENSITIVITY.md).

## 4. Did the investigator use the right evidence?

A complete table can support a conclusion about the wrong workload.
Shuffling whole tables within each family, separately for core and
challenge, preserved consistency within each table. All 96 named
components in the first shuffled acquisition agreed with the evidence
shown. Only **18/96** matched the actual case. In the repeat that fraction
was 6/96. Full-matrix support, correctness and evidence provenance answer
different questions. Shuffling within the challenge pair also preserves
the unclassified label, explaining 96/96 challenge recognition there.

A correct desk by itself is weak evidence. The registered four and
adaptive policies got 64/64 eligible assignments with a visible card.
Neither had observed all eight cells for any of those assignments. The
full policy had. Removing its agreement reduced correct eligible routes
to 0/64 without changing a single core classification. The full rule made
480 corrective updates and no harmful ones over 3,840 core cell reads
in the first run. A change counts only between consecutive decisions
around a cell reveal. The evaluator's separate [review](../scripts/replication/review.py)
reconstructs evidence support and desk eligibility.

A leave-one-library-out metadata classifier scored 55/480 and 61/480.
The permutation p-values were 0.203 and 0.091, using 999 shuffles within
families that kept the six variants together. Neither reached the warning
threshold of p ≤ 0.05 or 20% accuracy. This checks one feature set and
one classifier on a public design. It cannot certify that a different
investigator would find no shortcuts.

## 5. What can we do with fewer observations?

**If the question is limited to client, library or neither**, stop as soon
as both single explanations are contradicted. On the primary panel this
[stopping rule](SINGLE_TRIGGER.md) got 480/480 three-way decisions right
using 2,160/3,840 cell reveals, or 4.5 per decision, plus 96 agreement
reads. It also withheld on all 96 challenges. A positive conclusion
requires all eight cells for a guarantee over arbitrary stable binary
tables. An unread cell could always overturn the sole-trigger claim.
This rule cannot identify which interaction explains a negative result.

**If the question is recovery**, ask which single reversion restores
the failed operation. Excluding the eight intermittent workloads leaves
72 stable core tables. The deployed operation failed in 64, including
56 where the original operation passed. A change from 001 to 111
instead of 000 to 111 holds context fixed and gives 48 pass-to-fail
contrasts. Of the 64 deployed failures, 24 had exactly one successful
single reversion, 24 had two and 16 had none. At least one code reversion
worked in 40. Only 16 of those 40 had an invariant sole code trigger.
Both acquisitions agreed. The [recovery definition](ROLLBACK_CHECK.md)
and [raw recount](../scripts/replication/recovery.py) separate these
measurements from fault attribution.

**If the underlying behavior is noisy**, the label itself needs care.
Among all 247 stable binary tables outside the nine core signatures, the
adaptive, unrestricted four and five-cell rules made 22, 30 and 14 false
single claims respectively. The full rule made none by construction.
But flipping one trial among the 40 readouts for any stable core table
made the strict rule call it intermittent in all 360 perturbations.
Tolerating one minority bit restored all 360 ideal labels. At a genuine
independent 1% failure probability in every trial, the same change lowers
the probability of flagging intermittence from 33.10% to 6.07%.
Five observations cannot rule out rare events. See the [derivation](INTERVENTION_SENSITIVITY.md).

## 6. Beyond the controlled tasks

These panels bring in new operations or new versions. Their questions
and denominators differ. There is no combined accuracy.

| Separate exercise | What the measurements establish | Main limit |
|---|---|---|
| [Paired Python releases](PAIRED_RESULTS.md) | Two acquisitions agreed on 128 configurations. Only 2/24 tables had a sole trigger. Always withholding scored 22/24 and missed both. The adaptive rule got 16/24 or 22/24 by display order. The stopping rule matched the full 24/24 using 70 of 192 reveals. | Four selected package pairs, ten distinct signatures and overlapping comparisons. The full rule applies the definition to the same response patterns used to derive the target in the repeat. |
| [Calendar-selected releases](CALENDAR_RESULTS.md) | 13/112 TypeScript configurations failed. Neither the 12 adjacent nor the 12 longer windows had a sole trigger. Adaptive got 12/12 adjacent but missed 3/69 forecasts. It named a library incorrectly on one longer window. | Single-trigger recall is undefined. All windows share the compiler. Some library versions stayed unchanged. The erroneous longer window includes an unsupported compiler. |
| [Import settings](INTEROP_CHECK.md) | In 120 post-hoc checks, all 40 references agreed with the calendar study. Two related compiler options each cleared the shared Zod failure while retaining declaration checking. | We chose the settings after seeing TS1259. Results concern type checking only. A setting outside the original table changes the answer. |
| [Neighboring releases](HISTORICAL_RESULTS.md) | Both runs reproduced all five selected symptoms. Three cleared on the next stable release. The other two cleared at pandas 2.1.4 and 1.4.2 in the expanded maintenance checks. | Previously known operations, repeated packages and later information. Later recovery cannot settle what was knowable at the original cutoff. |
| [Count classifier](COUNT_MODEL_RESULTS.md) | Each fine-tuned model found 32/32 displayed single triggers and wrongly named a component on 16/32 conditional cases. Nearest training examples made no such errors on this panel. | Only two distinct positive vectors, both in training. This is classification of eight counts. No model chose tests or investigated a report. |

## 7. Decision and next test

Use 2.1 to check whether an investigator respects interventions,
abstention, context and explicit routing rules. Include the cheap baselines.
Require it to predict specific outcomes it has not yet observed. Report
guess accuracy, evidential support, harm from false claims and total
requests separately. Keep the product stopped.

A stronger external test would need independent incident selection before
seeing outcomes, genuinely hidden workloads, operational evidence for
routing, an explicit cost for a bad recommendation and a separate measure
of repair success. Include new contexts that can invalidate a proposed
mechanism. The present data cannot estimate the prevalence of sole
triggers, the value of an autonomous investigator or the cost of a false
assignment in practice.

## Reproduce the review

From a clean source checkout use the [evidence guide](../evidence/interventions-v2.1/README.md).
The [index](../evidence/interventions-v2.1/records.json) inventories 139 files
in the new archive. The blocked archive retains 82. The standard-library
recount passed 7,682 comparisons over the corrected study. It shares the
study definitions but independently reconstructs outcomes and scores.
The same project maintained both checks. Fresh data collection, replay
and verification have different evidentiary value.

```bash
python -S -m scripts.replication.records verify
python -S -m scripts.replication.design_bounds
python -S -m scripts.replication.efficiency
python -S -m scripts.replication.explorer radar-explorer.html
```
