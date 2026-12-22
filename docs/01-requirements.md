# Requirements and acceptance criteria

## Users and boundaries

A student needs to explain how a fictional network changes after a defensive action. A reviewer needs to reproduce the calculations from a clean checkout. The application runs locally. It does not discover hosts, contact devices or apply real changes.

## Functional requirements

| ID | User need | Acceptance check |
|---|---|---|
| FR-01 | Load a reliable graph | Accept the office with 8 hosts and 8 connections. Reject unknown endpoints, duplicate IDs, duplicate edges and loops. |
| FR-02 | Understand reachability | Starting at web01, reach all 8 hosts. Report two routes to db01 costing 5 and 10. |
| FR-03 | Identify choke points | Report a two-edge minimum cut to db01. Rank ad01 first by centrality at approximately 0.1905. |
| FR-04 | Compare fixes | Keep the original unchanged. Combined changes leave 3 hosts reachable and no route to db01. |
| FR-05 | Allocate a limited budget | At 3 units select rotation and patching, use 3 units and reduce risk to 2.6000. At 4 units leave 1 unused. |
| FR-06 | Review high-impact assets | Compare ML and CVSS at five positions on 300 synthetic scenarios with scenario-level holdouts. |
| FR-07 | Inspect results visually | Display zones, a highlighted lowest-cost route and both selected cut edges. Switching to After cut fades the unreachable target. |
| FR-08 | Analyze another target | For fs01 report cost 9 and a one-edge cut. Reject unknown targets. |
| FR-09 | Explain predictions | Reconstruct each score from the office average and its feature contributions within numerical tolerance. |

## Nonfunctional requirements

| ID | Acceptance check |
|---|---|
| NFR-01 | Reject files larger than 2 MiB and scenarios above 500 nodes or 5,000 edges before graph analysis. |
| NFR-02 | Rebuild both pipelines on a clean Python 3.13 CI runner and finish the automated test suite successfully. |
| NFR-03 | Compare BFS, Dijkstra, Yen and Brandes with NetworkX on the reference and generated test graphs. Record mismatches if found. |
| NFR-04 | Preserve literal scenario text in HTML data and reject nonfinite report numbers. |

The [testing matrix](05-testing.md) separates automated tests from manual observations.
