# Command reference

Run commands in the activated environment at the project root. Use `python -m pathbreaker.cli --help` for the command list.

| Command | Input and result |
|---|---|
| `python -m pathbreaker.cli validate` | Validate office.json. Expect 8 hosts and 8 connections. |
| `python -m pathbreaker.cli analyze --target fs01` | Office graph. Expect one route of cost 9. |
| `python -m pathbreaker.cli analyze scenarios/office.json --target ad01` | Explicit JSON path. Expect cost 7. |
| `python -m pathbreaker.cli simulate --target db01 --patch app01 --rotate ad01` | Compare patch, rotation, combined changes and minimum cut. |
| `python -m pathbreaker.cli predict` | Rank original office assets with the original trained pipeline. |
| `python -m pathbreaker.cli dashboard --no-open` | Write reports/dashboard.html without opening the browser. |

For validate, analyze and simulate, choose a positional JSON path or use `--scenario`. Supply `--target` for other scenario files during analysis and simulation. The entry comes from the JSON. Custom simulations always consider the cut when applicable. Supply patch and rotation IDs explicitly for those comparisons.

## Report modules

| Command | Result |
|---|---|
| `python -m pathbreaker.zone_map --target db01` | reports/zone_map.html |
| `python -m pathbreaker.budget_report --budget 3` | reports/budget_report.html with 3 selected, range 0 through 4 |
| `python -m pathbreaker.dashboard_v2` | reports/dashboard_v2.html |
| `python -m pathbreaker.explain_v2` | reports/dashboard_v2_xai.html |
| `python -m pathbreaker.benchmark` | reports/benchmark.json |

## Troubleshooting

- **Unknown target** — check IDs and capitalization. An unreachable valid target is a legitimate graph result.
- **No module named pathbreaker** — open the folder containing the package and execute the command from that folder.
- **Missing model or CSV** — run the README rebuild commands in order.
- **Entry equals target** — cost is zero, and removing edges cannot separate a node from itself.
