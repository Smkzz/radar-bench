# Historical follow-up across neighboring releases

**Exploratory plan, 29 December 2026.** The original five contrasts, the
prior A01 recovery check and public issue histories are known. This separate
plan precedes the neighboring-release measurements. It changes no benchmark
denominator, adjudication, decision rule or label. The question is whether
the **same check** kept failing in the next stable release.

For each historical case keep the reference and reported release, plus the
closest lower and higher stable versions by version order with non-yanked
PyPI wheels for the same CPython ABI and Linux x86-64 architecture. Collapse
duplicates within each case. Use ordinary three-part releases only.
For the SciPy release candidate this makes the next version 1.15.0 final.
The old pandas pickle writer stays at 1.3.4 even for the adjacent tests.
The metadata inventory is a 29 December 2026 snapshot. Release availability
at the original cutoffs is a separate question.

| Case | Additional lower version | Reference | Reported | Next stable | Failure criterion |
|---|---|---|---|---|---|
| A01 | 2.0.3 | pandas 1.3.4 | 2.1.0 | 2.1.1 | Read exception for a fixed 1.3.4 pickle. A successful read must match exactly. |
| A02 | Same as reference | SciPy 1.14.1 | 1.15.0rc1 | 1.15.0 | The specified read-only spline round trip raises the documented exception. |
| A03 | Same as reference | pandas 1.3.5 | 1.4.0 | 1.4.1 | The returned dictionary deviates from 42 followed by literal Python None. |
| A04 | Same as reference | pandas 2.1.4 | 2.2.0 | 2.2.1 | Update emits the specific downcasting FutureWarning. Updated values must match. |
| A05 | Same as reference | pandas 3.0.3 | 3.0.4 | 3.0.5 | The specific failure during the timestamp conversion check. |

As of collection, [PyPI marked pandas 3.0.4 as yanked](https://pypi.org/pypi/pandas/3.0.4/json)
for reported datetime-related crashes. Its archived wheel is only used for
the offline historical comparison. No use in a production build is implied.

## Measurements

- Use the existing [historical operations](../radar_v2/probe.py), support
  wheels and pinned images, with [six additional records](../scripts/replication/follow_up.json).
  Install in a private directory per version. Check every distribution and
  version in each trial. Keep the operating inputs and support packages
  fixed within each family, including six 1.16.0 for A04.
- Use two new installations with seeds 271828 and 314159. Per acquisition
  randomize the order of five fresh processes for each of the 16 case and
  version combinations. That gives 160 test processes, plus one pickle
  preparation per acquisition. A01 reads the same bytes across all trials.
  Report every failure count. Mixed or differing results preclude a stable
  conclusion on that version. A missing row or unknown process exit blocks
  the report. Preserve failed attempts.
- On A03, independently record the dtype, the serialized missing-value type,
  whether 42 survived and whether pandas still regards the other value as
  missing. A literal representation change need not imply loss of information.
  On A04 a warning can coexist with the requested update. These distinctions
  are material to interpreting an alleged failure.
- Describe changes in the observed predicates only. A passing later version
  cannot establish a fix commit, intent or who should repair a defect. No
  incident selection or model tuning follows from these checks.

## Reproduce

From the repository root, use the same inputs directory as the main study,
with the images prepared as described in the [run instructions](../radar_v2/README.md).

```bash
python -m scripts.replication.follow_up fetch "$WORK/inputs"
python -m scripts.replication.follow_up run "$WORK/inputs" "$WORK/follow-up"
python -m scripts.replication.follow_up verify "$WORK/follow-up"
```
