"""Local PathBreaker CLI for fictional JSON scenarios."""
import argparse
from pathlib import Path
import sys
import webbrowser

ROOT = Path(__file__).resolve().parent.parent
OFFICE = ROOT / "scenarios" / "office.json"


def show_assessment(name, graph, entry, target):
    from .algorithms import bfs, dijkstra

    links = {u: [v for v, _ in edges] for u, edges in graph.items()}
    reached = bfs(links, entry, verbose=False)
    cost, path = dijkstra(graph, entry, target)
    paths = []
    if entry == target:
        paths = [{"path": [entry], "cost": 0}]
    elif path:
        from .algorithms import k_shortest_paths
        paths = list(k_shortest_paths(graph, entry, target, k=3))

    print(f"\n{name}")
    print(f"Entry: {entry} | Target: {target}")
    print(f"Reachable hosts: {len(reached)}/{len(graph)}")
    print("Reached:", ", ".join(sorted(reached)))
    print(f"Exposure: {100 * len(reached) / len(graph):.1f}%")
    print(f"Discovered paths (up to 3): {len(paths)}")
    if path:
        print("Lowest-cost path:", " -> ".join(path))
        print("Minimum cost:", cost)
        for i, item in enumerate(paths, 1):
            print(f"Path {i} (cost {item['cost']}):", " -> ".join(item["path"]))
    else:
        print(f"{target} is unreachable")
    return bool(path)


def check_host(graph, host, option):
    if host not in graph:
        raise ValueError(f"Unknown {option} host {host!r}. Choose from: "
                         + ", ".join(sorted(graph)))


def run(args):
    from .scenario import load_scenario, validate_scenario, build_weighted_graph
    from jsonschema.exceptions import ValidationError

    source = getattr(args, "scenario", None) or getattr(args, "file", None) or OFFICE
    office = source.resolve() == OFFICE.resolve()
    scenario = load_scenario(source)
    try:
        validate_scenario(scenario)
    except ValidationError as exc:
        raise ValueError(f"{exc.json_path}: {exc.message}") from exc

    if args.command == "validate":
        print("Scenario validation: PASSED")
        print(f"{scenario['name']} | {len(scenario['nodes'])} hosts | "
              f"{len(scenario['edges'])} connections")
        return

    if args.command == "predict":
        from .prediction import predict_priorities
        print("Asset priorities (model scores)")
        for row in predict_priorities(scenario):
            print(f"{row['host_id']:<15} {row['priority']:<10} "
                  f"{row['priority_score']:.2%}")
        return

    if args.command == "dashboard":
        from .dashboard import collect, render
        output = ROOT / "reports" / "dashboard.html"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(render(collect()), encoding="utf-8")
        print("Dashboard saved to:", output)
        if not args.no_open:
            webbrowser.open(output.as_uri())
        return

    graph = build_weighted_graph(scenario)
    entry = scenario["entry"]
    target = args.target
    if target is None:
        if office and "db01" in graph:
            target = "db01"
        else:
            raise ValueError("Specify --target HOST. Choose from: " + ", ".join(sorted(graph)))
    check_host(graph, target, "target")

    patch = rotate = None
    if args.command == "simulate":
        patch, rotate = args.patch, args.rotate
        if office and patch is None and rotate is None:
            patch = "app01" if "app01" in graph else None
            rotate = "ad01" if "ad01" in graph else None
        for option, host in [("patch", patch), ("rotate", rotate)]:
            if host is not None:
                check_host(graph, host, option)

    name = "Original office" if office else scenario["name"]
    reachable = show_assessment(name, graph, entry, target)
    cut = []
    if entry == target:
        print("Minimum cut: entry and target are identical. No edge cut can separate them.")
    elif not reachable:
        print("Minimum cut: 0 (already unreachable)")
    else:
        from .algorithms import minimum_cut
        _, edges = minimum_cut(graph, entry, target)
        cut = sorted(edges)
        print("Minimum connections to remove:", len(cut))
        for u, v in cut:
            print(f"Cut: {u} -> {v}")

    if args.command == "analyze":
        from .algorithms import betweenness_centrality
        scores = dict.fromkeys(graph, 0.0)
        if len(graph) > 2 and any(graph.values()):
            scores.update(betweenness_centrality(graph))
        print("Betweenness centrality:")
        for host in sorted(scores, key=lambda h: (-scores[h], h)):
            print(f"{host}: {scores[host]:.4f}")
        return

    from .remediation import patch_host, rotate_credentials, apply_remediations

    def compare(label, changed):
        show_assessment(label, build_weighted_graph(changed), entry, target)

    if patch is not None:
        patched = patch_host(scenario, patch)
        compare(f"Patch {patch}", patched)
    if rotate is not None:
        compare(f"Rotate {rotate}", rotate_credentials(scenario, rotate))
    if patch is not None and rotate is not None:
        compare("Combined", rotate_credentials(patched, rotate))
    if cut:
        show_assessment("Minimum cut", apply_remediations(graph, cut), entry, target)
        for u, v in cut:
            print(f"Removed: {u} -> {v}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="PathBreaker local simulation")
    commands = parser.add_subparsers(dest="command", required=True)
    for command, help_text in [
        ("validate", "Check a JSON scenario"),
        ("analyze", "Show reachability, paths, minimum cut and centrality"),
        ("simulate", "Compare a minimum cut and optional fixes"),
    ]:
        sub = commands.add_parser(command, help=help_text)
        inputs = sub.add_mutually_exclusive_group()
        inputs.add_argument("file", nargs="?", type=Path, help="JSON file (default office.json)")
        inputs.add_argument("--scenario", type=Path, help="Alternative to positional file")
        if command != "validate":
            sub.add_argument("--target", help="Target host ID (office default db01)")
        if command == "simulate":
            sub.add_argument("--patch", metavar="HOST", help="Simulate patching this host")
            sub.add_argument("--rotate", metavar="HOST", help="Simulate credential rotation")
    commands.add_parser("predict", help="Rank the original office assets")
    dashboard = commands.add_parser("dashboard", help="Generate the original office report")
    dashboard.add_argument("--no-open", action="store_true", help="Save without opening")
    args = parser.parse_args(argv)
    try:
        run(args)
    except (OSError, ImportError, ValueError, KeyError) as exc:
        print(f"PathBreaker error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
