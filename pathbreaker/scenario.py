"""Load and validate local PathBreaker JSON files."""
import json
import math
from pathlib import Path
from jsonschema import validate

# Local demo resource limits. Adjust together with performance testing.
MAX_BYTES = 2 * 1024 * 1024
MAX_HOSTS = 500
MAX_EDGES = 5000
MAX_SERVICES = 128
MAX_TEXT = 256


def _unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"Duplicate JSON key: {key[:64]!r}")
        obj[key] = value
    return obj


def _number(text):
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("JSON numbers must be finite.")
    return value


def load_scenario(file_path):
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Expected a regular JSON file: {path}")
    with path.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError(f"JSON file exceeds {MAX_BYTES} bytes.")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique_keys,
                          parse_constant=_number, parse_float=_number)
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep.") from exc


def build_weighted_graph(scenario):
    graph = {node["id"]: [] for node in scenario["nodes"]}
    for edge in scenario["edges"]:
        graph[edge["source"]].append((edge["target"], edge["cost"]))
    return graph


def _limits(obj, depth=0):
    if depth > 8:
        raise ValueError("Scenario nesting is too deep.")
    if isinstance(obj, dict):
        for key, value in obj.items():
            _limits(key, depth + 1)
            _limits(value, depth + 1)
    elif isinstance(obj, list):
        for item in obj:
            _limits(item, depth + 1)
    elif isinstance(obj, str):
        if len(obj) > MAX_TEXT or any(ord(c) < 32 or 127 <= ord(c) <= 159
                                      or 0xD800 <= ord(c) <= 0xDFFF for c in obj):
            raise ValueError("Scenario text is too long or contains invalid characters.")
    elif isinstance(obj, float) and not math.isfinite(obj):
        raise ValueError("Scenario numbers must be finite.")


def validate_scenario(scenario):
    if isinstance(scenario, dict):
        for key, limit in (("nodes", MAX_HOSTS), ("edges", MAX_EDGES)):
            items = scenario.get(key)
            if isinstance(items, list) and len(items) > limit:
                raise ValueError(f"Too many {key}. Maximum: {limit}")
        nodes = scenario.get("nodes")
        if isinstance(nodes, list):
            for node in nodes:
                if isinstance(node, dict):
                    for field in ("services", "exposed_services"):
                        services = node.get(field)
                        if isinstance(services, list) and len(services) > MAX_SERVICES:
                            raise ValueError(f"Too many {field}. Maximum: {MAX_SERVICES}")
    _limits(scenario)
    schema_path = Path(__file__).resolve().parents[1] / "scenarios" / "schema.json"
    validate(instance=scenario, schema=load_scenario(schema_path))

    ids = {n["id"] for n in scenario["nodes"]}
    if len(ids) != len(scenario["nodes"]):
        raise ValueError("Duplicate host IDs detected.")
    if scenario["entry"] not in ids:
        raise ValueError("Entry point does not exist.")
    for node in scenario["nodes"]:
        if not set(node.get("exposed_services", [])).issubset(node["services"]):
            raise ValueError(f"Exposed service missing from inventory for {node['id']}")

    seen = set()
    for edge in scenario["edges"]:
        source, target = edge["source"], edge["target"]
        if source not in ids:
            raise ValueError(f"Invalid source: {source}")
        if target not in ids:
            raise ValueError(f"Invalid target: {target}")
        if source == target:
            raise ValueError(f"Self-loop detected: {source}")
        if (source, target) in seen:
            raise ValueError(f"Duplicate connection: {source} -> {target}")
        seen.add((source, target))
    return True
