# Did the two persistent symptoms clear within the same release series?

**Post-hoc extension, 29 December 2026.** This question was motivated by
the first [neighboring-release measurements](FOLLOW_UP.md). It was specified
after seeing their first acquisition and the repeat of A01. We already knew
from an earlier control that pandas 2.1.4 could read the A01 fixture. There
was no blind prediction of recovery. The extension cannot alter any other
study score or cutoff.

The reported symptom was still present one stable version later on A01
and A03. Check **every remaining patch release** in the respective 2.1
and 1.4 series, including releases later than the historical cutoffs. The
registry lists five ordinary maintenance versions in each series, .0 through
.4. The neighboring study covers the first two. Check .2, .3 and .4 and
repeat the original pre-incident control in each new installation.

Use the same locked support wheels, binary predicates, two acquisition seeds
and five processes per release. This adds 2 cases × 4 versions × 2 installations
× 5 trials, or 80 tests. Compare the reference outcomes to both neighboring
runs. For the pickle, require identical input bytes across all four
installations. For A03, report the logical missingness and Python type in
addition to the literal comparison. Keep every observed version, including
any later return of the symptom. No assumption of monotonicity.

Report the first observed pass in version order only if both installations
agree on all five trials. A change in the first passing wheel need not
identify a fix commit. If no version passes, limit the statement to that
series and the tested environments. This does not resolve intended semantics.

```bash
python -m scripts.replication.patches fetch "$WORK/inputs"
python -m scripts.replication.patches run "$WORK/inputs" "$WORK/follow-up" "$WORK/patches"
python -m scripts.replication.patches verify "$WORK/follow-up" "$WORK/patches"
```
