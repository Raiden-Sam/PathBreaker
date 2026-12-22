# Testing and evidence

From the repository root, complete the [rebuild steps](../README.md#rebuild-data-and-run-tests) before running the full suite. The ML integration tests read local artifacts.

```powershell
python -m pytest -q
python -m pytest tests/test_security.py -v
python -m pytest tests/test_properties.py --hypothesis-show-statistics
python -m pathbreaker.benchmark
```

The recorded Windows run passed 115 tests in 5.22 seconds. The security subset passed 15 in 1.05 seconds. An earlier Hypothesis run generated 200 passing examples per property. Each property counts as one pytest test. The benchmark is a separate command.

[CI history](https://github.com/Raiden-Sam/PathBreaker/actions/workflows/ci.yml) · [Workflow](../.github/workflows/ci.yml) · [Test sources](../tests/)

[First CI run at commit 5570dc0](https://github.com/Raiden-Sam/PathBreaker/commit/5570dc0) completed in 49 seconds. Both pipelines rebuilt and pytest passed. The screenshot shows the job outcome. Consult the expanded log for its test count. Confirm the latest tagged release separately.

![First successful CI job showing training and test stages](images/ci.webp)

## Requirement traceability

| Requirement | Implementation | Check | Recorded outcome |
|---|---|---|---|
| FR-01 | scenario.py | test_scenario.py | Validation cases passed |
| FR-02 | algorithms.py | test_algorithms.py and office CLI | All 8 reached, costs 5 and 10 |
| FR-03 | algorithms.py | test_minimum_cut and test_brandes_against_networkx | Passed. Office cut size 2 |
| FR-04 | remediation.py | test_remediation.py and test_combined_remediation | Passed. Target unreachable |
| FR-05 | planner.py and budget_report.py | test_budget_report.py | 3 units spent at budgets 3 and 4 |
| FR-06 | evaluate_v2.py | Recorded five-fold evaluation and test_pipeline_v2.py | ML 30.83%, CVSS 18.79%. Automated data checks do not independently verify fold separation. |
| FR-07 | zone_map.py | Manual comparison of both screenshots | 8 reachable before, 7 after |
| FR-08 | cli.py | test_cli_scenarios.py and office CLI | fs01 cost 9, cut size 1 |
| FR-09 | explain_v2.py | test_model_explanations and test_known_explanation | Passed. Office run verified 7 scores |
| NFR-01 | scenario.py | test_file_size and test_graph_limits | Passed |
| NFR-02 | ci.yml | Clean Ubuntu runner | First job succeeded |
| NFR-03 | benchmark.py | NetworkX comparison | Four checks passed on 301 scenarios |
| NFR-04 | dashboard.py | test_html_round_trip and test_nonfinite_report | Passed |

## Performance snapshot

Measured median time in microseconds from the local benchmark. Targets were reachable in 220 of 301 scenarios.

| Algorithm | Custom | NetworkX |
|---|---:|---:|
| BFS | 2.40 | 6.00 |
| Dijkstra | 5.80 | 8.45 |
| Yen | 61.95 | 92.15 |
| Brandes | 188.90 | 340.25 |

Hardware, graph size and implementation overhead affect timing. If a test fails, retain the traceback, seed, environment and commit before changing anything. A run collecting zero tests does not count as a successful validation.
