# Calendar study · annual TypeScript upgrades

**Exploratory extension, 29 December 2026.** This plan was written during
the primary acquisitions, before checking the calendar version lists or
running any compiler tests. It changes no primary analysis. The earlier
compatibility panel deliberately selected known API changes. The additional
Python exercise selected interacting releases. A test chosen for a known
break says little about how a rule behaves on upgrades that might go well.

## Selection without screening for failure

Choose four libraries with TypeScript declarations and familiar public
operations. This is a convenience sample. For each library and the TypeScript
compiler, use the highest stable three-integer version published to npm before
1 January UTC in 2023, 2024, 2025 and 2026. These are the last four completed
calendar years. Use the registry's timestamps and retain deprecated and
unchanged versions. Freeze the resulting inventory and all operations before
the first trial. The retrospective registry excludes any releases no longer
listed. Availability does not imply official support for a version combination.

| Library | Fixed consumer operation with a numeric result |
|---|---|
| zod | Parse a number using z.number() |
| immer | Increment a numeric object field in produce |
| ts-pattern | Match a numeric value with a default branch |
| superstruct | Create a number using the number struct |

Use TypeScript's compiler API on Node 20.18.1 with the same locked runtime
and isolation as the JavaScript panel. Check a tiny, fixed program for each
library. Each result must be assignable to number. Use strict type checking,
CommonJS, Node resolution, ES2020 target, automatic type-package inclusion
disabled and no emission. Cross the compiler release (c), the library
release (d) and the setting for checking declaration files (e). At e=0 set
[skipLibCheck](https://www.typescriptlang.org/tsconfig/skipLibCheck.html)
to true. At e=1 check declarations. Syntax errors can occur under either
setting. Type checking makes no claim about execution of the application.

The worker must load the expected package's declaration files. Check the
compiler and the package manifest. Include a separate control file with
one deliberate numeric assignment to a string. Require exactly one expected
TS2322 diagnostic there and exclude only that file's error from the outcome.
No other deliberate error enters the consumer program. Capture error codes,
counts and origin categories. A diagnostic in the library, consumer or
standard library is a workload failure. An installation or configuration
failure, absent imports, missing control, unknown process exit or incomplete
trial blocks the study. If dependency metadata requires other packages,
pin and document them before measurement. Retain the failed record for any
necessary amendment. Do not select or replace a version to induce a failure.

## Accounting and decision

For each family cross every selected compiler and library release, collapsing
identical versions, with both settings. Perform five fresh Node processes
per combination. Use two new installations with different execution orders
(seeds 271828 and 314159). Each family and release pair can contribute to
multiple annual comparisons. Shared observations and slot permutations do
not increase the number of upgrade windows.

- The main calendar analysis covers three adjacent year-end comparisons per
  family, **12 overlapping tables**. Use both release pairs from the same
  start and end years. Include unchanged libraries as explicit controls.
  Report the three longer windows per family separately. They test what
  happens when an upgrade skips calendar years.
- As in the [paired-release protocol](../radar_transfer/PROTOCOL.md), present
  the first acquisition to every deterministic three-way policy, with both
  slot orders, the library name and no agreement. A policy receives only the
  binary outcome vectors it requests. Use the second acquisition for the
  invariant trigger test. A single requires a failure under the later version
  and success under the earlier version in every matched stratum. Withhold
  otherwise. Check agreement of every cell between and within acquisitions.
  Disagreement blocks a stable interpretation. Report diagnostic variation.
- Report distinct signatures, true and false claims, three-way accuracy,
  complete evidence, unqueried-cell errors, reversals, policy cost and
  unchanged-version counts. No observations of true singles means recall
  is undefined. All passing, all failing and unclassified cases stay in the
  record. No statistical test, minimum score or extrapolation to npm at large.
- Report missing and present diagnostics separately from the benchmark's
  single-trigger outcome. Neither a reported diagnostic nor a change that
  suppresses it identifies the right maintainer or a production remedy.

This tests a single compiler interacting with several declaration packages.
It supplies a different selection rule and a different operation. It cannot
provide four independent replications of a compiler change. A harmless set
of upgrade windows can measure overclaiming but cannot validate diagnostic
recall on incidents.
