# Can the Zod check pass without disabling declaration checking?

**Post-hoc plan, 29 December 2026.** The [calendar panel](CALENDAR_RESULTS.md)
showed the same deployed failure in three overlapping comparisons. On
TypeScript 5.7.2 and 5.9.3 the errors on Zod 4.3.4 all had code 1259,
about default imports. This prompted the following check. It changes no
previous cell, classification, gate or denominator.

Hold declaration checking **on**, keep CommonJS, Node resolution, ES2020,
strict mode and no emit, and use the exact Zod consumer, pinned runtime
and independent control from the calendar study. Restrict the follow-up
to the adjacent 2024–2025 window, since both compilers meet Zod 4.3.4's
documented TypeScript version requirement.

| Arm | Additional compiler options |
|---|---|
| Reference | None |
| Synthetic imports | allowSyntheticDefaultImports enabled |
| Module interoperability | esModuleInterop enabled |

TypeScript [documents that the interoperability setting enables synthetic
default imports](https://github.com/microsoft/TypeScript-Website/blob/v2/packages/tsconfig-reference/copy/en/options/esModuleInterop.md).
We expect both options to clear this diagnostic on the tested compilers.
That is an informed prediction after seeing the diagnostic code. The two
arms are related, not independent evidence. The [synthetic default
imports setting](https://github.com/microsoft/TypeScript-Website/blob/v2/packages/tsconfig-reference/copy/en/options/allowSyntheticDefaultImports.md)
concerns type checking. With no JavaScript emitted or executed here, none
of these observations establishes runtime correctness.

Cross both year-end versions of TypeScript and Zod with all three arms.
Use five new processes per cell and two clean installations with the
existing acquisition seeds. This gives 120 type checks. Compare each
reference diagnostic count and code with the corresponding calendar
measurement. Retain every trial. If the reference differs, any installation
fails, or repeated measurements disagree, withhold a stable comparison.
Report the full table, including an unsuccessful alternative. This test
does not estimate how well an investigator could have selected an option.

## Replication

Use the [calendar input and output directories](../radar_calendar/README.md).
The [follow-up runner](../scripts/replication/interop.py) uses the original
checker with three explicit option settings. It validates the options
returned by each program, the TS2322 control and the diagnostic counts.
Runs are grouped by compiler and acquisition. The 30 requests in a group
are randomized across two library releases, three settings and five trials.

```bash
python -m scripts.replication.interop run "$WORK/inputs" "$WORK/npm" "$WORK/calendar" "$WORK/interop"
python -m scripts.replication.interop verify "$WORK/calendar" "$WORK/interop"
```

## Results

All 120 checks completed. Every reference matched the corresponding
calendar observation on diagnostic counts and codes (40/40). Each entry
in the [result table](../evidence/interventions-v2.1/interop.csv) below
counts failures in five processes per acquisition. The second acquisition
used a fresh installation on the same host.

| TypeScript | Zod | Reference | Synthetic imports | Module interoperability |
|---|---|---:|---:|---:|
| 5.7.2 | 3.24.1 | 0/5 + 0/5 | 0/5 + 0/5 | 0/5 + 0/5 |
| 5.7.2 | 4.3.4 | 5/5 + 5/5 | 0/5 + 0/5 | 0/5 + 0/5 |
| 5.9.3 | 3.24.1 | 0/5 + 0/5 | 0/5 + 0/5 | 0/5 + 0/5 |
| 5.9.3 | 4.3.4 | 5/5 + 5/5 | 0/5 + 0/5 | 0/5 + 0/5 |

Each failing reference returned 49 TS1259 diagnostics in library declarations.
Both options cleared all diagnostics on the tested programs with declaration
checking still enabled. The separate type-error sentinel fired in all 120
checks. The repeated errors refer to the same import pattern. They do
not represent 49 independent regressions.

This is a counterexample to treating the original three switches as an
exhaustive list of interventions. A fourth setting can change a result
without changing either package or skipping declaration checks. A team
should check its loader, output and runtime behavior before adopting an
option. These runs examined only TypeScript diagnostics.
