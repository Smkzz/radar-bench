# Radar Bench 2.1 · replication records

[Read the critical review](../../docs/INTERVENTION_RESULTS.md) ·
[See the protocol](../../radar_v2/PROTOCOL.md) ·
[Check the order of decisions](../../docs/STUDY_RECORD.md)

## Check the evidence offline

From the repository root, use Python 3.11–3.13 and the standard library.
The first command verifies the [index](records.json), checks the
[archive](records.zip), runs the scorers, performs separate recounts and
regenerates all eight tables for comparison. The second builds an offline
explorer with individual decisions, revealed cells and counterexamples.
Use a new destination.

```bash
python -m scripts.replication.records verify
python -m scripts.replication.explorer radar-explorer.html
```

To inspect individual records, run `python -m scripts.replication.records
extract radar-records` with a new directory. Extraction verifies membership,
file sizes and checksums. To collect new observations, follow the
[Docker and model instructions](../../radar_v2/README.md). Code, protocols
and inputs are versioned with the results. Use the same checkout for both.
A checksum can establish byte equality with this inventory. It cannot
establish who ran a program or whether a new environment will agree.

The [blocked 2.0 study](../interventions-v2.0/README.md) has its own
archive. Verification also reconstructs that block. It checks that 2.1
used both original presentation decks, retained every matched trial, left
the metadata statistics unchanged and produced the same trained parameters
before scoring. The [amendment](../../docs/MARKED_AMENDMENT.md) explains
the 90 exit-code changes per acquisition. The repeated CSVs for the separate
Python and historical checks describe the same data in both directories.

## Tables

| File | One row represents |
|---|---|
| [primary.csv](primary.csv) | One investigator, panel and acquisition, including the two stress tasks in separate columns |
| [learning.csv](learning.csv) | One three-way classifier, model seed, acquisition, panel and subset |
| [paired-releases.csv](paired-releases.csv) | One comparison of two Python packages, two versions each, under two warning policies |
| [calendar.csv](calendar.csv) | One pair of year-end snapshots of TypeScript and a declaration package, under two compiler settings |
| [interop.csv](interop.csv) | One TypeScript and Zod pair under one of three compiler import settings in the post-hoc check |
| [release-policies.csv](release-policies.csv) | One paired or calendar comparison group, policy and slot order |
| [follow-up.csv](follow-up.csv) | One historical symptom and version with two sets of five processes |
| [maintenance.csv](maintenance.csv) | One repeat reference or additional maintenance version in the post-hoc extension |

**Denominators.** A suffix `_n` is a numerator and `_d` its denominator.
A zero denominator means undefined. On the main compatibility panel,
80 core workloads × six presentations give 480 decisions per policy in
one acquisition. These include 96 single triggers. Of those, 64 have an
agreement. The 16 challenge workloads contribute 96 separate decisions.
The historical panel has 300 core and 60 challenge decisions. Every
presentation reuses the same five outcomes per cell of its workload.
Keep the acquisitions separate. Counting slot orders, agreements, repeated
runs or methods as new independent cases inflates the sample size.

**Costs.** In `primary.csv`, divide `cell_queries` or `total_actions` by
`presentations` for the mean per core decision. The difference counts
agreement requests. In the raw report, `cells_per_core.value` and
`requests_per_core.value` are fractions of the maximum budgets of eight
and nine. Multiply by eight or nine respectively for mean counts.
A policy may guess correctly with incomplete evidence. A claim supported
by all observations can still be wrong when the observations were shuffled.

**Coordinates.** In both release tables, read `failure_000` through
`failure_111` in client, dependency, context order. One means failure.
In the calendar study the compiler occupies the client position. After
undoing the display swap, `x` always denotes the client and `y` the
dependency, in both prediction columns. Any other label withholds a sole
trigger. A `*_reversion` indicator means that 111 failed and reverting
just that switch passed. When 111 passes, all three indicators are zero.
These measurements cannot resolve maintenance responsibility.

## Inside the archive

- **main** holds the two scored acquisitions, randomized presentation
  decks, compressed policy traces, model receipt and report. Seed 271828
  is first. Seed 314159 repeats the acquisition. Each trial row contains
  workload, physical cell, trial index, exit code, deterministic draw
  and standard-error digest. Exit 0 passed. Codes 42, 43, 44 and 45 record
  a library symptom, calculation error, context condition and intermittent
  event. A05 also permits −11 for a crash after the operation marker.
- `main/replay-<seed>` stores steps as a relation, an optional assigned desk
  and the next request. A null request closes a decision. A transcript
  digest binds each sequence to the replies reconstructed from the deck
  and acquisitions. **extra** holds sensitivity controls and a separate
  three-way stopping rule. **review.json** and **recovery.json** contain
  additional counts and the single-reversion analysis.
- **grid** holds the stable-function and perturbed-count model checks.
  **repeat-model.json** is a second training receipt. The files contain
  predictions and training summaries. They do not include weights.
- **paired**, **calendar**, **interop**, **follow-up** and **patches** preserve
  installations and observations as JSON records. Adjacent windows can
  share measurements. Historical checks use later releases and cannot
  change a contemporaneous claim.
- **transfer-setup** retains the first paired study including the
  [blocked warning case](../../docs/TRANSFER_AMENDMENT.md). This setup
  is compared with the completed paired experiment. The initial engineering
  measurements before the [runtime amendment](../../docs/INTERVENTION_RUNTIME.md)
  are in the 2.0 archive. Its [effective limits](../interventions-v2.0/process-limits.jsonl)
  and [setup evidence](../interventions-v2.0/setup/) are listed separately.

For v1 use its [separate correction record](../correction-2026/README.md).
No historical release asset or archived observation was replaced.

## Additional checks

After verification run `python -S -m scripts.check_research_tables`.
It compares 387 entries from nine published result tables with the
checked evidence and with the specified always-withhold comparator.
The check covers table entries, leaving interpretation and surrounding
prose for human review.

Run `python -S -m scripts.replication.overlap` for the post-hoc check
of how many count vectors occurred in training. Read the
[classifier results](../../docs/COUNT_MODEL_RESULTS.md) for the distinction
between unseen inputs and unseen library identities. The [Python version
note](../interventions-v2.0/README.md#python-version-note) explains how
the blocked predecessor is checked on Python 3.11.
