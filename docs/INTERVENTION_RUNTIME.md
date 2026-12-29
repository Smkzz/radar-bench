# Runtime amendment · 29 December 2026

**Timing.** Filed after launching the original acquisitions and before
scoring a new panel. The [protocol](../radar_v2/PROTOCOL.md), cases,
package bytes, trial order, draw seeds, policy code, model fitting code,
comparisons and decision rules are unchanged.

## Why repeat the experiment

At [the original freeze](https://github.com/Smkzz/radar-bench/tree/f2189d2a1f1c7b77612820af0bd118dd7043bdc5)
the runner checked Docker's configuration before startup. A separate
in-container check in this nested execution environment exposed a 16 GiB,
four-CPU parent cgroup with no separate PID limit. The inspected Docker
settings alone could not show that the child received the requested limits.
The original runs remain an engineering comparison. We will preserve them
separately, compare matching exit records, and use only the rerun with
additional limits for scoring. An incomplete rerun blocks a score.

## Independent checks

The [runner](../radar_v2/engine.py) still requests Docker's resource limits.
A Python launcher sets and checks the following Linux limits immediately
before executing the worker. A mismatch fails startup. CPU affinity chooses
the initial CPUs used by the process. Reference programs inherit those
settings. The image ID is checked alongside the digest for each reference image.

| Role | Address space per process | CPU time per process | Initial CPU count | Wall time |
|---|---:|---:|---:|---:|
| Acquisition family | 3,072 MiB | 3,600 s | 1 | 3,600 s |
| Investigator replay | 768 MiB | 900 s | 1 | 900 s |
| Learning diagnostic | 4,608 MiB | 1,200 s | 2 | 1,200 s |

Both soft and hard limits match. The real UID (65532) has a 96-task ceiling
that can span simultaneous containers. A process address-space limit differs
from an aggregate resident-memory cap. CPU affinity is mutable. We make no
claim of dedicated CPUs, independent hardware, or verified aggregate cgroup
isolation. Use reviewed code and digest-pinned images with Python available
as `python`. External candidates must use that environment too.

To check the settings independently with the images available locally, run
`python -m scripts.replication.limits` from the checkout. The six [measurements](../evidence/interventions-v2.0/process-limits.jsonl)
contain the soft and hard address-space, CPU and task limits, then CPU count
and effective UID. The offline model and its tokenizer loaded with these limits.

The Docker creation deadline rises from 60 s to 180 s to allow concurrent
container startup. It precedes the timed workload. Python wheel installation
now requests standard bytecode compilation to reduce repeated parsing during
imports. Each trial still uses a new interpreter with bytecode writes disabled.
No Python objects, result cache or live client persist between trials.
The two installations, local input files and host can be shared across trials.
