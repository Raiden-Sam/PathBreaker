from pathlib import Path
from html import escape

from pyvis.network import Network

from pathbreaker.scenario import (
    load_scenario,
    validate_scenario
)

from pathbreaker.prediction import predict_priorities

from pathbreaker.labels import generate_labels

from pathbreaker.algorithms import dijkstra

from pathbreaker.scenario import build_weighted_graph


def visualize_scenario(scenario, target="db01"):

    validate_scenario(scenario)

    network = Network(
        height="750px",
        width="100%",
        directed=True,
        bgcolor="#0f172a",
        font_color="#ffffff",
        cdn_resources="in_line"
    )

    network.barnes_hut(
        gravity=-12000,
        central_gravity=0.15,
        spring_length=220,
        spring_strength=0.03,
        damping=0.5
    )
    
    predictions = {
        result["host_id"]: result
        for result in predict_priorities(scenario)
    }

    labels = generate_labels(scenario)

    # Calculate the shortest path
    graph = build_weighted_graph(scenario)

    _, shortest_path = dijkstra(graph, scenario["entry"], target)
    shortest_edges = set(zip(shortest_path, shortest_path[1:]))

    # Create network nodes
    for node in scenario["nodes"]:

        host_id = node["id"]

        if host_id == scenario["entry"]:
            color = "#9333ea"
        elif labels[host_id]["label"] == 1:
            color = "#f59e0b"
        else:
            color = "#3b82f6"

        prediction = predictions.get(host_id)

        ml_score = (
            f"{prediction['priority_score']:.2%}"
            if prediction else "N/A"
        )

        impact = (
            f"{labels[host_id]['impact_score']:.2f}%"
            if host_id in labels else "N/A"
        )

        tooltip = (
            f"Host: {escape(host_id)}<br>"
            f"Zone: {escape(node['zone'])}<br>"
            f"Asset value: {node['value']}<br>"
            f"Patch age: {node['patch_age_days']} days<br>"
            f"ML score: {ml_score}<br>"
            f"Simulated impact: {impact}"
        )

        network.add_node(
            host_id,
            label=host_id,
            title=tooltip,
            color={
                "background": color,
                "border": (
                    "#ef4444"
                    if host_id == target
                    else color
                )
            },
            borderWidth=4 if host_id == target else 1,
            size=20 + node["value"]
        )

    # Create directed connections
    for edge in scenario["edges"]:

        on_path = (edge["source"], edge["target"]) in shortest_edges
        network.add_edge(
            edge["source"],
            edge["target"],
            label=str(edge["cost"]),
            title=escape(edge["technique"]),
            arrows="to",
            color="#22c55e" if on_path else "#94a3b8",
            width=4 if on_path else 1.5,
            font={"color": "#ffffff", "size": 18,
                  "strokeWidth": 3, "strokeColor": "#0f172a"}
        )

    # Create output directory
    output_dir = (
        Path(__file__).resolve().parent.parent
        / "reports"
    )

    output_dir.mkdir(exist_ok=True)

    output_path = output_dir / "office_network.html"

    html_content = network.generate_html(notebook=False)

    with open(output_path, "w", encoding="utf-8") as file:
        file.write(html_content)

    print(f"Network graph saved to: {output_path}")


if __name__ == "__main__":

    scenario_path = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "office.json"
    )

    scenario = load_scenario(scenario_path)

    visualize_scenario(scenario)

