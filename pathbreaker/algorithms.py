########BFS(Breadth-First Serach)#######

from collections import deque 
import heapq
import networkx as nx


def bfs(graph, start, verbose=True):
    visited = set()
    queue = deque([start])

    visited.add(start)

    while queue:
        current = queue.popleft()

        if verbose:
         print(current)

        for neighbor in graph[current]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)

    return visited


######Dijkstra's Algorithm (Calculating The Cost of Nodes Connections)#######


def dijkstra(graph, start, target):
    # Initial distances
    distances = {node: float("inf") for node in graph}
    distances[start] = 0

    # Store the previous node for path reconstruction
    previous = {}

    # Priority queue: (distance, node)
    priority_queue = [(0, start)]

    while priority_queue:
        current_distance, current = heapq.heappop(priority_queue)

        # Skip outdated entries
        if current_distance > distances[current]:
            continue

        # Stop when the target is reached
        if current == target:
            break

        for neighbor, cost in graph[current]:
            new_distance = current_distance + cost

            if new_distance < distances[neighbor]:
                distances[neighbor] = new_distance
                previous[neighbor] = current

                heapq.heappush(
                    priority_queue,
                    (new_distance, neighbor)
                )

    # Target is unreachable
    if distances[target] == float("inf"):
        return float("inf"), []

    # Reconstruct the shortest path
    path = []
    current = target

    while current != start:
        path.append(current)
        current = previous[current]

    path.append(start)
    path.reverse()

    return distances[target], path


###### K-Shortest Paths Algorithm ######

def k_shortest_paths(graph, start, target, k=3):
    G = nx.DiGraph()
    G.add_nodes_from(graph)

    for node, neighbors in graph.items():
        for neighbor, cost in neighbors:
            G.add_edge(node, neighbor, weight=cost)

    paths = nx.shortest_simple_paths(
        G,
        start,
        target,
        weight="weight"
    )

    results = []

    for path in paths:
        if len(results) >= k:
            break

        total_cost = sum(
            G[path[i]][path[i + 1]]["weight"]
            for i in range(len(path) - 1)
        )

        results.append({
            "path": path,
            "cost": total_cost
        })

    return results


###### Betweenness Centrality ######

def betweenness_centrality(graph):
    G = nx.DiGraph()

    G.add_nodes_from(graph)

    for node, neighbors in graph.items():
        for neighbor, cost in neighbors:
            G.add_edge(node, neighbor, weight=cost)

    centrality = nx.betweenness_centrality(
        G,
        normalized=True,
        weight="weight"
    )

    return centrality

###### Minimum Cut Algorithm ######

def minimum_cut(graph, start, target):
    G = nx.DiGraph()

    G.add_nodes_from(graph)

    for node, neighbors in graph.items():
        for neighbor, cost in neighbors:
            G.add_edge(node, neighbor, capacity=1)

    cut_value, partition = nx.minimum_cut(
        G,
        start,
        target,
        capacity="capacity"
    )

    reachable, non_reachable = partition

    cut_edges = []

    for node in reachable:
        for neighbor in G[node]:
            if neighbor in non_reachable:
                cut_edges.append((node, neighbor))

    return cut_value, cut_edges



###### Custom Yen's Algorithm ######

def yen_k_shortest_paths(graph, start, target, k=3):

    if k <= 0:
        return []

    first_cost, first_path = dijkstra(graph, start, target)

    if not first_path:
        return []

    accepted = [(first_cost, first_path)]
    candidates = []
    seen = {tuple(first_path)}

    edge_costs = {
        (source, neighbor): cost
        for source, neighbors in graph.items()
        for neighbor, cost in neighbors
    }

    for _ in range(1, k):

        previous_path = accepted[-1][1]

        for i in range(len(previous_path) - 1):

            spur_node = previous_path[i]
            root_path = previous_path[:i + 1]

            blocked_nodes = set(root_path[:-1])
            blocked_edges = set()

            for _, path in accepted:
                if len(path) > i + 1 and path[:i + 1] == root_path:
                    blocked_edges.add((path[i], path[i + 1]))

            modified_graph = {
                node: [
                    (neighbor, cost)
                    for neighbor, cost in neighbors
                    if neighbor not in blocked_nodes
                    and (node, neighbor) not in blocked_edges
                ]
                for node, neighbors in graph.items()
                if node not in blocked_nodes
            }

            spur_cost, spur_path = dijkstra(
                modified_graph,
                spur_node,
                target
            )

            if not spur_path:
                continue

            total_path = root_path[:-1] + spur_path
            path_key = tuple(total_path)

            if path_key in seen:
                continue

            root_cost = sum(
                edge_costs[(root_path[j], root_path[j + 1])]
                for j in range(len(root_path) - 1)
            )

            total_cost = root_cost + spur_cost

            heapq.heappush(
                candidates,
                (total_cost, path_key)
            )

            seen.add(path_key)

        if not candidates:
            break

        cost, path = heapq.heappop(candidates)
        accepted.append((cost, list(path)))

    return [
        {"path": path, "cost": cost}
        for cost, path in accepted
    ]


###### Custom Brandes' Algorithm ######

def brandes_betweenness_centrality(graph):

    centrality = {node: 0.0 for node in graph}

    for source in graph:

        stack = []

        predecessors = {
            node: [] for node in graph
        }

        sigma = {node: 0 for node in graph}
        sigma[source] = 1

        distances = {
            node: float("inf") for node in graph
        }
        distances[source] = 0

        priority_queue = [(0, source)]

        # Phase 1: Find shortest paths
        while priority_queue:

            distance, current = heapq.heappop(
                priority_queue
            )

            if distance > distances[current]:
                continue

            stack.append(current)

            for neighbor, cost in graph[current]:

                new_distance = distance + cost

                if new_distance < distances[neighbor]:

                    distances[neighbor] = new_distance
                    sigma[neighbor] = sigma[current]
                    predecessors[neighbor] = [current]

                    heapq.heappush(
                        priority_queue,
                        (new_distance, neighbor)
                    )

                elif new_distance == distances[neighbor]:

                    sigma[neighbor] += sigma[current]
                    predecessors[neighbor].append(current)

        # Phase 2: Accumulate dependencies
        dependency = {node: 0.0 for node in graph}

        while stack:

            current = stack.pop()

            for predecessor in predecessors[current]:

                dependency[predecessor] += (
                    sigma[predecessor] / sigma[current]
                ) * (
                    1 + dependency[current]
                )

            if current != source:
                centrality[current] += dependency[current]

    # Phase 3: Normalize directed graph scores
    n = len(graph)

    if n > 2:

        normalization = 1 / ((n - 1) * (n - 2))

        for node in centrality:
            centrality[node] *= normalization

    return centrality

