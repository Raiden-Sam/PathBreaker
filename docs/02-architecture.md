# Architecture and algorithms

PathBreaker runs as a local Python application. Scenario files cross the input boundary in `scenario.py`, which validates the schema, host references and graph constraints. The package keeps graph analysis independent of HTML rendering. This allows tests and the CLI to use the same graph functions.

## Analysis sequence

```mermaid
sequenceDiagram
    actor User
    participant CLI
    participant Scenario
    participant Algorithms
    User->>CLI: Choose JSON and target
    CLI->>Scenario: Load and validate
    Scenario-->>CLI: Directed graph and entry
    CLI->>Algorithms: Compute reachability and lowest cost
    Algorithms-->>CLI: Reached set, path and cost
    opt Distinct reachable target
        CLI->>Algorithms: Find alternatives and minimum cut
        Algorithms-->>CLI: Routes and selected edges
    end
    CLI->>Algorithms: Compute centrality
    CLI-->>User: Display analysis
```

## Algorithm notes

Let V count hosts and E count directed edges. These are algorithmic estimates. Exact runtime depends on graph size and implementation.

| Operation | Pseudocode | Time |
|---|---|---|
| BFS | Mark entry, queue it, then dequeue and enqueue each unseen neighbor until empty. | O(V + E) |
| Dijkstra | Push entry at cost zero. Pop the lowest cost, skip stale entries and push each improvement. Follow predecessor links back from the target. | O((V + E) log V) on a simple graph with a binary heap |
| Minimum edge cut | Assign each connection unit capacity, compute a maximum flow, then return edges crossing the residual reachable partition. | Flow solver cost plus O(V + E) for partition extraction |
| Greedy planning | Simulate every affordable remaining fix. Select the largest positive risk reduction per cost unit, update the graph and repeat until no improvement fits. | O(F² × R) for F candidates and cost R per candidate simulation and risk evaluation |

The risk implementation runs Dijkstra separately for each non-entry asset. A single-source distance computation could reduce repeated work. A minimum cut minimizes edge count for one target. The planner instead considers the total risk across assets and individual fix costs, so these operations can recommend different changes.

## Design choices

- JSON makes small, fictional networks easy to inspect and reproduce. Explicit size limits keep the local workload bounded but restrict larger scenarios.
- Static HTML reports open without a server. They show precomputed scenarios and must be regenerated after model or input changes.
- NetworkX provides reference results for graph checks. The benchmark covers the tested graph collection and does not guarantee agreement for every graph.

## Scenario data model

The relationships below describe JSON records. A host ID is unique within a scenario. Each directed source and target pair can occur only once in that scenario.

```mermaid
erDiagram
    SCENARIO ||--|{ HOST : contains
    SCENARIO ||--o{ EDGE : defines
    HOST ||--o{ EDGE : originates
    HOST ||--o{ EDGE : receives
    SCENARIO {
        string name
        string entry
        int seed
    }
    HOST {
        string id
        string zone
        string[] services
        int patch_age_days
        int value
    }
    EDGE {
        string source
        string target
        string technique
        int cost
    }
```

The seed and V2 fields are optional in the common schema. V2 host extensions include highest CVSS, exposed services and a stored administrator credential flag. An edge denotes an assumed possible transition, with effort from 1 through 10. Results depend on the modeled entry, edges and costs.

## Additional complexity notes

With positive weights and binary heaps, weighted Brandes runs one shortest-path search and a dependency accumulation per source, giving an O(V(V + E) log V) bound. For Yen's algorithm, up to k paths can generate O(kV) spur searches, each with Dijkstra cost. Graph copying, comparing candidate paths and maintaining the candidate queue add work. These estimates describe the algorithms and do not predict measured wall-clock times.
