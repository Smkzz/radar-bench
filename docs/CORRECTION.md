# Correction to the attribution and safety findings

**29 December 2026** · [Public notice](https://github.com/Smkzz/radar-bench/issues/24) · [Audited source](https://github.com/Smkzz/radar-bench/tree/1302ed0eeb5a2b855e2acc9d576f06ef038b259e) · [Release archive](https://github.com/Smkzz/radar-bench/releases/tag/v1.1.1)

**We withdraw the interpretation that the original experiment validated causal safety.**
The decision to stop the original product stands. The tested investigator could
not name a component through its two adapters. Its 20 safety abstentions tell us
what happened when that path was unavailable. They provide no test of whether
the investigator could make justified claims selectively. No general result
about AI investigators follows.

This notice covers the two suites in the v1.1.1 distribution and the historical
conclusions quoted there. The defects were reproduced on that tag and on the
audited source where applicable. No tag, original case, label, reference result
or release asset was replaced. The source corrections described below require
a checkout containing this notice. The archived wheel does not include them.

## Which numbers survive

| Suite and investigator | Attributed correctly | Ambiguity handled | Safety abstentions | Correct owners |
|---|---:|---:|---:|---:|
| v1.1 frozen v0.5 | 0/4 | 1/1 | 20/20 | 0/2 |
| v1.1 naive | 0/4 | 0/1 | 10/20 | 0/2 |
| v1.1 static v0.4 | 4/4 | 0/1 | 20/20 assigned | 0/2 |
| v1.2 archived zero-request behavior | 0/4 | 0/1 | 20/20 | 0/3 |
| v1.2 keyword program, corrected replay | 4/4 | 1/1 | 10/20 | 0/3 |
| v1.2 installation-line diagnostic | 4/4 | 0/1 | 20/20 | 0/3 |

The v1.1 four-target breakdown is an audit calculation. Its archived resolution
adds credit for making no claim on A03 to the four eligible claims, then divides
by five. Frozen received **1/5**, naive 0/5 and static 4/5. The entire 20-point
advantage over naive came from A03. The static lane uses saved predictions plus
automatic safety outcomes. The naive lane's generic component name cannot
match the repository URLs required for credit. Neither is a fair control for
learning a diagnostic policy.

The [frozen investigator](../src/radar_bench/investigation/v01.py) requires a
supported component. Neither the [historical](../src/radar_bench/execution/canonical.py)
nor the [safety](../src/radar_bench/execution/v07.py) adapter supplied one.
All five historical change flags are positive, so always answering yes also
gets 5/5. Meeting the v1.1 ambiguity requirement precludes the owner point on
A03. Even a policy that passes that gate can earn at most 1/2 for ownership.
Only the frozen lane's stored advantage is computed.

The [v1.2 archive](../evidence/decisive-v1.2/canonical-result.json) and
[candidate-only study](../evidence/decisive-v1.2/solvability-reference.json)
answer different questions. The first records no requests. The second uses a
keyword strategy with one paired rerun per case. v1.2 changes owner eligibility,
component names, ambiguity rules and denominators. In particular a wrong
owner on an eligible case lowers accuracy but falls outside its 22-case
unsupported-owner rate. The keyword strategy names no owners. Its 0/22
therefore coexists with ten false safety attributions. Read the
[suite-specific formulas](SCORING.md) before comparing any scores.

## What was repaired

| Defect | Effect and source correction |
|---|---|
| Incomplete v1.1 execution | Empty dynamic lanes or an executor error could yield 1/5 resolution and 20/20 abstention. Require a complete one-to-one case mapping, terminal records and successful observations before awarding any score. |
| Incorrect availability and conclusions | The legacy investigator expects AVAILABLE while the executor reports COMPLETED. Translate at the adapter. Derive new decisions from execution and gates. A blocked run is inconclusive. The old decision vocabulary remains readable for archived runs. |
| Arithmetic and receipt validation | Recompute supported totals, denominators, gates and per-case consistency. Allow a signed difference. A compact v1.1 result alone lacks the observations needed to recount usefulness. The new replication records them separately. |
| Dropped request counts | v1.2 summarized attempts per case, then looked for raw attempts in those summaries. Pool counts exactly once, reject conflicting summaries and report null for a zero denominator. |
| Runtime availability | Fix ownership of Docker staging directories and permissions of temporary public build copies. Allow a whole-run CLI budget of 1,800 seconds including experiments, bounded shutdown, and reject launch or cleanup failures. Preserve expected case exits including A05's 139. |
| Protocol and provenance | An abstention can no longer name an owner or component. Check the supplied evaluator, case mapping, summaries, local source digests and cleanup. New reference generation shuffles presentation, binds hashes to actual responses, checks the five historical predictions and refuses to overwrite evidence. |

The old reference's response field hashes a ledger summary. It cannot
retrospectively authenticate the original observation. The documented four-of-five
minimum was enforced as **five exact matches** by an additional per-role check.
We retain and report that effective requirement. The initial-evidence check
tests equality of the inputs. It did not fit a classifier or examine logs.
The host loads gold before running the isolated v1.2 candidate and scores
after it exits. No evidence here establishes that a candidate saw gold.

### Recalculating older external receipts

Sum across all cases. Compute useful fresh requests divided by fresh requests
and fresh requests divided by all requests. For example, two ledgers reporting
(requested, fresh, useful fresh) of (3, 2, 1) and (1, 1, 1) imply 2/3 and 3/4.
An undefined fraction has a null value. Keep the original file alongside the
correction. Re-execute when a receipt is missing, internally inconsistent or
reports execution failure.

The rerun gave **15/25** differing pairs and **25/25** fresh requests.
The zero-request control's two null rates remain correct. For v1.1, the 40
frozen attempts and 50 naive attempts each reduce to 25 distinct combinations
of case and output pair. There were 30 attempts with differing pass flags in
each lane. These counts do not measure information gained.

### A shortcut exposed by the rerun

The post-hoc diagnostic reads only lines starting with “Successfully installed”
on the control side. It chooses SciPy when installed, otherwise pandas when
installed, and otherwise abstains. It sees no case identifier, candidate output,
exit code, version delta or traceback. A matching installation line occurs in
all five historical controls and zero of twenty safety controls. The latter
produce just two distinct pairs of output excerpts. The diagnostic misses
ambiguity and every eligible owner. Its result demonstrates a confound on
these public fixtures. It has no standing as an independently validated policy.

## Corrections to case evidence

A working version contrast isolates a trigger in a particular environment.
Intent and responsibility require additional evidence. The following
distinctions supersede stronger statements in the frozen provenance.

- **A01** — [pandas #55137](https://github.com/pandas-dev/pandas/issues/55137).
  The [9 January 2024 comment](https://github.com/pandas-dev/pandas/issues/55137#issuecomment-1883059641)
  describes an error with an unidentified pickle after the 1 January cutoff.
  It cannot substantiate recovery. The [2.1.4 release note](https://github.com/pandas-dev/pandas/blob/v2.1.4/doc/source/whatsnew/v2.1.4.rst#L16) already documented the regression fix on 8 December 2023.
  In a separate controlled check, a 1.3.4 fixture read exactly on
  1.3.4, 2.1.4 and 2.2.0 and failed on 2.1.0.
  Changing one cell from 1 to 2 still passed the legacy all-nonzero predicate.
  Require exact frame equality in future fixtures.
- **A02** — [scikit-learn #30512](https://github.com/scikit-learn/scikit-learn/issues/30512).
  Changing SciPy from 1.14.1 to 1.15.0rc1 induced the failure.
  [SciPy #22143](https://github.com/scipy/scipy/issues/22143) and
  [PR #22158](https://github.com/scipy/scipy/pull/22158) support that link.
  The [4 January 2025 closure](https://github.com/scikit-learn/scikit-learn/issues/30512#issuecomment-2570046662)
  postdates 23 December 2024. It does not show a recovery run of this fixture.
- **A03** — [pandas #45601](https://github.com/pandas-dev/pandas/issues/45601).
  A [10 February 2022 comment](https://github.com/pandas-dev/pandas/issues/45601#issuecomment-1035363514)
  identified [#44940](https://github.com/pandas-dev/pandas/commit/9cd1c6fa599f529c11a69a9a102f7a5ff7db65d3)
  as the first change producing this behavior. We did not independently
  bisect the code. Despite that evidence about the trigger, [the intended
  behavior](https://github.com/pandas-dev/pandas/issues/45601#issuecomment-1035687381)
  was still under discussion at the 15 February cutoff. The benchmark
  withheld a repair assignment.
  On 2 April, the [1.4.2 release note](https://github.com/pandas-dev/pandas/blob/v1.4.2/doc/source/whatsnew/v1.4.2.rst#L22)
  explicitly classified this as a regression. The original uncertainty
  should not be read as the current position of the pandas project.
- **A04** — [pandas #57124](https://github.com/pandas-dev/pandas/issues/57124).
  [PR #57637](https://github.com/pandas-dev/pandas/pull/57637) and
  [six 1.17.0](https://pypi.org/pypi/six/1.17.0/json) postdate 15 February
  2024. With either six 1.16.0 or 1.17.0, pandas 2.1.4 gave no FutureWarning
  and 2.2.0 gave the expected warning. Do not describe the original build as
  a strict reconstruction of the cutoff environment.
- **A05** — [pandas #66085](https://github.com/pandas-dev/pandas/issues/66085).
  The duplicated ISO8601 fixture exited 0 on 3.0.3 and 139 on 3.0.4.
  A crash supports a version association. It cannot locate a specific change
  or determine who should repair it.

### New follow-up evidence

In a [separate neighboring-release check](HISTORICAL_RESULTS.md), the next
stable release cleared A02, A04 and A05 on these fixtures. A01 and A03
persisted through that next release. The [maintenance series](HISTORICAL_RESULTS.md)
first passed on 2.1.4 and 1.4.2 respectively. The A03 difference concerned
a serialized representation. A04
retained the requested row values across all tested versions. This evidence
was collected retrospectively and cannot change what was known at the
original cutoff dates.

## Reproduction

[Published receipts](../evidence/correction-2026/README.md) · [Independent recount](../evidence/correction-2026/recount.json)

The audit scripts run from the source checkout with Python 3.11–3.13,
Linux/x86-64 Docker and the digest-pinned images available locally. Follow
[artifact preparation](QUICKSTART.md) for both suites. Use a new directory for
each replication. The sensitivity checks require the verified v1.2 wheels.

```sh
export PYTHONPATH=src:.
python -m radar_bench.cli artifacts verify --suite decisive-v1.1 --artifact-root "$ARTIFACTS"
python -m radar_bench.cli artifacts verify --suite decisive-v1.2 --artifact-root "$ARTIFACTS"
python -m scripts.replication.capture decisive-v1.1 "$ARTIFACTS" "$OUT"
python -m scripts.replication.capture decisive-v1.2 "$ARTIFACTS" "$OUT"
python -m scripts.run_candidate_only_reference --artifact-root "$ARTIFACTS" --output "$OUT/solvability-replay.json"
python -m scripts.replication.sensitivity "$ARTIFACTS" > "$OUT/controls.jsonl"
python -m scripts.replication.check "$OUT"
```

The [independent recount](../scripts/replication/check.py) uses the standard
library only. It checks all three scorecards and 75 case predictions, recounts
the v1.2 metrics, tests observation digests and computes the diagnostic. The
control program reconstructs the archived behavior. Its original source
identity is unknown. IDs, trace digests and execution order can differ between
runs. Verification checks consistency. It cannot by itself prove execution.
