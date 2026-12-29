# Annual type-checking comparisons

See the [measured results](../docs/CALENDAR_RESULTS.md).
Read the [prior plan](PROTOCOL.md) for what this study measures. npm
publication dates select the year-end compiler and library versions. There
was no search for a window with a particular outcome. The 792 timestamp
entries and 18 archives in [the inventory](inputs.json) permit reconstruction
of the calendar rule. A separate copy of the metadata reproduced the selection
and artifact inventory before the study. No archive declared a mandatory,
optional or peer dependency in the downloaded registry metadata.

| Component | 2022 | 2023 | 2024 | 2025 |
|---|---|---|---|---|
| TypeScript | 4.9.4 | 5.3.3 | 5.7.2 | 5.9.3 |
| Zod | 3.20.2 | 3.22.4 | 3.24.1 | 4.3.4 |
| Immer | 9.0.16 | 10.0.3 | 10.1.1 | 11.1.3 |
| ts-pattern | 4.0.6 | 5.0.6 | 5.6.0 | 5.9.0 |
| Superstruct | 1.0.3 | 1.0.3 | 2.0.2 | 2.0.2 |

The four programs appear in [trials.py](trials.py). No library code runs.
The [checker](compile.js) invokes the selected compiler in a fresh process
and inspects its pre-emit errors. It requires the intended declaration files,
the expected compiler and library versions and a separate control diagnostic.
The outcome counts all remaining errors. Several diagnostics can reflect
one parsing problem. Counts are recorded for transparency and carry no
severity weights. The receipt includes diagnostic counts by code and
origin, plus the first three locations.

Changing the setting for declaration checking can suppress errors, and
changing compiler versions can restore compilation. A pass establishes only
that the selected checker accepted the program under that configuration.
The study does not test JavaScript runtime behavior, declared support for
every version pair or any correctness property of a production application.

## Reproduce

From the repository root, prepare the same image and Node archive as the
[main study](../radar_v2/README.md). Use a new directory for the results.

```bash
python -m radar_calendar.registry "$WORK/npm"
python -m radar_calendar run "$WORK/inputs" "$WORK/npm" "$WORK/calendar" --workers 2
python -m radar_calendar verify "$WORK/calendar"
```

The registry step downloads the exact archives and checks both the npm
integrity field and recorded SHA-256. The optional reconstruction below
queries current registry metadata and writes a new file. A subsequent
delisting or metadata edit can make a later reconstruction differ.

```bash
python -m radar_calendar.registry "$WORK/npm" --reconstruct "$WORK/annual.json"
cmp "$WORK/annual.json" radar_calendar/inputs.json
```

Each of the 32 installations covers one library family, compiler release
and acquisition seed. The worker installs each distinct library version
within that group once. This gives 4 compilers × 14 library versions ×
2 settings × 5 trials × 2 acquisitions, or 1,120 processes. Each acquisition
contains 112 distinct configurations. The 12 adjacent windows reuse the
same underlying observations as the 12 longer windows. Presenting the
changed components in both orders tests invariance. Repeated evidence
does not create new independent deployment events.

The [analysis](analysis.py) uses the same three-way investigators and
within-stratum differences as the [Python study](../radar_transfer/PROTOCOL.md).
Here X initially means the compiler, Y the declaration package. The
operating setting is always the third switch. Truth refers to the tested
operation and requires all four matched differences to be +1 for one
component and zero for the other two. Clients receive only a library name,
slot order and requested pass or failure vectors. No agreement is supplied.
All cases remain in the denominator. No winner or success threshold is set.
