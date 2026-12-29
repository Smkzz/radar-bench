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
