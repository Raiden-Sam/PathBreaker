
import random
import json

from pathlib import Path
from pathbreaker.scenario import validate_scenario


def generate_scenario(index, rng):

    node_count = rng.randint(8, 20)

    profiles = [
        ("DMZ", "HTTP"),
        ("DMZ", "VPN"),
        ("Internal", "API"),
        ("Internal", "LDAP"),
        ("Office", "SMB"),
        ("Secure", "SQL"),
        ("Admin", "SSH")
    ]

    techniques = [
        "service_exploitation",
        "credential_reuse",
        "remote_access",
        "admin_share",
        "privileged_access"
    ]

    nodes = []
    edges = []

    # Generate network hosts
    for i in range(node_count):

        zone, service = rng.choice(profiles)

        if i == 0:
            zone, service = "DMZ", "HTTP"

        nodes.append({
            "id": f"host{i + 1:02d}",
            "zone": zone,
            "services": [service],
            "patch_age_days": rng.randint(0, 365),
            "value": rng.randint(1, 10)
        })

    # Vary network connection density
    density = rng.uniform(0.08, 0.30)

    # Generate directed connections
    for source in nodes:

        for target in nodes:

            if source["id"] == target["id"]:
                continue

            if rng.random() < density:

                edges.append({
                    "source": source["id"],
                    "target": target["id"],
                    "technique": rng.choice(techniques),
                    "cost": rng.randint(1, 10)
                })

    return {
        "name": f"Synthetic Network {index:03d}",
        "entry": nodes[0]["id"],
        "nodes": nodes,
        "edges": edges
    }


def generate_dataset(count=300, seed=42):

    rng = random.Random(seed)

    output_dir = (
        Path(__file__).resolve().parent.parent
        / "scenarios"
        / "generated"
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    for index in range(1, count + 1):

        scenario = generate_scenario(index, rng)

        validate_scenario(scenario)

        file_path = output_dir / f"scenario_{index:03d}.json"

        with open(file_path, "w", encoding="utf-8") as file:
            json.dump(scenario, file, indent=4)

    print(f"Successfully generated {count} valid scenarios.")
    print(f"Saved to: {output_dir}")


if __name__ == "__main__":
    generate_dataset()

