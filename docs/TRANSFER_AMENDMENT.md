# Paired-release amendment · wrapped deprecation

**29 December 2026 · before any paired-release scoring.** The third family
stopped during the first acquisition (seed 271828). The original
[probe](https://github.com/Smkzz/radar-bench/blob/8bcabe5de784e3ea7d828e1d440595f4049d8aa0/radar_transfer/probe.py)
accepted deprecations promoted to errors by the warning policy. It had no
handler for a SystemError whose direct cause was such a warning. The
[blocked receipt](../evidence/interventions-v2.0/setup/T3.blocked.json)
records the position and exception. The run did not receive a score.

With Jinja 2.11.2, MarkupSafe 2.0.1 and the pinned CPython 3.10 image, the
[diagnostic](../scripts/replication/soft_unicode.py) independently executed
four new processes. The [observations](../evidence/interventions-v2.0/setup/t3-chain.json)
showed the same result for direct use of soft_unicode and the Jinja uppercase
filter. Both returned the expected uppercase string when deprecations were
ignored. Both raised SystemError when deprecations were promoted. In both
cases the direct cause was DeprecationWarning about the rename to soft_str.

Recognize that **exact pair of exceptions and messages** only for T3 under
the strict warning policy. Keep it as a failure with its own diagnostic
code. Reject an unchained SystemError, a different cause, either message
changing or the same event in the permissive context. Preserve the incomplete
acquisition and repeat all four families in clean directories for both seeds.
There was no change to the packages, calls, setting, treatment order, trial
count, target or statistic. This amendment was motivated by a real
observation. It was not part of the original implementation.

For a replay with the input wheels and local image available, use
`python -m scripts.replication.soft_unicode /path/to/inputs evidence/interventions-v2.0/setup/t3-chain.json`.

A recognized observation is recorded as `wrapped_deprecation`. Its detail
digest covers the SystemError text, a newline, then the underlying warning
text. Other diagnostics retain the digest of the exception message alone.
