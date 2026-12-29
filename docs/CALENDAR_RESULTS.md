# What happens when we select upgrades by date?

**There was no invariant single-component trigger in any of the 12
adjacent-year windows.** All 12 longer windows also lacked a single
trigger. Always withholding therefore got 12/12 in each group. This
sample can reveal overclaiming and inaccurate predictions. It has **no
denominator for single-trigger recall**.

[Selection plan](../radar_calendar/PROTOCOL.md) · [Versions and commands](../radar_calendar/README.md) ·
[All measured tables](../evidence/interventions-v2.1/calendar.csv) ·
[Policy counts in both slot orders](../evidence/interventions-v2.1/release-policies.csv)

We crossed four year-end TypeScript compilers with 14 distinct versions of
four declaration packages and two settings for declaration checking. Five
fresh Node processes for each combination in each acquisition gave 1,120
checks. Each required an independent type error in a control file. We
excluded that error when scoring the consumer. No application JavaScript
was executed.

The two acquisitions agreed on every outcome and the recorded diagnostic
counts. Thirteen of 112 distinct configurations failed the check. These
are configurations, not independent incidents.

| Library | Configurations | Failing with declaration checking skipped | Failing with declaration checking on |
|---|---:|---:|---:|
| Zod | 32 | 1/16 | 4/16 |
| Immer | 32 | 0/16 | 0/16 |
| ts-pattern | 32 | 3/16 | 5/16 |
| Superstruct | 16 | 0/8 | 0/8 |

The compiler can still report syntax errors when declaration checks are
skipped. A single parse problem may cause many diagnostics. The number of
diagnostics is neither a count of bugs nor a measure of harm.

## Why an endpoint test can miss the problem

Let C, D and E denote the later compiler, later library and enabled
declaration checking. Read the failure bits in 000 through 111 order.

| Failure bits | Interpretation for these eight cells | Adjacent windows | Longer windows |
|---|---|---:|---:|
| 00000000 | No failure | 9 | 7 |
| 00110000 | D with the older compiler | 1 | 2 |
| 00010000 | D with the older compiler and E | 1 | 1 |
| 00010001 | D and E | 1 | 1 |
| 00110001 | D with either the older compiler or E | 0 | 1 |

All three adjacent ts-pattern deployments passed at both endpoints. In
two of them, intermediate combinations failed. The complete year-end
upgrades therefore mask compatibility effects that matter if a user
upgrades a library before the compiler. Two adjacent Superstruct snapshots
leave the package unchanged. We retained those controls.

One adjacent window and two longer windows ended in failure. All three
share the **same 2025 Zod endpoint**. Each passed after changing just the
package version or just the setting. Relaxing a compiler check can remove
a warning or error without resolving its cause.

## Predictions on unread configurations

Each row shows the default slot order. Count one read per requested cell,
regardless of how many other windows use it. A forecast is scored only
when a policy returned a deterministic pattern and left a cell unread.
An em dash means there are no such predictions.

| Policy | Adjacent correct | Reads | Forecast errors | Longer correct | Reads | Forecast errors |
|---|---:|---:|---:|---:|---:|---:|
| Always withhold | 12/12 | 0 | — | 12/12 | 0 | — |
| Registered four | 12/12 | 48 | 3/44 | 11/12 | 48 | 4/40 |
| Adaptive | 12/12 | 27 | 3/69 | 11/12 | 30 | 6/66 |
| Unrestricted four | 12/12 | 48 | 3/48 | 12/12 | 48 | 6/48 |
| Five including endpoints | 12/12 | 60 | 0/30 | 12/12 | 60 | 1/27 |
| Single-trigger rule | 12/12 | 26 | — | 12/12 | 28 | — |
| Full table | 12/12 | 96 | — | 12/12 | 96 | — |

**Worked error.** From 2022 to 2025 the adaptive rule tested 000, 111,
011, 010 and 100. It blamed Zod alone. Configuration 110 contradicts it.
The new compiler and new library passed together with declaration checking
skipped. The full answer was outside the stable taxonomy. The unrestricted
four-cell method correctly withheld a sole trigger while predicting a pass
at 010, which failed. The adaptive error occurred in both slot orders.
The one-rollback policy changed its full relation on 3/12 adjacent and
5/12 longer windows under swapping, without changing its three-way result.

## Compatibility limits

Zod 4.3.4 [documents testing on TypeScript 5.5 or later](https://github.com/colinhacks/zod/blob/v4.3.4/packages/docs/content/index.mdx#L129-L133).
In particular, the mixed 2022–2025 example includes an unsupported compiler.
Do not present that result as a bug in Zod. The adjacent 2024–2025 window
uses TypeScript 5.7.2 and 5.9.3 with strict mode. Under the original CommonJS
configuration, both produced 49 diagnostic messages with code
[TS1259](https://github.com/microsoft/TypeScript/blob/v5.9.3/src/compiler/diagnosticMessages.json#L834-L837)
on Zod 4.3.4 with declaration checking enabled. This points to a setting
outside the three tested switches. See the [post-hoc configuration
check](INTEROP_CHECK.md). Both import options cleared the errors with
declaration checking still on. All 40 reference checks matched, and
all 80 checks with an added option passed. The two options are related.
The check did not run emitted JavaScript.

Year-end selection avoided choosing versions for a known failure. The
library list, programs and configuration are still judgments by the study
authors. All four families share TypeScript. Adjacent and longer windows
reuse observations. There is no random sample of upgrades or production
reliability estimate.
