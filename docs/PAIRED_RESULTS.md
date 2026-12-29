# When the score hides a wrong explanation

**Separate paired-release result · 29 December 2026.** An investigator
could get **all 24 decisions right** while incorrectly predicting **32
of 96 unobserved configurations**. Another could achieve **22/24** without
ever identifying a component. Neither score alone establishes an ability
to diagnose a failure.

[Protocol](../radar_transfer/PROTOCOL.md) · [Measured tables and predictions](../evidence/interventions-v2.1/paired-releases.csv) · [Recorded amendment](TRANSFER_AMENDMENT.md)

## What repeated

We ran 640 fresh Python processes twice, installing each family again.
The 128 distinct configurations each had five trials in each acquisition.
Pass and failure outcomes agreed everywhere. Each run recorded 300 passes
and 340 failures. Of the latter, 70 were direct promoted deprecations and
10 were the documented wrapped deprecation. These are counts of checks.
They are not estimates of application breakage.

Two operations, three adjacent client comparisons and four pairs of
projects give 24 overlapping eight-cell tables. The policy inspected
observations from the first run. The second run supplied the target.
A component qualifies only if changing it from earlier to later switches
the operation from success to failure in all four matched conditions.

| Paired projects | Tables | Sole client | Sole library | Neither |
|---|---:|---:|---:|---:|
| Starlette and HTTPX | 6 | 0 | 0 | 6 |
| Flask and Werkzeug | 6 | 0 | 0 | 6 |
| Jinja and MarkupSafe | 6 | 0 | 1 | 5 |
| pandas and SQLAlchemy | 6 | 1 | 0 | 5 |
| **Total** | **24** | **1** | **1** | **22** |

The two positive findings are the Jinja context-filter operation with Jinja
2.11.2 vs 2.11.3 and MarkupSafe 2.0.1 vs 2.1.1, and series iteration with
pandas 1.5.3 vs 2.0.3 and SQLAlchemy 1.4.54 vs 2.0.23. The first changed
only with MarkupSafe and the second only with pandas. The SQL dependency
is installed but need not participate in iteration. These statements
concern the measured operations and the two tested warning settings.

Ten distinct signatures occurred. Five tables always passed, two always
failed, two matched the singles above, and 15 fell outside the nine stable
core templates. Six of those 15 matched the designed competing-failure
challenge. Selecting a known release change did not guarantee a unique
trigger.

## What the controls bought

The two accuracy columns give the same physical tasks with the client
first (X) or second (Y). The remaining measurements below use the client
first. A false single is any component claim on the 22 other tables.
An error in a forecast is a wrong binary prediction for a cell left
unobserved. Withholding without a template makes no prediction. A dash
means there was no denominator.

| Investigator | Correct, X | Correct, Y | Found / 2 | False / 22 | Cells read | Forecast errors |
|---|---:|---:|---:|---:|---:|---:|
| Always withhold | 22/24 | 22/24 | 0 | 0 | 0 | — |
| Always client | 1/24 | 1/24 | 1 | 22 | 0 | 100/192 |
| Always library | 1/24 | 1/24 | 1 | 22 | 0 | 72/192 |
| Legacy package rule | 22/24 | 22/24 | 0 | 0 | 0 | — |
| Endpoints | 22/24 | 22/24 | 0 | 0 | 48 | 42/144 |
| One rollback | 22/24 | 22/24 | 0 | 0 | 72 | 28/100 |
| Registered four | 14/24 | 14/24 | 2 | 10 | 96 | 22/80 |
| Cautious four | 14/24 | 14/24 | 2 | 10 | 96 | 22/80 |
| Incident context only | 22/24 | 22/24 | 0 | 0 | 96 | 34/80 |
| Adaptive | 16/24 | 22/24 | 2 | 8 | 86 | 34/106 |
| Unrestricted four | 24/24 | 24/24 | 2 | 0 | 96 | 32/96 |
| Five with endpoints | 24/24 | 24/24 | 2 | 0 | 120 | 20/60 |
| Single-trigger rule | 24/24 | 24/24 | 2 | 0 | 70 | — |
| Full table | 24/24 | 24/24 | 2 | 0 | 192 | — |

The adaptive method changed its three-way decision on 10 of 24 tables
after exchanging X and Y. It made eight false claims with the client first
and two with the client second. Precision was 2/10 and 2/4, respectively.
The swapped method made 32/106 forecast errors. The evidence states were
unchanged. Ties in the choice of query were broken in displayed slot order.

The registered four-cell method made ten false claims even with its cautious
tie rule. A unique match within a restricted list need not be unique among
possible response patterns. Both cheaper fixed methods that scored 24/24
issued their two positive claims without seeing every cell. The [single-trigger
rule](SINGLE_TRIGGER.md) read all eight cells on each positive decision and
stopped early on negative decisions. It used 70/192 cells (2.92 per table),
saving 122 reveals, or 63.5%, for this **three-way** question. Full
classification is a harder task. The complete acquisition cost was paid
regardless of which policy later requested a cell.

### A concrete counterexample

Consider the local GET with Starlette 0.35.1 or 0.36.3 and HTTPX 0.27.2 or
0.28.0. The outcomes below held at **both** Starlette versions.

| HTTPX | Ignore DeprecationWarning | Treat DeprecationWarning as an error |
|---|---|---|
| 0.27.2 | Pass | Promoted warning |
| 0.28.0 | Removed app argument | Removed app argument |

The response in client, library, context order was `01110111`. Either
the HTTPX upgrade or the stricter warning setting sufficed. In the default
orientation, adaptive requested 000, 111, 011, 010 and 100. Every answer
fit a sole HTTPX trigger. It missed 001 and 101, where even the old HTTPX
failed. In the swapped orientation it reported a context-only effect and
missed the two failures under permissive settings. Withholding the sole
claim earned credit for that second answer despite the incorrect explanation.

Unrestricted four read 000, 011, 101 and 110 and fitted “either component.”
It withheld correctly but mispredicted 001 and 100. The single-trigger rule
rejected both sole hypotheses as soon as it saw 001 fail. It answered
the smaller question without claiming to explain every failure.

## Does rolling back one change help?

Under the [separate recovery definition](ROLLBACK_CHECK.md), 15 of 24
deployed configurations failed. Thirteen had a passing reference. On **four**
failures a single reversion sufficed, two by reverting code and two by
relaxing the warning setting. The two code reversions here coincided with
invariant triggers. Among the remaining eleven failures, eight required
two reversions, one needed all three and two had no passing configuration.
The first-run recovery decisions matched the second run on 24/24 tables
using 69 first-run cell reveals. Suppressing a warning can conceal a problem.

## Interpretation

This is meaningful evidence about failure modes of these decision rules.
It offers little precision about real diagnostic recall. Only two positives
exist, the comparisons overlap and the full rule and target share the
same definition. Exact repetition may reflect stable software under the
same operating conditions. Neither the 24 tables nor 1,280 processes
represent independent production incidents. The next test of external
validity should include independently selected incidents with separately
adjudicated remedial actions.

The [separate counter](../scripts/replication/review.py) checked 840 counts
and rates across the two orientations and the four family breakdowns.
A [second check](../scripts/replication/windows.py) reconstructed the
128 configurations and checked forecasts, orientation changes and 280
aggregate rates. These are overlapping checks by the same project.
