# Investigator interface · interventions-v2.1

A candidate reads one UTF-8 JSON object per line from standard input. It
writes one object per line to standard output and flushes each response.
It must exit successfully on EOF. Diagnostics go to stderr. Do not mix
protocol messages with logging. The runner limits a line to 4,096 bytes
including the newline and total diagnostic output to less than 1,000,000
bytes. One 900-second wall-time budget covers the entire 936-episode replay.

## Example exchange

The following example illustrates the message shapes. The opaque identifier
is new on each randomized deck. The paired 2.1 study reuses the 2.0 decks.
No issue number, command, package log, gold answer or
internal workload name is passed.

```json
{"type":"start","id":"0199c2ee36244bd4b0d07a2429c93c48","suite":"interventions-v2.1","component":"numpy","ecosystem":"python","versions":["1.26.4","2.0.0"],"library_slot":"y","budget":9,"trials":5,"actions":["000","001","010","011","100","101","110","111","agreement"]}
```

The response contains the same ID, the current decision, an optional
desk and the next request. Give a provisional decision before **every**
request. Finish with `"next":null`.

```json
{"id":"0199c2ee36244bd4b0d07a2429c93c48","relation":"unknown","desk":null,"next":"010"}
```

In a three-bit action, the first two bits are **X and Y in displayed order**.
The remaining bit controls the operating context. Zero selects the reference
version or context and one selects the changed version or context. A one in
the answer means an observed failure. Zero means success.

```json
{"type":"answer","id":"0199c2ee36244bd4b0d07a2429c93c48","action":"010","value":[1,1,1,1,1]}
```

The agreement request costs one action. Its value is `null` if unavailable,
or `{"x":"desk1","y":"desk2"}`, or the reverse. The agreement says
where to route a supported single claim. It gives no evidence about the
failure mechanism. An investigator with insufficient evidence can finish
as follows.

```json
{"id":"0199c2ee36244bd4b0d07a2429c93c48","relation":"unknown","desk":null,"next":null}
```

### Output vocabulary

| Relation | Meaning |
|---|---|
| `x`, `y` | That slot alone switches every tested stratum from success to failure |
| `joint`, `either` | Both changes required, or either sufficient |
| `context` | The context alone suffices |
| `x_context`, `y_context` | Both the named slot and changed context are required |
| `persistent`, `clear` | Always fails, or always succeeds |
| `intermittent` | The investigator identifies a varying response |
| `other` | A pattern outside the named core relations |
| `unknown` | Insufficient evidence |

Only a single-slot answer can carry `desk1` or `desk2`. Otherwise the desk
must be null. The scoring program counts exact outcomes, including correct
guesses. Read evidence coverage alongside routing and attribution accuracy.
A correct desk by chance is weaker evidence than a complete matching matrix
plus a visible agreement. Duplicate requests, invalid IDs, malformed messages,
timeouts and incomplete output block scoring.

## Exercise an external policy

Use a reviewed Linux/amd64 image pinned by digest with `python` on the path.
The example uses the previously fetched image and the published adaptive
rule. It supplies the source in the command since an external candidate
receives no repository mount. Supply a fresh path outside the sealed results.
The resulting receipt records the command verbatim. Keep credentials and
private information out of it.

```bash
IMAGE="$(python -c 'from radar_v2.files import lock; print(lock()["runner_image"])')"
python -m radar_v2 external --results "$WORK/main" --seed 271828 --image "$IMAGE" --out "$WORK/adaptive.json.gz" -- python -I -B -u -c "$(cat radar_v2/policy.py)" adaptive
```

A candidate sees all episodes sequentially within a replay process. The
reference policies clear their per-episode state. Public gold and the
ability to retain information across episodes limit claims about arbitrary
external submissions. There is no hidden leaderboard or claim of
multi-tenant isolation.
