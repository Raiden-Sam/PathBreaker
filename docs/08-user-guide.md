# User guide

Complete the [setup and model rebuild](../README.md) before the walkthrough. Open each generated HTML file from the reports folder.

## 1. Trace the office routes

Run `python -m pathbreaker.cli analyze`. Start with the two numbers 5 and 10. They represent the summed effort of the two routes to db01. A lower cost means less modeled effort. It does not measure elapsed time.

Run `python -m pathbreaker.zone_map` and open **zone_map.html**. The green route passes through app01. The dashed marks preview the selected minimum cut. Drag a host to separate labels or use **Reset layout**.

![Original graph with two paths to the database](images/zone-map.webp)

## 2. Check the cut

Select **After cut**. The two dashed links remain visible for comparison but no longer contribute to reachability. The faded database is unreachable. Seven other hosts remain reachable. Select **Original** to restore the first view.

![After cut with the target faded](images/cut.webp)

## 3. Choose a budget

Run `python -m pathbreaker.budget_report` and open **budget_report.html**. Select 0 for the baseline, 2 to see rotation alone and 3 to add patching. At 4, one unit remains because the last available action produces no additional benefit. The planner compares benefit per unit after every choice.

![Budget 3 showing two fixes, 70.68 percent risk reduction and nine reachable value units](images/budget.webp)

## 4. Explain a ranking

Run `python -m pathbreaker.explain_v2` and open **dashboard_v2_xai.html**. In Office priorities, switch the sort order between ML, CVSS and impact. The priority table stays on the original network while the simulation changes. The report flags synthetic inputs.

Expand **ad01**. The displayed office average is 90.29%. The combined contributions add about 8.71 percentage points to reach 99%. Expand **vpn01** to examine a disagreement between impact and the model. A score is not a probability of compromise.

![Office feature contributions and expanded ad01 explanation](images/xai.webp)
