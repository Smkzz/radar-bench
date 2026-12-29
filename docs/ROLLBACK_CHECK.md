# Recovery differs from attribution

**Exploratory analysis added during acquisition, before policy scoring.**
This uses the two existing measurements. It changes no primary outcomes,
ratings, case definitions or trial orders. A blocked study remains blocked.

The full benchmark asks whether a component alone accounts for all eight
measured outcomes. Operations teams often ask a smaller question. If the
deployed configuration fails, which single change would make this check
pass? These targets need different evidence. Where the client and the
dependency must **both** change to trigger the failure, either rollback
works. Neither is the unique trigger.

## Rule

For a stable binary response table F, read the deployed cell 111. If it
passes, record no current failure and stop. If it fails, read 011, 101
and 110. Record each passing neighbor. These are reversions of the client,
dependency and context respectively. Let A be the set so obtained.

- The rule uses one or four cell queries. In the worst case four are
  necessary for arbitrary deterministic tables. Without 111 two tables
  can differ on whether the deployment failed. Given failure, every
  omitted neighbor can change the set of observed recoveries.
- Verify the failure flag and the exact set A against the **second**
  acquisition. Count cases with zero, one or multiple successful reversions.
  Count how many failures have a working client or dependency rollback
  even though neither component qualifies as an invariant sole trigger.
- Separately check whether 000 passed, whether reverting the context alone
  restores the check and the minimum number of simultaneous reversions for
  any pass. These descriptive quantities use the full second table. They
  are not part of the one-to-four-query rule.
- Keep primary core, primary challenges, historical core, historical
  challenges and paired releases separate. Use physical tables only once.
  Omit the designed intermittent workload from stable-table denominators
  and list every other unstable or nonrepeating table. Do not select by
  whether a rollback succeeded.

A successful check is not a validated repair. In the paired-release panel,
disabling a strict warning policy may turn a failed check into a pass while
hiding a genuine compatibility warning. Nothing here recommends changing
a deployed system. The test only measures the defined operation.

## Noise limits

A positive certificate concerns the recorded observations. If a contrary
event has independent probability p in just one cell, five repeats miss
that event with probability (1 − p)⁵. At p = 0.01 this is 95.1%. To see at
least one such event with probability at least 95% takes
ceil(log(0.05) / log(0.99)) = 299 independent trials in the affected cell.
This calculation is different from [detecting any mixed cell](INTERVENTION_SENSITIVITY.md)
when all eight cells have the same intermittent process. Neither calculation
covers common shocks or correlated retries.

The [recount](../scripts/replication/recovery.py) reads trial exits and
uses no policy or model predictions.
