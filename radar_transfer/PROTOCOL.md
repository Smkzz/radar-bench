# Paired releases · prospective transfer check

**29 December 2026 · paired-releases-v2.0.** This is a separate study, written
during the original intervention acquisition and before scoring its panels.
It changes no [primary decision rule](../radar_v2/PROTOCOL.md).
No paired-release workload has run. The investigators selected documented
breaks and know the change histories. There is no independent or secret test.

## Question

When both the consumer and one of its dependencies are unmodified released
packages, will a cheaper investigation make the same single-component claims
as a complete remeasurement? The intervention study deliberately repeats ten
patterns. Here there is no function that assigns a failure to a release
combination. Each script calls actual public APIs. The new objective is
agreement with an independently executed second panel on a narrowly defined
empirical property. It is still possible to miss a defect outside the chosen
versions, operations, platform and warning policies.

## Sample fixed before execution

Take all three consecutive pairs **in each four-version list below**. These
are selected releases, with intervening releases omitted. Cross each pair
with the two dependency releases, two warning settings and two operations.
Use the same [locked wheels](inputs.json) and Python 3.10 Linux/amd64 image
throughout. PyPI metadata for mandatory requirements on that platform was
checked against all 32 environments. Runtime installation and checks are
offline. The two distributions of interest can have optional integrations.

| Family | Consumer releases | Dependency releases | Operations |
|---|---|---|---|
| T1 | Starlette 0.35.1, 0.36.3, 0.37.2, 0.43.0 | HTTPX 0.27.2, 0.28.0 | In-process GET and GET with the old redirects argument |
| T2 | Flask 2.2.1, 2.2.2, 2.3.2, 2.3.3 | Werkzeug 2.3.8, 3.0.0 | Build an anchored URL and register a first-request hook |
| T3 | Jinja 2.11.2, 2.11.3, 3.0.3, 3.1.2 | MarkupSafe 2.0.1, 2.1.1 | Uppercase filter and a context-aware filter |
| T4 | pandas 1.5.2, 1.5.3, 2.0.3, 2.1.4 | SQLAlchemy 1.4.54, 2.0.23 | SQLite query by engine and iterate a series using the old API |

Motivation and anticipated mechanisms, **not outcome labels**:

- Starlette stopped [passing app](https://github.com/Kludex/starlette/blob/0.37.2/docs/release-notes.md#L12)
  before HTTPX [removed the argument](https://github.com/encode/httpx/blob/0.28.0/CHANGELOG.md#L25).
  Starlette later removed [allow_redirects](https://github.com/Kludex/starlette/blob/0.43.0/docs/release-notes.md#L9).
- Flask switched from [Werkzeug url_quote](https://github.com/pallets/flask/blob/2.2.2/src/flask/app.py#L30)
  to [urllib.parse.quote](https://github.com/pallets/flask/blob/2.3.2/src/flask/app.py#L13)
  before [Werkzeug 3](https://github.com/pallets/werkzeug/blob/2.3.8/src/werkzeug/urls.py#L608).
  [Flask 2.3](https://github.com/pallets/flask/blob/2.3.3/CHANGES.rst#L49) removed the hook.
- [Jinja filters](https://github.com/pallets/jinja/blob/2.11.3/src/jinja2/filters.py#L13)
  used [soft_unicode](https://github.com/pallets/markupsafe/blob/2.1.1/CHANGES.rst#L15).
  Jinja 3.1 replaced [contextfilter](https://github.com/pallets/jinja/blob/3.1.2/CHANGES.rst#L31).
- SQLAlchemy 2.0 removed [connectionless execution](https://github.com/sqlalchemy/sqlalchemy/blob/rel_2_0_23/doc/build/changelog/migration_20.rst#L225).
  pandas 2.0 added [support](https://github.com/pandas-dev/pandas/blob/v2.0.0/doc/source/whatsnew/v2.0.0.rst#L290)
  and removed [iteritems](https://github.com/pandas-dev/pandas/blob/v2.0.0/doc/source/whatsnew/v2.0.0.rst#L857).

## Measurements and exclusions

The first two bits c,d mean the earlier or later release of the consumer and
dependency. The third bit e switches Python's DeprecationWarning filter from
ignore to error before importing them. Other warning categories keep their
normal handling. An exception raised by the stricter filter is a real
workload failure under that configuration. It need not imply broken output
under the permissive configuration. A package may set its own warning filter.
A dependency can be installed but unused on a particular path.

Run each operation in five fresh Python processes per combination, shuffled
with seeds 271828 and 314159 for two complete acquisitions. Install packages
again for the second acquisition. For each panel, 4 families × 4 consumer
versions × 2 dependency versions × 2 contexts × 2 operations × 5 trials
gives 640 processes. Reuse shared endpoints across adjacent comparisons.
This produces **24 overlapping eight-cell tables** per acquisition. Flipping
X and Y yields 48 presentations. Keep the 24-table, four-family denominator.
There are no routing cards. Report all rows and failures. Do not select
cases after seeing their signature. No live network, database server or
application server is required.

Accept successful output checks, the specified API removals and promoted
deprecation warnings. A bad installation, wrong version, unexpected output
or other failure blocks interpretation pending a documented explanation.
Keep the failed record. Compare all cells across acquisitions. A newly mixed
cell or a difference across acquisitions blocks a stable-transfer conclusion.
Do not collapse disagreement to a majority.

## Estimand and comparators

Give each deterministic investigator only requested first-panel observations.
The target comes from the **second acquisition**. Calculate the target by
taking four within-stratum differences for each switch. A consumer claim
requires four +1 consumer effects and zero dependency and context effects.
The dependency rule is symmetric. Every other case requires withholding.
This criterion concerns a robust trigger across the tested conditions.
It is intentionally stricter than diagnosing a conditional effect on one
incident. A routine that makes the correct decision by guessing can receive
accuracy credit. Measure the evidence it requested separately.

Compare the always-withhold, always-consumer, always-dependency, package-name,
endpoint, rollback, registered four, conservative four, incident-context-only,
adaptive and full strategies from [v2](../radar_v2/policy.py). Also compare
[unrestricted four and endpoint five](../scripts/replication/alternatives.py).
Cards have no role and are answered as absent. The supplemental strict
certificate rule tests 000, 111, 001, 110, 010, 011, 100, 101 in that order.
It stops as soon as both single hypotheses are contradicted. It issues a
positive decision only after every cell matches a single hypothesis.
This answers a smaller three-way question than exact relation classification.

For each policy report correct single over true singles, wrong side over
true singles, false single over other tables, precision over claims, correct
three-way decision over all tables, cells requested, claims with all eight
cells observed and slot inconsistencies. Report first the orientation
where X is consumer, then the swapped orientation separately. Provide per-family
counts and the distinct observed signatures. Use undefined rates for empty
denominators. Report which cells a returned deterministic template would
predict incorrectly on the second panel, separating unqueried cells from
coverage. Unclassified outputs make no template forecast.

This is a finite replication exercise. The same interventions and package
versions recur and individual tables overlap. Use no significance test,
confidence interval, product threshold, population weighting or claim of
external generality. The official v2 gate remains unchanged regardless of
these findings. Source-level policy replay here is deterministic and local.
It is separate from the isolated candidate runs on the primary benchmark.
