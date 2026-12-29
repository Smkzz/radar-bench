# Execution and evidence

This file accompanies the [transfer plan](PROTOCOL.md). The input manifest
was corrected once before acquisition. PyPI's project response omitted the
two effective mandatory dependencies in the SQLAlchemy 2.0.23 Linux wheel.
Reading its METADATA showed typing-extensions and greenlet. Both were already
pinned. The inventory now records them. No package version, URL, wheel hash,
operation, method or score changed. The 32 combinations passed the wheel
checks using `python -m radar_transfer.pins /path/to/inputs`.

Use a separate results directory and the Linux/amd64 image specified in
[inputs.json](inputs.json). The [runtime limits](../docs/INTERVENTION_RUNTIME.md)
also apply here. Every family uses a new container in each acquisition. The
worker installs each consumer and dependency version to a separate directory.
Each process checks both versions and paths, plus all common support packages.
Cases share the support directory within a family. Each call uses a new
interpreter. No old package code enters the benchmark distribution.

The [probe](probe.py) evaluates concrete outputs and accepts only known API
exceptions or a promoted DeprecationWarning. Exceptions record the reason,
class, final frame module and line, and the digest of the message. Unexpected
exits block the family. Each row has consumer index, dependency index,
context, operation, trial, exit, reason, class, module, line, message digest
and stderr digest. The in-memory SQLite operation requires no SQL server.
The GET runs locally inside an ASGI test client. No network is used.

The [scorer](analysis.py) exposes just the dependency name and slot to the
source-level policies, plus the results they request. A permutation maps
slot order back to the same physical cell. The three-way decision discards
distinctions between all non-single answers. We separately test a named
stable template on all second-panel cells and on the subset not seen in the
first panel. A whole table with no forecast contributes no prediction
errors or denominators. A query means revealing one five-trial vector.

The [certificate rule](../scripts/replication/certificate.py) has one job.
It rules out a sole consumer or sole dependency as soon as one of its
required observations is contradicted. If both are contradicted, it stops.
It can name a single only after reading all eight cells. This property
refers to observed outcomes and cannot rule out rare failures in future
trials. The other full investigator can additionally classify the pattern.
