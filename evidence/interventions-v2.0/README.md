# The blocked interventions-v2.0 run

**Disposition · BLOCKED_INTERPRETATION** in both acquisitions. The complete
rule matched 456/480 core presentations in each acquisition. The apparent
95% exceeded the performance cutoff. An independent check of actual library
behavior showed that the expected pattern was wrong for a selected API.
The benchmark's own integrity rule takes precedence. Do not cite this score
as evidence of successful attribution.

[Diagnosis and correction plan](../../docs/MARKED_AMENDMENT.md) ·
[Original protocol](../../radar_v2/PROTOCOL-2.0.md) ·
[Original source](https://github.com/Smkzz/radar-bench/tree/62b1c931e7f179496e1443f95247d50ea3fa0185) ·
[File index](records.json) · [Archived records](records.zip)

## Check the failure

From the repository root with Python 3.11–3.13, run the following command.
No library downloads or model weights are required.

```bash
python -S -m scripts.replication.previous verify
```

A successful verification means the block reproduced. The verifier restores
the original study ID, [plan](../../radar_v2/PROTOCOL-2.0.md) and
[client](../../radar_v2/frozen/probe-2.0.js) in a temporary copy of the
unchanged research modules. It checks all source hashes, reruns the original
scorer and separately recounts differences between the trial exits and the
intended mechanisms. Only source from the checkout is executed. No script
runs from the archive.

For direct inspection, replace `radar-original` below with a new directory.

```bash
python -m scripts.replication.records --public evidence/interventions-v2.0 extract radar-original
```

| Path in the archive | Content |
|---|---|
| preliminary | Two engineering runs before [the runtime amendment](../../docs/INTERVENTION_RUNTIME.md). All 12,480 trial identities and exits matched the more strictly bounded run. |
| main/run-* | Two fresh acquisitions with verified process limits. The same 14 unexpected binary cells occurred in both. Each acquisition has 13 families × 12 workloads × eight cells. |
| main/replay-* | Randomized decks plus all 13 policy histories for both acquisitions. Each policy produced 936 decisions per acquisition, including challenges and the retrospective panel. |
| main/model.json | Three synthetic fits with training receipts and their predictions on the flawed evaluation panel. Evaluation scores from these vectors are blocked. |
| main/report.json | The original results, integrity failures, metadata tests, family breakdowns, model summaries and source fingerprints. |

The marked mismatch affected six workloads. In each acquisition, 70 trials
failed unexpectedly. In another 20, a library failure came before a different
expected failure. The [six-call diagnostic](setup/marked.json) explains both
effects. The archive retains all 82 files, including the measurements that
led to the correction. The strictly bounded acquisitions and the earlier
engineering runs each contain 12,480 workload processes. They are separate
runs on the same host.

The [paired-release](paired-releases.csv), [neighboring](follow-up.csv) and
[maintenance](maintenance.csv) tables were published alongside this work.
They belong to separate studies and use no marked trials. The other setup
records concern the [T3 warning amendment](../../docs/TRANSFER_AMENDMENT.md)
and [process limits](process-limits.jsonl).

The [2.1 correction](../../radar_v2/PROTOCOL.md) keeps both decks, the
release pairs, labels and thresholds fixed and remeasures the entire panel.

## Python version note

The original report used Python 3.12. Python 3.11's floating-point sum
gave 0.225 for the lower bootstrap endpoint of the full versus fixed-four
comparison in each acquisition. The published value is
0.22500000000000003. The two values differ by one representable step.
[Python 3.12 changed how it sums floats](https://docs.python.org/3/library/functions.html#sum).
We compared all fields. These two endpoints were the only differences.

On Python 3.11, the [archive check](../../scripts/replication/legacy_numbers.py)
replays all 10,000 resamples for the two comparisons with both native
summation and math.fsum. It requires exact equality with the native
recalculation and with the published endpoints respectively. Every
other field must match exactly. On 3.12 and 3.13 the original verification
runs directly. Neither archive nor the original scorer was edited.
