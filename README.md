# PathBreaker

[![PathBreaker CI](https://github.com/Raiden-Sam/PathBreaker/actions/workflows/ci.yml/badge.svg)](https://github.com/Raiden-Sam/PathBreaker/actions/workflows/ci.yml)

PathBreaker helps security students compare defensive changes on a fictional network. It reads JSON scenarios and runs locally without scanning live systems.

## What changes when you apply a fix?

The office has two routes from `web01` to `db01`. Patching `app01` raises the lowest route cost from 5 to 10. Adding credential rotation at `ad01` makes the database unreachable and leaves 3 of 8 hosts reachable, including the entry.

![Office zone map with the lowest-cost route in green and two proposed cuts in dashed red](docs/images/zone-map.webp)

- Explore reachability, up to three low-cost paths, centrality and minimum edge cuts.
- Compare simulated fixes under a budget and inspect their effect on reachable asset value.
- Compare machine learning rankings with CVSS and explore individual score explanations.

## Quick start

Install Git and Python 3.13. From Windows PowerShell, start with a fresh checkout.

```powershell
git clone https://github.com/Raiden-Sam/PathBreaker.git
Set-Location PathBreaker
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -m pathbreaker.cli validate
python -m pathbreaker.cli analyze --target db01
```

The office analysis should report 8 reachable hosts, minimum cost 5 and a minimum cut of 2 edges. On Linux, create the environment with `python3.13 -m venv .venv` and activate it with `source .venv/bin/activate`.

## Rebuild data and run tests

Generated files are excluded from Git. Run these commands from the project root before using predictions, model dashboards or the full test suite. Training writes local artifacts under `models/`. Only load models you trust.

```powershell
python -c "from pathlib import Path; [Path(p).mkdir(parents=True, exist_ok=True) for p in ('data','models','reports','scenarios/generated','scenarios/generated_v2')]"
python -m pathbreaker.generator
python -m pathbreaker.dataset
python -m pathbreaker.train
python -m pathbreaker.generator_v2
python -m pathbreaker.dataset_v2
python -m pathbreaker.train_v2
python -m pytest -q -ra
```

The local Windows run passed 115 tests. [GitHub Actions](https://github.com/Raiden-Sam/PathBreaker/actions/workflows/ci.yml) also rebuilds both pipelines and runs pytest on Ubuntu with Python 3.13. The first run passed in 49 seconds.

## One-click launcher (Windows)

After completing the initial setup and rebuilding both machine
learning models, double-click `Launch.bat` in the project root.

The launcher automatically generates and opens four interactive
dashboards in a single browser tab.

| Dashboard | Description |
|---|---|
| Office Network | Network topology and remediation simulations |
| Zone Map | Security zones, attack paths and minimum cuts |
| Remediation Budget | Budget allocation and risk reduction |
| V2 Scores & Explanations | ML prioritization and Shapley explanations |

### Requirements

- Windows
- Python 3.13
- Configured virtual environment (.venv)
- Installed dependencies
- Both trained ML models

No manual virtual environment activation is required when using
the launcher.


## Explore the reports

| Command | Output |
|---|---|
| `python -m pathbreaker.cli simulate` | Four office remediation comparisons in the terminal |
| `python -m pathbreaker.zone_map` | `reports/zone_map.html` |
| `python -m pathbreaker.budget_report --budget 3` | `reports/budget_report.html` |
| `python -m pathbreaker.explain_v2` | `reports/dashboard_v2_xai.html` |

Open the HTML files in a browser. For a different scenario, use `python -m pathbreaker.cli analyze scenarios/example.json --target HOST` with your own JSON path and target ID. The scenario supplies the entry host. The reference budget and ML dashboards use the office scenario.

## Results

| Experiment | Observed result |
|---|---|
| Office budget of 3 units | Risk fell from 8.8667 to 2.6000, a 70.68% reduction. Reachable asset value fell from 52 to 9. |
| Five held-out folds across 300 synthetic scenarios | Mean Precision@5 was 30.83% for ML and 18.79% for CVSS, a 12.04 percentage point difference. |
| Graph benchmark | Four checks against NetworkX passed on 301 scenarios. |

## Architecture

```mermaid
flowchart TD
  A[Scenario JSON] --> B[Validation]
  B --> C[Graph algorithms]
  C --> D[Risk and remediation]
  C --> E[Asset features]
  E --> F[Priority model]
  D --> G[Local reports]
  F --> G
```

## Configuration and limits

The local demo needs no API keys or service credentials. Scenario files define directed connections, effort costs and asset values. Risk depends on those assumptions. A greedy planner can miss a better combination. Synthetic rankings do not establish real-world compromise probabilities.

## Documentation

- [Architecture and algorithms](docs/02-architecture.md)
- [Data and model evaluation](docs/03-data-and-model.md)
- [Workflow configuration](.github/workflows/ci.yml)
- [Requirements](docs/01-requirements.md)
- [Security and threat model](docs/04-security.md)
- [Testing and evidence](docs/05-testing.md)
- [Command reference](docs/06-cli.md)
- [Local operations](docs/07-operations.md)
- [Illustrated user guide](docs/08-user-guide.md)
- [AI assistance disclosure](docs/ai-usage.md)
- [Architecture decisions](docs/adr/)
- [Changelog](CHANGELOG.md)
