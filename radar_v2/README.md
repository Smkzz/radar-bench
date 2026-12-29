# Radar Bench 2.1 · intervention study

**When a deployment fails, which change, if any, can you isolate?** A client,
a library and the operating context all changed. An investigator may request
measurements from either version of each component, under either context.
It must identify the observed pattern and decide whether the evidence
supports naming one component. Routing is a separate decision and requires
a service agreement.

This source-only research suite is **`interventions-v2.1`**. Run the commands
below from the **repository root**. Use Python 3.11–3.13 on the host. The
packaged `radar-bench` CLI and its decisive suites remain separate.

[Corrected plan](PROTOCOL.md) · [Blocked predecessor](../docs/MARKED_AMENDMENT.md) · [Implementation](IMPLEMENTATION.md) ·
[Runtime amendment](../docs/INTERVENTION_RUNTIME.md) ·
[Candidate interface](INTERFACE.md) ·
[Paired releases](../radar_transfer/PROTOCOL.md) ·
[Correction to v1](../docs/CORRECTION.md)

The 2.0 fixture expected an ID from a default call that supplied none.
That failed study remains part of the record. Version 2.1 explicitly
requests the deprecated feature. This rerun measures the repaired fixture
after inspection of the original results.

## Check the published study

Read the [results and critical review](../docs/INTERVENTION_RESULTS.md) and
the [evidence guide](../evidence/interventions-v2.1/README.md). To recompute
all summaries from the stored observations and build a local explorer, use
a clean checkout and a new filename.

```bash
python -m scripts.replication.records verify
python -m scripts.replication.explorer radar-explorer.html
```

Open the HTML file locally to step through requests, compare decisions on
both slot orders and inspect the classifier on all 256 stable tables.
Both commands use the Python standard library. They do not download data,
launch containers, collect fresh measurements or fit a model.

## Read one example

Suppose 000 passes and 111 fails. The bits stand for the client, dependency
and context, in that order. Both of the following explanations fit.

| Proposed explanation | 000 | 111 | 100 | 010 |
|---|---:|---:|---:|---:|
| Client alone | Pass | Fail | Fail | Pass |
| Dependency alone | Pass | Fail | Pass | Fail |

The last two cells separate these two explanations. Further tests can rule
out interactions. A dependency that only fails in the incident environment
does not qualify as an invariant sole trigger. A component that breaks an
old caller may still have followed its published compatibility policy.

Each cell returns **five process exits reduced to five failure bits**.
The candidate sees anonymous component slots and learns which slot is
the library. It can ask for up to eight distinct cells and one agreement.
Each requested cell costs one replay action. Five new processes originally
produced its results. Reading that vector again in a separate presentation
uses the same observations.

## What is measured

| Part | Unit and role |
|---|---|
| Primary | Eight purposively selected real release boundaries. Four Python and four JavaScript. Ten designed workloads and two challenges per family |
| Historical | Five previously exposed incidents, including four pandas reports. All use the new workload design. Kept separate from the primary panel |
| Counterbalancing | Each measured workload appears with two slot orders and three fictional agreements. The six presentations use one set of trials |
| Replication | A second complete acquisition with different order and draws. The same families recur |
| Secondary classifier | Pythia-14M sees only the eight counts. Synthetic training and a three-way decision. No text understanding, action selection or ownership test |
| Paired releases | A separate 24-table exercise with an actual client package and an actual dependency in each combination. The tables overlap |
| Calendar | Twelve adjacent-year TypeScript comparisons and twelve longer windows. The date rule permits no change in a library version |
| Historical recovery | Five neighboring-release checks and two additional maintenance series. Later evidence cannot change earlier information cutoffs |

The declared patterns and raw observations are checked separately. Intent,
fault ownership and production repair routing are outside the target. An
unrecognized stable pattern, a failure to reproduce and an unresolved
investigation have different labels.

## Start with the study contract

```bash
python -m radar_v2 --version
python -m radar_v2 describe
python -m scripts.replication.design_bounds
python -m scripts.replication.efficiency
```

These commands need only the Python standard library. Read the [study record](../docs/STUDY_RECORD.md) for the sequence of decisions. The design enumerator
uses ideal tables without reading study outcomes. See the [limits of
four-cell comparisons](../docs/INTERVENTION_SENSITIVITY.md) and [single-trigger
evidence bound](../docs/SINGLE_TRIGGER.md). The [query cost proof](../docs/QUERY_COST.md) shows why the choice of baseline matters. The [rollback check](../docs/ROLLBACK_CHECK.md)
separates restoring one operation from attributing a unique trigger.

## Acquire fresh measurements

Use Docker on Linux/amd64 with local bind mounts, CPU affinity and the
[documented runtime settings](../docs/INTERVENTION_RUNTIME.md). Reserve
several GiB for images, wheel caches and working directories. Acquisition
uses many new processes and may take hours. The preparation step downloads
the exact files in [inputs.json](inputs.json) and
[model-inputs.json](model-inputs.json). The evaluation containers have
no network. No API credentials, GPU or hosted inference are required.

```bash
WORK="$(mktemp -d)"
python -m radar_v2 fetch --inputs "$WORK/inputs" --model-dir "$WORK/model" --images
python -m radar_v2 verify-inputs --inputs "$WORK/inputs" --model-dir "$WORK/model" --images
python -m scripts.replication.limits
python -m radar_v2 run --inputs "$WORK/inputs" --model-dir "$WORK/model" --results "$WORK/main" --workers 2
python -m scripts.replication.interventions "$WORK/main"
```

If the pinned images are already local, omit `--images` on **fetch** and
keep it on **verify-inputs**. Retain the output directory including any
failure record. To divide the same work into stages, substitute these
commands for **run** and use a clean results directory.

```bash
set -e
for SEED in 271828 314159
do
  python -m radar_v2 acquire --inputs "$WORK/inputs" --results "$WORK/main" --seed "$SEED" --workers 2
done
# For the published paired comparison only, restore the decks once before replay.
python -m scripts.replication.previous decks "$WORK/main"
for SEED in 271828 314159
do
  python -m radar_v2 replay --results "$WORK/main" --seed "$SEED"
done
python -m radar_v2 learn --model-dir "$WORK/model" --results "$WORK/main"
python -m radar_v2 report --results "$WORK/main"
python -m radar_v2 verify --results "$WORK/main"
```

**Acquisition** starts 6,240 workload processes per seed. The two versions
are installed in separate directories in one container per family. The
intervention worker never sees a reference answer. **Replay** uses the
acquired vectors. By default the combined **run** command creates
new opaque IDs and randomized presentation order. The staged example above
instead reuses both 2.0 decks, as required for the published paired
correction. Omit the **previous decks** line for a new randomization.
All policies within a run use the same deck. The evaluator
holds the design and scoring rules. An investigator receives only the
public JSON messages. A later replay using that deck must match each
history exactly. **Learning** fits all three seeds using synthetic examples
before reading any evaluation counts. **Verification** recomputes the scores
and checks source, inputs, execution order, histories, identities and totals.
Recomputing a score from stored predictions cannot prove a training run
occurred. A fresh acquisition and training run is a stronger check.

The treatment schedules, stochastic draws, model training and statistical
seeds are fixed. New opaque IDs, order, timing, stderr digests and metadata
statistics can vary on a fresh acquisition. A new measurement therefore
need not be byte-identical to the stored study.

To inspect the earlier failed run without collecting new observations,
use the two offline commands below. The first is a successful verification
only if it reproduces the original block. The second restores the original
records in a new directory. Neither command changes a deck or a score.

```bash
python -m scripts.replication.previous verify
python -m scripts.replication.records --public evidence/interventions-v2.0 extract "$WORK/blocked"
```

## Replicate the separate experiments

```bash
python -m radar_transfer fetch --inputs "$WORK/pairs"
python -m radar_transfer verify-inputs --inputs "$WORK/pairs" --images
python -m radar_transfer run --inputs "$WORK/pairs" --results "$WORK/paired"
python -m scripts.replication.extras "$WORK/main" "$WORK/extra" --execute
python -m scripts.replication.certify "$WORK/main" "$WORK/extra" --execute
python -m scripts.replication.model_grid "$WORK/main" "$WORK/paired" "$WORK/grid" --execute "$WORK/model"
python -m scripts.replication.review "$WORK/main" "$WORK/paired" "$WORK/review.json" --write
python -m scripts.replication.recovery "$WORK/main" "$WORK/paired" "$WORK/recovery.json" --write
```

The optional wheel metadata check uses the `packaging` development dependency.
Run `python -m radar_transfer.pins "$WORK/pairs"`. See the separate
[implementation](../radar_transfer/IMPLEMENTATION.md) and
[wrapped warning amendment](../docs/TRANSFER_AMENDMENT.md).

## Additional release checks

The [calendar study](../radar_calendar/README.md) selects year-end versions
without screening for a failing configuration. The [historical study](../docs/FOLLOW_UP.md)
checks whether the five old symptoms persist in the next stable release.
A [post-hoc extension](../docs/PATCH_SEQUENCE.md) covers the remaining
patches of the two series with a persistent symptom. None of these
measurements enters the primary gate.

```bash
python -m radar_calendar.registry "$WORK/npm"
python -m radar_calendar run "$WORK/inputs" "$WORK/npm" "$WORK/calendar" --workers 2
python -m scripts.replication.interop run "$WORK/inputs" "$WORK/npm" "$WORK/calendar" "$WORK/interop"
python -m scripts.replication.interop verify "$WORK/calendar" "$WORK/interop"
python -m scripts.replication.follow_up fetch "$WORK/inputs"
python -m scripts.replication.follow_up run "$WORK/inputs" "$WORK/follow-up"
python -m scripts.replication.patches fetch "$WORK/inputs"
python -m scripts.replication.patches run "$WORK/inputs" "$WORK/follow-up" "$WORK/patches"
```

## Read the decision

- **BLOCKED** means a prerequisite, execution or record check failed. A
  blocked directory must be preserved. Begin a rerun in a clean location.
- **BLOCKED_INTERPRETATION** means a completed run failed a fixture or
  metadata check. The program returns a nonzero exit status.
- **PERFORMANCE_GATE_MISSED** records a completed negative result.
- **CONTROLLED_DISCRIMINATION_ONLY** means both acquisitions met the
  specified checks for these policies and tasks. No production claim follows.
- **FINITE_TRANSFER_ONLY** belongs to the separate paired-release analysis.
  It establishes repeatability of a finite table. Read the actual error
  counts before interpreting the methods.
- **FINITE_CALENDAR_ONLY** applies to stable calendar measurements. Adjacent
  and longer windows reuse configurations and include unchanged libraries.

The source is public. Repeated templates, overlapping version pairs,
scripted environments and a shared machine limit what can be inferred.
Report numerators and denominators alongside rates. A missing denominator
is undefined. Never treat a refusal to identify anything as evidence of
selective decision-making.
