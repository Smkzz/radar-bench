# Changelog

## Unreleased

- Add [Radar Bench 2.1](radar_v2/README.md) as a source-only intervention
  study. Separate the real release contrast from the constructed client,
  configuration, agreement and challenge design. Keep all package identifiers
  and original results intact.
- Preserve [the failed 2.0 study](evidence/interventions-v2.0/README.md).
  Rerun all 12,480 process trials after the [explicit heading option
  amendment](docs/MARKED_AMENDMENT.md). Publish the [results and limits](docs/INTERVENTION_RESULTS.md),
  [classifier comparison](docs/COUNT_MODEL_RESULTS.md) and [offline
  explorer and replication records](evidence/interventions-v2.1/README.md).
- Add [year-end TypeScript measurements](docs/CALENDAR_RESULTS.md), an
  [import settings check](docs/INTEROP_CHECK.md) and [later versions
  of the five historical cases](docs/HISTORICAL_RESULTS.md).
- Add a [paired-release transfer check](radar_transfer/PROTOCOL.md) using
  two real released packages, an explicit warning policy and repeated
  acquisitions. Preserve the [blocked warning diagnostic](docs/TRANSFER_AMENDMENT.md).

- Publish the [research correction](docs/CORRECTION.md) for both legacy suites.
  Withdraw the claim of validated causal safety. Preserve the negative product
  conclusion, original labels and archived receipts.
- Block incomplete executions, fix availability and experiment aggregation,
  distinguish observed outcomes from historical decisions, and independently
  recount the reruns. Allow signed differences in v1.1 result validation.
- Correct staging permissions and the total CLI time budget. Bind new v1.2
  reference checks to the candidate responses. Reject conflicting receipts.

- Keep bounded subprocess stdout separate from stderr so provider predictions
  and Docker metadata remain parseable when diagnostics are emitted.
- Apply subprocess deadlines while descendants retain output pipes, terminate
  remaining POSIX process-group members, report incomplete pipe cleanup, and
  reject non-finite timeouts before starting work.
- Bound candidate JSONL input writes by the protocol deadline, including the
  initial episode packets, so a candidate that does not read cannot block the
  evaluator indefinitely. Reject non-string episode IDs before lookup.
- Refuse symlinked artifact output directories and provenance files before
  acquisition. Publish provenance atomically to preserve unrelated hard links.
- Update the locked development dependency `urllib3` to 2.8.0 with verified
  distribution hashes, and require pytest 9.0.3 or later in the development extra.

## 1.1.1 - 2026-08-13

Radar Bench is an evidence-first executable benchmark for testing whether an
investigator can diagnose downstream dependency and version regressions without
falsely blaming an upstream project. The [subsequent correction](docs/CORRECTION.md)
supersedes the original safety interpretation. The negative product decision
stands.

The current package suite is `decisive-v1.2`, with the preserved historical
`decisive-v1.1` reference available for regression reproduction. Install the
wheel, download the separately released evaluator asset, verify `SHA256SUMS`
and `SOURCE-PROVENANCE.json`, reconstruct and verify the external artifacts,
then follow [the complete quickstart](docs/QUICKSTART.md). The evaluator bundle
is host-only and is never placed in the candidate wheel or container.

The v1.1.1 assets are built from one immutable source commit. The wheel, sdist,
and evaluator asset each receive GitHub artifact attestations; their exact
digests are published in `SHA256SUMS`, and source identity is recorded in
`SOURCE-PROVENANCE.json`. The public gold and non-hidden-test status are
intentional limitations, not claims of private-evaluation security.

Use the private [GitHub Security Advisory route](https://github.com/Smkz-Entertainment/radar-bench/security/advisories/new)
for sensitive vulnerabilities. Cite the release with [CITATION.cff](CITATION.cff)
and read [the limitations](docs/LIMITATIONS.md) before comparing results.

This patch changes repository, packaging, documentation, and GitHub release
engineering only. The decisive-v1.1 and decisive-v1.2 cases, labels, evidence
contract, scoring, frozen baselines, and runtime isolation semantics are
unchanged.

### Added

- a complete release-wheel v1.2 quickstart with artifact and evaluator-bundle
  digest verification;
- the separately distributable `radar-bench-decisive-v1.2-evaluator.json` asset;
- indexed public evidence under `evidence/`;
- stale-current-state and local-link checks;
- package URLs, release provenance, artifact attestations, and repository ruleset
  documentation.

### Changed

- public documentation now describes the released v1.1 line and the current
  package suite accurately;
- generated release binaries and redundant raw scanner receipts are no longer
  tracked in the default branch;
- development dependencies use a transitive, hash-pinned lock;
- community templates, security reporting, and contribution gates reflect the
  public repository.

## 1.1.0 - 2026-08-13

The public release that introduced the separate `decisive-v1.2` suite identity,
candidate/evaluator bundle separation, random per-run episode IDs, a fail-closed
external JSONL candidate protocol, corrected result contracts, and
content-addressed package-resource materialization. Tag `v1.1.0` and its assets
remain immutable.

## 1.0.1 - 2026-08-10

- corrected the immutable `decisive-v1.1` suite identity and strict result schema;
- added self-contained package resources and clean-install workflows;
- added bounded subprocess capture, deterministic Docker cleanup, and secure
  preparation-volume output handling;
- preserved the negative attribution conclusion and A03 correction.

## 1.0.0 - 2026-08-09

The immutable research tag preserving the original v1.0 benchmark evidence.
