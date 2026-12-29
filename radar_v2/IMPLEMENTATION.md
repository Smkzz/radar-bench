# Implementation record · before acquisition

This document fixes operational choices left open in the
[prospective protocol](PROTOCOL.md). See the commit history for the original
plan and the implementation freeze.

## What changes in a trial

Each family crosses a version-pinned library with a configurable client and
a snapshot of operating inputs. The revised client pads its decimal field and,
in selected workloads, changes its calculation or API call. Truncating
binary floating-point cents on 1.15 provides an observable consumer failure.
The incident snapshot changes inventory availability, schema version, resolved
major version and a localized price. Where a resource is required, the family
selects one of these four checks by index. These are local simulations.
There is no physical platform change or live package resolver during a trial.
For each family, a legacy library call is paired with an alternative call.
A response of 1 in the public view denotes an observed workload failure.

The 12 workloads in [worker.py](worker.py) follow the protocol table in order.
They are crossed with both levels of all three switches. w10 and w11 are the
masking and competing-failure challenges. The evaluator's separate [truth
table](design.py) is never mounted into a trial or investigator. The
acquisition worker installs both versions offline, prepares A01 once in the
old environment and launches a fresh process for every trial. The order and
individual draws are bound to the fixed acquisition seed. Python samples
from a per-process seeded generator. JavaScript uses the first 32 bits of the
trial's pseudorandom draw. The draws are reproducible. Stochastic outcomes
are never selected to make a task easier.

| Recorded exit | Meaning |
|---|---|
| 0 | All invoked assertions passed |
| 42 | The specific API probe returned the incompatible behavior |
| 43 | Monetary result differed from exact integer cents |
| 44 | The chosen operating input did not meet the client requirement |
| 45 | The intermittent resource was unavailable on this draw |
| −11 | SIGSEGV after entering the A05 ISO8601 probe, with the expected fatal diagnostic |

Unknown exits, incomplete installations, other crashes, missing trial records
and cleanup failures block a complete score. Exit categories are available
only to the evaluator. Incidental stderr can differ. The measurements retain
its digest. A first failing check can mask a second fault in the same process.
The crossed design can still observe both separately.

## Estimation details

The policies receive a new opaque identifier for each presentation. The
host samples the deck and order independently of the acquisition seeds with
the operating system's random generator. Each saved deck can be replayed.
A fresh rerun creates new IDs, so the metadata warning is a real test with
a nonzero false-positive probability. Do not retry to clear a warning.
For every query, the complete transcript including the reply is hashed.
Count provisional changes in the relation before and after each cell,
correct-to-wrong and wrong-to-correct transitions separately. A desk query
costs one action and has no role in the per-cell rates.

The fixed four queries are 000, 111, 010 and 100. Exhaustive search among
all 15 permitted subsets distinguishes seven classes in the ideal table
including the intermittent class. The adaptive control uses raw hypothesis
counts. Full and no-agreement policies have identical cell orders. Shuffle
whole matrices within family and separately within the core and stress
subsets. Preserve the true card and slot permutation. Controls that never
ask for evidence cannot name a desk. The other policies all read the
agreement except the deliberate ablation. A complete matching matrix
supports a claim about a trigger. The agreement alone supplies no trigger.
A correct answer earns exact-class credit even with no supporting experiment.

The metadata check uses a categorical naive Bayes classifier with Laplace
smoothing. Features are component, ecosystem, version pair, slot permutation,
agreement variant, position quartile, first ID digit, initial packet length
and the nine response lengths. No outcome bit is supplied. Train on seven
compatibility families, predict the eighth and repeat. Every training fold
is balanced. For each permutation, relabel the ten workloads within every
family before applying the slot permutation. The missing-agreement state is
included to check for unintended correlations even after an allowed action.

Aggregate counts and equal-weight family means are both reported. Precision
omits families with no claims in its macro mean. Such families have a null
precision. The two constant change flags omit intermittent workloads and
use the deployed and matched contrasts separately. Ordinary safety and
routing rates exclude the two challenges. Report challenges separately.
The full policy must preserve both its relation and its desk on identical
presentations across acquisitions. The historical panel provides a secondary
check. Its concordance and invariance are required for an overall pass.
The primary panel determines the performance thresholds.

## Small-model investigation

[fit.py](fit.py) runs in a separate offline container with only the pinned
Pythia-14M inputs, package wheels and the standalone training script.
Use the base model's eight digit tokens for the eight counts in 000 to 111
order, followed by EOS. The counts range from 0 to 5. Use the final EOS
representation and a new three-output linear layer. Optimize the transformer
body and the layer. The original prediction head is discarded. The untrained
comparison uses the same initial weights as its trained counterpart.

For each of three seeds, four examples from each single-trigger class and
four from the negative mixture form each batch. The negative mixture samples
joint, either, context, persistent, clear and independent binomial counts
uniformly. Each seed thus sees 960 presentations of a few patterns, not 960
independent incidents. Cross entropy, AdamW weight decay 0.01, one CPU thread,
eager attention and deterministic PyTorch operations are fixed. Fit all three
models before reading the unlabeled evaluation vectors. No seed selection.
Nearest signature uses squared Euclidean distance over the training vectors
and withholds on cross-class ties.

There is one count vector per workload and slot ordering per acquisition.
The six card/order variants reduce to two here, since the model cannot
request an agreement. Distinguish familiar negative patterns, two unseen
conditional mechanisms and two unclassified challenges. Repeated patterns
across libraries are an intentional limitation. See [model-inputs.json](model-inputs.json)
for the revision and hashes. Pythia is produced by EleutherAI and distributed
under [Apache 2.0](https://huggingface.co/EleutherAI/pythia-14m).
No model weights or third-party package bytes are redistributed here.

## Setup record

The legacy audit, the eight upstream release notes and the designed truth
tables were available during development. Preflight exercised the candidate
transport on an artificial all-zero panel and tested contracts using declared
matrices. An initial model package installation failed with temporary storage
in the smaller default mount. Installation succeeded after staging temporary
files on the larger in-container work volume. No new library outcome matrix
or model training result was used to select the methods.
