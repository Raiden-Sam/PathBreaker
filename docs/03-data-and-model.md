# Data and model evaluation

## Dataset

The V2 generator produced 300 synthetic networks from seeds 42001 through 42300. The networks contained 4,222 hosts. Excluding one entry per network left 3,922 asset records. The recorded split by label was 605 high-priority and 3,317 normal. These are simulated outcomes with no observed incidents or live network data.

The scenario labels use simulated isolation impact. The office dashboard flags high impact at 15%. The budget planner separately computes risk by summing asset value divided by one plus the lowest path cost for reachable non-entry assets. Changes in these two measures can differ.

## Inputs

The 12 inputs are asset value, patch age, incoming and outgoing degree, betweenness centrality, reachability, entry cost, network size, zone, highest CVSS, exposed service count and stored administrator credential indicator. Host IDs, scenario seeds and the simulated outcome are excluded from model inputs.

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
