# Data and model evaluation

## Dataset

The V2 generator produced 300 synthetic networks from seeds 42001 through 42300. The networks contained 4,222 hosts. Excluding one entry per network left 3,922 asset records. The recorded split by label was 605 high-priority and 3,317 normal. These are simulated outcomes with no observed incidents or live network data.

The scenario labels use simulated isolation impact. The office dashboard flags high impact at 15%. The budget planner separately computes risk by summing asset value divided by one plus the lowest path cost for reachable non-entry assets. Changes in these two measures can differ.

## Inputs

The 12 inputs are asset value, patch age, incoming and outgoing degree, betweenness centrality, reachability, entry cost, network size, zone, highest CVSS, exposed service count and stored administrator credential indicator. Host IDs, scenario seeds and the simulated outcome are excluded from model inputs.

## Training and labeling details

For each non-entry host, remove it and its incident edges in a simulation. Compute the percentage decrease in reachable asset value, excluding the entry from both sums. If the baseline is zero, assign zero impact. Label a host high priority when the decrease is at least 15%.

The V2 pipeline one-hot encodes zone and passes the remaining features through. It fits a 200-tree random forest with balanced class weights and random state 42. Five-fold GroupKFold uses scenario seed as the group. Encoding and training happen inside each training fold. Evaluation checks for overlapping scenarios.

If multiple assets tie at the fifth position, the metric averages over uniform tie-breaking for the remaining slots. This allows fractional expected hits. Each scenario contributes equally to the final mean.

## Held-out results

Precision@5 measures the fraction of the five review positions occupied by high-priority assets. Each fold held out 60 entire networks. The final saved model was trained on all 300 networks after evaluation.

| Fold | ML | CVSS | Best possible |
|---|---:|---:|---:|
| 1 | 36.33% | 20.39% | 44.67% |
| 2 | 29.17% | 20.22% | 38.33% |
| 3 | 30.17% | 17.33% | 38.67% |
| 4 | 29.00% | 17.17% | 36.00% |
| 5 | 29.50% | 18.83% | 35.00% |
| Overall | 30.83% | 18.79% | 38.53% |

In 107 networks there were no positive labels. Even a perfect ranking cannot fill five positions with positive examples when fewer than five exist. The measured advantage applies to the synthetic generator and labeling assumptions.

## Error analysis and limitations

In the reference office, both rankings placed three high-impact hosts in the top five. The model ranked vpn01 seventh despite its 67.3% simulated impact. The model predicts a binary priority label, so a high score need not correspond to a large impact. In this example all seven scored hosts used synthetic defaults for missing V2 fields.

The explanation view uses the seven office assets as its comparison group. Shapley contributions reconstruct each model score relative to their average. They describe model behavior within this group and cannot establish the effect of changing a real network.

## Reproduction and interpretation

The data source is the project's own seeded simulation. No third-party dataset was imported. This document grants no separate dataset license. The local environment used Python 3.13.17 and scikit-learn 1.10.0. See [feature and pipeline settings](../pathbreaker/evaluate_v2.py), [simulation labels](../pathbreaker/labels.py) and [final training](../pathbreaker/train_v2.py). The saved V2 bundle reports version 2.0. Scenario seeds and estimator randomness are separate settings.

After rebuilding the datasets, run `python -m pathbreaker.evaluate_v2` to reproduce the comparison. Inspect the fold output and local file `reports/precision_at_5_v2.csv`. Do not interpret the final all-data training score as a holdout result.

### Office ranking errors

For this diagnostic only, treat the top five as selected and the five assets at or above 15% simulated isolation impact as positives. The following counts describe one office example with seven candidates.

| Actual group | Selected by ML | Outside ML top five |
|---|---:|---:|
| High impact | 3 | 2 |
| Lower impact | 2 | 0 |

- **vpn01** had the largest simulated impact at 67.3%, but ranked seventh. Its position on the longer branch affects several downstream assets.
- **jump01** ranked sixth despite impact of 17.3%, just above the labeling threshold.
- **fs01** ranked third at 13.5% impact. Its value affects the score even though it is a leaf in the office graph.
- **app01** ranked fourth at 13.5% impact. Removing it leaves the longer route to the database available.
- **ws01** illustrates a CVSS baseline miss. Its CVSS rank was seventh despite 55.8% impact because severity alone does not encode downstream reachability.

These observations explain disagreements with simulation. They do not identify definitive causes of model errors. The five-fold comparison uses rankings and does not provide a pooled binary classification confusion matrix.
