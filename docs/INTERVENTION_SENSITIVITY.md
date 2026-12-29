# Additional design checks

These **exploratory** checks were added after the eight-cell acquisition
started, before scoring any newly acquired panels. They leave the
[original plan](../radar_v2/PROTOCOL.md) and its decision rule unchanged.
The motivation is a counterexample to an overly strong reading of the
preregistered four-cell comparison.

- Enumerate all fixed subsets of the eight cells. Count distinct signatures
  of the nine ideal deterministic relations plus an ideal intermittent
  signature displaying variation in every cell. Each distinct signature can
  earn at most one correct class in a balanced deterministic problem.
  Report the best panels with and without mandated deployment endpoints.
- Run the first lexicographically optimal unrestricted four-cell panel
  (000, 011, 101, 110) and the optimal five-cell panel with both endpoints
  (000, 111, 011, 101, 110) through the same external interface. Each reads
  the agreement and withholds when the compatible class is ambiguous.
- Flip exactly one recorded pass/fail bit in each ideal stable relation in
  turn. The original full rule calls any within-cell disagreement intermittent.
  A second full rule tolerates one minority bit across all 40 readouts and
  uses the within-cell majority. This is a measurement-error sensitivity
  analysis. No collected observation is edited.
- Analytically compare sensitivity to a genuinely intermittent resource with
  independent failure probability p per trial. With five trials per cell,
  U = p⁵ + (1 − p)⁵ is the probability of a uniform cell. V = 5[p⁴(1 − p)
  + p(1 − p)⁴] is the probability of exactly one minority bit. Across the
  eight independent cells the strict rule detects a mixed cell with probability
  1 − U⁸. The tolerant rule detects two or more minority bits with probability
  1 − U⁸ − 8VU⁷. Correlated failures need a different model.
- Enumerate all 256 binary truth tables for three switches, removing the
  nine stable core signatures. Count unconditional accusations on the
  remaining 247 and the number classified as unrecognized. Each function
  is counted once. This is a mathematical diagnostic with no production
  prevalence assumption.

The [enumerator](../scripts/replication/design_bounds.py) sees no acquired
outcomes. The [additional agents](../scripts/replication/alternatives.py)
run in separate containers. The [checker](../scripts/replication/extras.py)
retains their evidence separately from the registered comparisons.
