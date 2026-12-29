# How many observations are needed?

This analysis makes explicit the assumptions behind the main comparison.
The fixed-panel checks were specified [during acquisition](INTERVENTION_SENSITIVITY.md).
The adaptive cost calculations below are an exploratory derivation added
after the Python transfer results. They use no observed frequencies. No
trained or measured score changes.

## Known set of mechanisms

There are nine stable binary response patterns in the core design. The
tenth, an intermittent resource, has **idealized** variation in every
queried cell for this calculation. A real Bernoulli sample can be
constant in a particular cell.

1. With both deployment endpoints required, seven of the stable patterns
   give exactly the same endpoint answers, pass then fail. Two further
   binary observations can split those seven into at most four groups.
   The always-pass and always-fail cases each add one. An ideal mixed
   observation adds one. So at most **7/10** balanced classes can be
   identified by four queries with those endpoints. The registered
   panel attains this bound.
2. Drop the endpoints requirement. Three cells can encode at most eight
   stable signatures, insufficient for nine. Four suffice. Query 000,
   011, 101 and 110 and inspect the four bits below. The nine rows differ.
   Adding 111 gives an exact five-cell panel with both endpoints.
3. With the seven stable changers and mandatory endpoints, a binary
   decision tree that distinguishes them needs at least 20 additional
   calls in total, one leaf at depth two and six at depth three. This
   follows by balancing the leaf depths for seven equiprobable outcomes.
   Including the two endpoint calls for all nine stable patterns costs
   38 queries. The registered adaptive rule attains that bound. Asking
   both endpoints in the ideal intermittent case gives **40/10 = 4**
   queries on average. This does not guarantee four queries in each case.

| Core relation | Four bits in order 000, 011, 101, 110 |
|---|---|
| Consumer | `0011` |
| Library | `0101` |
| Both required | `0001` |
| Either sufficient | `0111` |
| Context | `0110` |
| Consumer and context | `0010` |
| Library and context | `0100` |
| Always fails | `1111` |
| Always passes | `0000` |

An optimal adaptive tree without the endpoints restriction needs 29
queries across the nine equally weighted stable patterns. The calculation
finds seven leaves at depth three and two at depth four. One more query
detects an ideal intermittent response. The corresponding 3.0 average is
a mathematical comparison. No measured adaptive trial used this new tree.

## If unexpected stable patterns are possible

Permit any of the 256 binary response functions. Consider two exact
questions with equal weight on every function. These weights are **not**
a prior for deployments. A query reveals a stable binary response and
each distinct cell costs one unit. No agreement lookup is included.

| Question | Answers | Minimum total | Mean |
|---|---|---:|---:|
| Is one component the sole trigger? | Consumer, library, neither | 524 | 2.046875 |
| Which stable mechanism fits? | Nine named stable patterns, or other | 862 | 3.3671875 |

Every positive match to a named function requires all eight binary
observations for exact recovery. An unobserved cell can always be flipped.
The average is smaller because most response tables permit early rejection.
Among the 256 functions only two have an invariant sole trigger and only
nine have a named stable relation. The unrestricted four-cell panel can
confuse 30 of the other 247 with a sole trigger.

To reproduce the minimum, consider a partial observation S. Terminal states
cost zero when all compatible functions imply the same decision. Otherwise
each compatible function pays one additional query. Minimize the sum of
both branches over unused cells, weighted by counting every remaining
function exactly once.

    Cost(S) = number of compatible functions
              + min over cells i [ Cost(S with i=0) + Cost(S with i=1) ]

The [enumerator](../scripts/replication/efficiency.py) solves this recursion
and walks the resulting tree for every function to check decisions and
path lengths. The [single-trigger calculation](SINGLE_TRIGGER.md) separately
checks the 524 total using a fixed order. With varying, censored or noisy
replies the sample space changes. These bounds cannot establish sufficient
replication for noisy experiments.

```bash
python -m scripts.replication.design_bounds
python -m scripts.replication.efficiency
```
