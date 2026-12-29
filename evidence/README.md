# Public evidence index

See the [correction and fresh replications](correction-2026/README.md) before interpreting the original results.


This directory contains concise, independently useful scientific and provenance
evidence. Raw CI logs, scanner output, wheelhouses, and temporary execution
directories belong in Actions artifacts or release assets, not the default tree.

## Index

- [interventions-v2.1](interventions-v2.1/README.md) contains the study
  records, eight derived tables, a checksum index and instructions to
  reconstruct the scores and offline explorer.
- [interventions-v2.0](interventions-v2.0/README.md) preserves the
  failed predecessor and every observation leading to the J03 repair.
- [correction-2026](correction-2026/README.md) contains the legacy reruns,
  corrected counts and a separate standard-library recount.

- [decisive-v1.1](decisive-v1.1/README.md) - preserved historical reference,
  frozen baselines, canonical result, artifact integrity, and reproduction
  summaries;
- [decisive-v1.2](decisive-v1.2/README.md) - current candidate protocol,
  evaluator separation, solvability, isolation, artifact, package, security,
  and release evidence.

Evidence names are stable within a suite directory. Changes to cases,
labels, scoring or the runtime contract require a new suite identity.
The intervention study has its own identifier. Preserve the legacy
archives when correcting a defect in the implementation.
