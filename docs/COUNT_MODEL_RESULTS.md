# What did the small model learn?

**Secondary diagnostic for interventions-v2.1.** All three fine-tuned
models recognized both familiar single-trigger patterns. All three also
named a component in half the conditional cases. A nearest-example
classifier matched or beat every trained seed on the designed test.
The experiment supplies no evidence that pretraining is needed for this
eight-count problem.

[Main review](INTERVENTION_RESULTS.md) · [Training plan](../radar_v2/PROTOCOL.md) ·
[Additional checks](SINGLE_TRIGGER.md) · [Scores](../evidence/interventions-v2.1/learning.csv) ·
[Model receipts and outputs](../evidence/interventions-v2.1/README.md)

## A three-way decision from eight counts

We used [EleutherAI Pythia-14M](https://huggingface.co/EleutherAI/pythia-14m)
at [the pinned revision](../radar_v2/model-inputs.json). We replaced its
language-model output layer with three logits for X, Y and withhold.
The fitted transformer and classifier contain **7,629,187 trainable
parameters**. Each input is eight digit tokens followed by EOS. The digits
are failure counts from zero to five in displayed cell order. No investigator
action, agreement, library name or natural language enters the classifier.

We trained all of the retained parameters using 80 AdamW steps at 0.0001
with weight decay 0.01 and 12 examples per step. Every batch has four
copies of each positive pattern and four examples drawn from a negative
mixture. Seeds 17, 53 and 97 saw 960 presentations each but only 58, 60 and
62 distinct vectors, respectively. All three fits were retained. No model
was selected on the test. A second full training run on the same host
produced a byte-identical [receipt](../evidence/interventions-v2.1/records.json).
The model grid reproduced the original pretrained initial and trained
parameter digests, batch digests and loss histories.

## Measured outcomes

Each row counts correct three-way decisions per acquisition. Each
workload appears in both slot orders, without routing cards. Four Python
and four JavaScript families produce 160 core presentations plus 32
challenges. The scores below repeated in acquisition 314159.

| Method and seed | Single / 32 | Familiar negatives / 96 | Conditional / 32 | Core / 160 | Challenge / 32 |
|---|---:|---:|---:|---:|---:|
| Untrained head 17 | 16 | 0 | 0 | 16 | 0 |
| Untrained head 53 | 0 | 96 | 32 | 128 | 32 |
| Untrained head 97 | 0 | 96 | 32 | 128 | 32 |
| Fine-tuned 17 | 32 | 80 | 16 | 128 | 8 |
| Fine-tuned 53 | 32 | 64 | 16 | 112 | 8 |
| Fine-tuned 97 | 32 | 80 | 16 | 128 | 24 |
| Nearest example, every seed | 32 | 96 | 32 | 160 | 32 |
| Always withhold, by definition | 0 | 96 | 32 | 128 | 32 |

The untrained baseline uses the same pretrained body and initial head as
each corresponding fine-tuned run. Nearest example minimizes squared
Euclidean distance among training vectors and withholds on cross-class
ties. The familiar negative **mechanisms** include stochastic draws that
can be new inputs. The separate historical core scores for the fine-tuned
models were 80, 70 and 80 out of 100. Their challenge counts were 5, 5 and
15 out of 20. Nearest example scored 100/100 and 20/20 for all seeds.

### Post-hoc check for repeated inputs

The nominal 192 presentations reduce to **29 distinct vectors** in each
acquisition. Seven exact vectors in the training data account for 112
presentations, including **all 32 positives**. The other 80 contain 22
distinct inputs. Every one requires withholding. The three trained seeds
withheld on 40, 40 and 56 of those 80, or 18, 18 and 20 of the 22 when
counting distinct vectors once. Nearest example and blanket withholding
both get the entire unseen subset right. Recall on an unseen positive
pattern is **undefined**. Holding out a package cannot remove a shared
truth table. Indeed the target definition permits only two positive
stable count vectors, both taught explicitly.

## Stress tests on the fitted classifiers

The [finite grid](../scripts/replication/model_grid.py) uses the same
training recipe and a separate control that reinitializes the transformer
from the configuration. The head and batches stay paired by seed. All
256 stable binary tables include just two single triggers. The 247
out-of-catalog tables exclude all nine stable core signatures. The 16
neighbors differ by one whole cell from a true single. The asymmetry
column counts disagreements after swapping the displayed slots and
decoding the answer back, once per starting table.

| Fit | False / 254 non-singles | False / 247 outside | False / 16 neighbors | Asymmetric / 256 | Client first / 24 | Client second / 24 |
|---|---:|---:|---:|---:|---:|---:|
| Pretrained 17 | 141 | 139 | 16 | 121 | 9 | 13 |
| Pretrained 53 | 142 | 139 | 14 | 160 | 11 | 16 |
| Pretrained 97 | 51 | 49 | 10 | 75 | 18 | 24 |
| Reinitialized 17 | 12 | 12 | 2 | 12 | 23 | 23 |
| Reinitialized 53 | 11 | 11 | 2 | 14 | 23 | 23 |
| Reinitialized 97 | 10 | 10 | 1 | 12 | 23 | 23 |
| Nearest example 17 | 2 | 2 | 2 | 4 | 24 | 24 |
| Nearest example 53 | 5 | 5 | 5 | 6 | 24 | 24 |
| Nearest example 97 | 5 | 5 | 5 | 6 | 24 | 24 |

Each listed method found both stable singles. A direct equality check
for the two single signatures solves this finite task exactly given all
eight cells. The [paired Python comparisons](PAIRED_RESULTS.md) use the
same fitted predictions looked up at the observed signatures. The final two
columns count correct three-way decisions under the two slot orders. Nine of those 24 vectors were in training
in either orientation. The pretrained fits changed decisions on 5, 15
and 6 comparisons under swapping. The reinitialized and nearest rules
changed none of those 24 decisions.

### A different target under measurement error

Flip one of five trials in one cell of a stable core table. This gives
72 distinct count vectors (nine tables × eight cells) and preserves
the original class **as a noise-recovery target**. None was in training.
On a strict observed-table task, mixed evidence would instead warrant
caution. These are sensitivity analyses with different labels.

| Trained method | Recovered / 72 | Recovered singles / 16 | False singles / 56 |
|---|---:|---:|---:|
| Pretrained 17 | 53 | 16 | 19 |
| Pretrained 53 | 56 | 10 | 10 |
| Pretrained 97 | 66 | 13 | 3 |
| Reinitialized 17 | 63 | 7 | 0 |
| Reinitialized 53 | 61 | 5 | 0 |
| Reinitialized 97 | 63 | 7 | 0 |
| Nearest example, every seed | 72 | 16 | 0 |

Reinitialization reduced stable false claims but missed many perturbed
positives. Three seeds, one architecture, digit tokenization and a small
synthetic mixture cannot isolate a general effect of language pretraining.
The finite grid has no incidence weighting. The nearest-example rule also
makes false claims outside the core set.

## Check the numbers

Run `python -S -m scripts.replication.records verify` and
`python -S -m scripts.replication.overlap`. The latter is a post-hoc check
of exact input overlap. It reads the stored measurements, regenerates
the fixed training batches and checks repeated-vector consistency. See
the [training program](../radar_v2/fit.py), [implementation notes](../radar_v2/IMPLEMENTATION.md)
and [replication steps](../radar_v2/README.md) to rerun the model.
The archives include the outputs and training summaries without weights.
