# The J03 contrast failed its integrity check

**29 December 2026. The original interventions-v2.0 study is blocked.**
All 13 families ran twice. Comparing the trials with the specified tables
exposed a fixture error in one family. We retain every family and every
threshold. There is no valid performance conclusion from the 2.0 study.

The [original report and observations](../evidence/interventions-v2.0/README.md)
are archived. The full rule matched 456/480 primary presentations on each
acquisition. This passed the numeric accuracy gate. The fixture integrity
check failed both times and the independent trial counter rejected J03.

## What went wrong

The [original plan](https://github.com/Smkzz/radar-bench/blob/8a3ed9be9c0a0b5dae698335f1e11010a1ce2891/radar_v2/PROTOCOL.md)
described removal of a default. The [8.0.1 option history](https://github.com/markedjs/marked/blob/v8.0.1/docs/USING_ADVANCED.md#L63)
lists a historical default of true for the removed `headerIds` option.
We incorrectly assumed that applied to 7.0.5. Its [actual default is false](https://github.com/markedjs/marked/blob/v7.0.5/src/defaults.ts#L13).
Its [renderer](https://github.com/markedjs/marked/blob/v7.0.5/src/Renderer.ts#L52-L59)
creates an ID only on request. The [8.0.1 renderer](https://github.com/markedjs/marked/blob/v8.0.1/src/Renderer.ts#L43-L45)
does not implement that option.

We checked three calls using the exact Node and package bytes from the
original study. The input is `# North`. The table omits the final newline.

| Options | marked 7.0.5 | marked 8.0.1 |
|---|---|---|
| Omitted | `<h1>North</h1>` | `<h1>North</h1>` |
| `{headerIds: false}` | `<h1>North</h1>` | `<h1>North</h1>` |
| `{headerIds: true}` | `<h1 id="north">North</h1>` | `<h1>North</h1>` |

The enabled option also produces a deprecation warning in 7.0.5.
The [six recorded outputs](../evidence/interventions-v2.0/setup/marked.json)
include the warning. Run this from the checkout after fetching the inputs.

```bash
python -m scripts.replication.heading "$WORK/inputs" evidence/interventions-v2.0/setup/marked.json
```

## Consequences for 2.0

The legacy consumer required a heading ID but used the default call on
both versions. Each acquisition had **14 discordant cells**, covering
four core workloads (w01, w02, w03, w06) and both challenges (w10, w11).
These cells produced 70 unexpected failures per acquisition. Another 20
trials per acquisition failed for a different reason than expected. On
w03 or w11, the library check could fail before the payment or context
check. That distinction disappears if one records only pass and fail.

The raw outcome mismatch triggered the investigation while candidate
replay was in progress. We compared the two tagged upstream sources and
ran the six calls before inspecting any model or policy scores. Both
acquisitions, the original decisions and the failed gate belong in the
public record. Matching the engineering run did not catch a shared
assumption about the library. Comparison to a declared expectation did.

## Correction plan for interventions-v2.1

This is a **post-hoc repair**. We know the outcomes of 2.0, including the
corrected single-library example above. A new measurement cannot restore
blindness. This plan is filed before collecting the 2.1 matrices.

1. Keep the two package versions. Change only the legacy J03 call to
   explicitly request the ID. Keep the existing consumer check and the
   portable client. The tested change is **removal of support for an
   explicitly requested option**. It is an intentional compatibility change.
2. Run all 12,480 process trials again in clean installations under the
   [verified limits](INTERVENTION_RUNTIME.md). Keep both acquisition seeds,
   every workload, family, comparator, threshold, intervention and answer
   rule. Check the exit code for every trial as well as binary agreement.
   Expect exactly 90 different exits per acquisition, all on J03, including
   70 binary changes. Record any other difference and investigate it.
3. Reuse the two randomized 2.0 presentation decks, including their IDs
   and order, for the paired correction. This decision precedes inspection
   of the metadata results. The new suite identifier has the same length.
   Require unchanged metadata counts and permutation results. A metadata
   warning still blocks interpretation.
4. Rerun every policy and refit the three count classifiers on the same
   synthetic training schedule. Retain all seeds. Verify that training
   receipts agree where independent of the evaluation vectors. Keep the
   paired, historical and calendar studies separate and unchanged. They
   make no use of J03.
5. Apply the original gate unchanged. Report the stronger short panels,
   model diagnostics and post-hoc checks separately. A failure stays
   visible under its own identifier.
