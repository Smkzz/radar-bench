# When can an investigator stop?

**Exploratory analysis fixed before scoring the acquisitions.**
The [main benchmark](../radar_v2/PROTOCOL.md) asks for an exact failure
pattern. A triage team may ask a narrower question. Does the evidence support
a single trigger that is unchanged by the other switches? This page treats
that question separately.

## Why a positive decision needs eight cells

There are 2⁸ = 256 binary functions of three switches. Under the strict
definition, exactly two justify a sole-component claim. One returns the X bit
at every cell, the other returns the Y bit at every cell. Each is equivalent
to having four positive unit contrasts on its axis and zero contrasts on both
remaining axes.

Suppose a procedure names X after seeing seven matching cells. Flipping the
unmeasured cell yields another function with identical observed answers. It
violates the X rule. The same argument applies to Y and to any shorter
history. No procedure can always be correct over all 256 functions and name
a single without eight measurements. This statement concerns exact recovery.
A probability model or a narrower function class changes the problem.

A negative decision can require only one measurement. At 000 the two sole
trigger hypotheses both predict success. A failure there contradicts both.
The [stopping policy](../scripts/replication/certificate.py) checks 000, 111,
001 and 110 first. At these four cells X and Y agree. It then checks 010, 011,
100 and 101. It stops as soon as both hypotheses have a counterexample.
It reads a routing agreement only after a fully supported unique claim.
A mixed response contradicts a deterministic single. It cannot establish
the cause of that variation.

## A finite optimality calculation

For a partial table S with k unseen cells, let T(S) be the minimum total
additional queries summed over its 2ᵏ completions. A complete table, or a
partial table ruling out both single hypotheses, needs zero. Otherwise

    T(S) = 2ᵏ + min over unseen i [ T(S with i=0) + T(S with i=1) ].

Every remaining completion pays for the next measurement. After the answer
the two subtrees can be optimized separately. The [enumerator](../scripts/replication/certify.py)
checks all possible next choices and independently runs the proposed policy
on every table. Both totals are 524, averaging **2.046875 cells**.
This is optimal only for exact three-way classification of equally weighted
deterministic tables with equal prices. Of the 256 tables, 254 require
withholding. This distribution is a mathematical device, with no known
connection to the frequency of real failures.

Also report all 16 non-single functions differing in just one cell from X
or Y, and execute this policy through the same candidate interface as the
other methods. Score three-way correctness, routes and costs separately.
Do not place a three-way score in the ten-class leaderboard.

## Model checks fixed before training

The secondary diagnostic in the main study compares a fine-tuned Pythia
backbone with an unfitted head and a nearest-signature rule. Add a separate
experiment using the same offline fitting program and training schedule.

1. Enumerate all 256 stable tables encoded as counts of zero or five.
   Hold out the nine stable training-taxonomy patterns when counting out-of-class
   false positives. Count near-single errors separately. Also test the 72
   distinct vectors with one flipped trial in an otherwise stable core class.
   The 360 ways to flip a trial collapse to 72 because the input keeps counts.
2. Run the same estimator again with the transformer body reinitialized from
   its architecture. Keep the three-output layer, synthetic batches, optimizer,
   number of steps and input order matched by seed. This ablation tests the
   role of pretrained weights for this representation. It cannot assess
   language understanding. Report all three seeds, including degraded fits.
3. For stable [paired-release](../radar_transfer/PROTOCOL.md) tables, look up each
   fitted model's answer in the exhaustive predictions, in both slot orders.
   Compare to the second acquisition's contrast target. The models see no
   package identity or outcome from this panel during fitting. Do not select
   a seed, fit another threshold or revise the primary gate.
4. Bind the pre-trained model parameters, training batches and losses to
   the primary run. Check the nearest-signature predictions independently
   and report exact training-vector overlaps. Repeated inputs are not
   evidence of generalization to new mechanisms.

These checks are prospective additions to the research record, separate
from the tests in the original protocol.
