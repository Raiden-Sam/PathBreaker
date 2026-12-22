"""Run python -m pathbreaker.dashboard_v2 from the project folder."""
from pathlib import Path
import joblib
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# Demonstration inputs only. Each tuple gives synthetic severity, service
# exposure and stored-admin flag. Existing explicit host fields take priority.
DEMO = {
    "web01": (7.5, True, False), "app01": (8.2, True, False),
    "vpn01": (6.4, True, False), "ws01": (4.3, False, True),
    "ad01": (7.8, False, True), "fs01": (5.6, False, False),
    "jump01": (5.2, True, True), "db01": (9.1, False, False),
}


def rank_assets(office, bundle):
    from pathbreaker.features import extract_features
    from pathbreaker.labels import generate_labels

    nodes = {node["id"]: node for node in office["nodes"]}
    records = extract_features(office)
    assumed = []
    for row in records:
        host = row["host_id"]
        node = nodes[host]
        fields = ("highest_cvss", "exposed_services", "stored_admin_credentials")
        if any(key not in node for key in fields):
            if host not in DEMO:
                raise ValueError(f"Missing V2 inputs for {host}")
            assumed.append(host)
        severity, exposed, admin = DEMO.get(host, (None, False, False))
        services = node.get("exposed_services", node["services"] if exposed else [])
        if not set(services).issubset(node["services"]):
            raise ValueError(f"Exposed service missing from inventory for {host}")
        row.update(zone=node["zone"], highest_cvss=node.get("highest_cvss", severity),
                   exposed_service_count=len(services),
                   stored_admin_credentials=int(node.get("stored_admin_credentials", admin)))

    model = bundle["model"]
    X = pd.DataFrame(records)[bundle["features"]]
    probabilities = model.predict_proba(X)[:, list(model.classes_).index(1)]
    labels = generate_labels(office)
    scores = []
    for row, score in zip(records, probabilities):
        host = row["host_id"]
        scores.append(dict(host_id=host, priority_score=float(score),
                           cvss=float(row["highest_cvss"]),
                           impact=labels[host]["impact_score"]))
    for field, key in [("priority_score", "ml_rank"), ("cvss", "cvss_rank")]:
        for item in scores:
            item[key] = 1 + sum(other[field] > item[field] for other in scores)
    scores.sort(key=lambda r: (r["ml_rank"], r["host_id"]))
    return scores, labels, assumed


def collect():
    from pathbreaker.scenario import load_scenario, validate_scenario, build_weighted_graph
    from pathbreaker.algorithms import minimum_cut, bfs
    from pathbreaker.assessment import assess_network
    from pathbreaker.remediation import patch_host, rotate_credentials, apply_remediations

    office = load_scenario(ROOT / "scenarios" / "office.json")
    validate_scenario(office)
    entry, target = office["entry"], "db01"
    original = build_weighted_graph(office)
    if set(original) != set(DEMO) or entry != "web01":
        raise ValueError("This dashboard uses the eight-host office layout.")
    bundle = joblib.load(ROOT / "models" / "priority_model_v2.joblib")
    scores, labels, assumed = rank_assets(office, bundle)
    _, cut = minimum_cut(original, entry, target)
    patch = patch_host(office, "app01")
    graphs = {
        "Original": original,
        "Patch app01": build_weighted_graph(patch),
        "Rotate ad01": build_weighted_graph(rotate_credentials(office, "ad01")),
        "Combined": build_weighted_graph(rotate_credentials(patch, "ad01")),
        "Minimum cut": apply_remediations(original, cut)
    }
    views = []
    for name, graph in graphs.items():
        report = assess_network(graph, entry, target)
        adjacent = {u: [v for v, cost in links] for u, links in graph.items()}
        views.append(dict(name=name, path=report["shortest_path"],
                          cost=report["minimum_cost"] if report["target_reachable"] else None,
                          reached=sorted(bfs(adjacent, entry, verbose=False)),
                          edges=[[u,v,w] for u in graph for v,w in graph[u]]))
    return dict(views=views, entry=entry, target=target, labels=labels,
                scores=scores, assumed=assumed)


# Extend the existing office dashboard without changing its source or V1 report.
RANKING = """
<style>
@media(min-width:1100px){.grid{grid-template-columns:minmax(0,1fr) 430px}}
#ranks{overflow:auto}
#ranks select{background:#15233a;color:white;padding:6px;border:1px solid #48617c;border-radius:6px}
#ranks th,#ranks td{white-space:nowrap;font-size:13px}
#ranks td:nth-child(2){color:#96f2d3}
</style>
<script>
(() => {
 const box=document.getElementById('ranking').closest('section');
 box.id='ranks';
 box.innerHTML='<div class="row"><h2>Office priorities · V2</h2><select aria-label="Sort assets" id="sortAssets"><option value="priority_score">ML score</option><option value="cvss">CVSS</option><option value="impact">Impact</option></select></div><table><thead><tr><th>Host</th><th>ML rank</th><th>Score</th><th>CVSS rank</th><th>CVSS</th><th>Impact</th></tr></thead><tbody id="ranking"></tbody></table><p>Rank 1 is highest. Scores and isolation impact use the original office network across all views. High impact starts at 15%.</p><p id="note"></p>';
 const select=document.getElementById('sortAssets');
 function refresh(){
   document.getElementById('ranking').replaceChildren();
   for(const r of [...d.scores].sort((a,b)=>b[select.value]-a[select.value]||a.host_id.localeCompare(b.host_id))){
     row('ranking',[r.host_id,'#'+r.ml_rank,(100*r.priority_score).toFixed(1)+'%','#'+r.cvss_rank,r.cvss.toFixed(1),r.impact.toFixed(1)+'%']);
   }
 }
 select.onchange=refresh;
 refresh();
 document.getElementById('note').textContent=d.assumed.length?
 'Synthetic V2 defaults used for '+d.assumed.join(', ')+'. See DEMO in dashboard_v2.py.':'All V2 fields supplied by the office scenario.';
 document.title='PathBreaker V2 | Office network';
 window.dispatchEvent(new Event('resize'));
})();
</script>
"""


def main():
    from pathbreaker.dashboard import render
    data = collect()
    html = render(data)
    if 'id="ranking"' not in html or "</html>" not in html:
        raise ValueError("Expected the original PathBreaker dashboard template.")
    html = html.rsplit("</html>", 1)[0] + RANKING + "</html>"
    output = ROOT / "reports" / "dashboard_v2.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(html, encoding="utf-8")
    print("Host       ML rank   ML score   CVSS rank   CVSS   Impact")
    for r in data["scores"]:
        print(f"{r['host_id']:<10} {r['ml_rank']:>6} {r['priority_score']:>10.1%}"
              f" {r['cvss_rank']:>10} {r['cvss']:>7.1f} {r['impact']:>7.1f}%")
    if data["assumed"]:
        print("Synthetic defaults used for:", ", ".join(data["assumed"]))
    print("Saved", output)


if __name__ == "__main__":
    main()
