# Evidence for the 29 December 2026 correction

These are new receipts from the corrected checkout. The originals remain in
[reference](../../reference) and [decisive-v1.2](../decisive-v1.2). See
[the erratum](../../docs/CORRECTION.md) for the interpretation and commands.
The aggregate is [recount.json](recount.json).

| Files | How they were collected |
|---|---|
| replay11.json, observations11.json | All three historical lanes. Compact logs retain every dynamic request type, paired flags and output digests. Null availability in the naive lane means that policy did not record this field. |
| control12.json | A zero-request program reproducing the canonical behavior. |
| keyword12.json, observations12.json | The shipped keyword program's 25 fresh requests and their evaluator responses. |
| solvability-replay.json | A separate run of the shuffled candidate-only protocol. Its identifiers differ from the keyword receipt. |
| controls.jsonl | Six sensitivity runs for pickle equality and warning reproduction with the earlier and later versions of six. These are supplemental checks, outside the two scores. |

The two source replications used Linux/amd64, Docker, Python 3.12 and
verified external wheels. The executors and capture program match
[the correction source](https://github.com/Smkzz/radar-bench/tree/e56198930e1968805283d7d8bac255b82fb82a06).
The sensitivity helper was run again after joining Docker's temporary mount
option into a single argument. Its output matched the earlier six records
byte for byte. The original source replays and this final pair agreed on
the 75 historical predictions, scorecards, gates, keyword totals and
zero-request predictions. This is repeatability in one environment.
The standard-library counter is a second implementation by the same project.

Run from the root of the source checkout.

```sh
(cd evidence/correction-2026 && sha256sum --check SHA256SUMS)
python -m scripts.replication.check evidence/correction-2026
```
