"""Run python -m pathbreaker.dashboard from the PathBreaker project root."""
import json
from pathlib import Path
import pyvis

ROOT = Path(__file__).resolve().parent.parent

def collect():
    from pathbreaker.scenario import load_scenario, validate_scenario, build_weighted_graph
    from pathbreaker.algorithms import minimum_cut, bfs
    from pathbreaker.assessment import assess_network
    from pathbreaker.labels import generate_labels
    from pathbreaker.prediction import predict_priorities
    from pathbreaker.remediation import patch_host, rotate_credentials, apply_remediations

    office = load_scenario(ROOT / "scenarios" / "office.json")
    validate_scenario(office)
    entry, target = office["entry"], "db01"
    original = build_weighted_graph(office)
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
    return dict(views=views, entry=entry, target=target, labels=generate_labels(office),
                scores=predict_priorities(office))

def render(data):
    lib = Path(pyvis.__file__).parent / "templates" / "lib"
    scripts = sorted(lib.glob("vis-*/vis-network.min.js"))
    if not scripts:
        raise FileNotFoundError("Could not find vis-network.min.js in " + str(lib))
    js = scripts[-1].read_text(encoding="utf-8")
    payload = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
    # Substitute each slot once so a literal marker inside data stays data.
    header, rest = PAGE.split("__VIS__", 1)
    middle, footer = rest.split("__DATA__", 1)
    return "".join([header, js, middle, payload, footer])

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PathBreaker | Office network</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#0a1120;color:#edf4ff;font:15px/1.5 system-ui}
main{max-width:1500px;margin:auto;padding:24px 4%}header,nav,.row,.key{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header,.row{justify-content:space-between}h1,h2,p{margin:0}h1{font-size:25px;letter-spacing:-1px}h2{font-size:17px}
small,p,.key,th{color:#abbed7;font-size:13px}nav{margin:21px 0;gap:7px}
button{cursor:pointer;background:#15233a;border:1px solid #30415a;color:#dbe8fd;border-radius:8px;padding:9px 14px;font:inherit}
button:hover,button[aria-pressed=true]{background:#96f2d3;color:#092820}
section,.stat{background:#111d31;border:1px solid #263650;border-radius:14px;padding:18px;min-width:0}
#stats,.grid{display:grid;gap:14px;margin-bottom:14px;grid-template-columns:repeat(4,1fr)}
.grid{grid-template-columns:minmax(0,1fr) 340px}.stat strong{display:block;font-size:24px}
#map{height:405px;overflow:hidden;outline:none;background:radial-gradient(#253750 1px,transparent 1px);background-size:20px 20px;margin:12px 0}
.key{gap:13px}.key b{font-size:18px}#route{font-size:16px;color:#86efce;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:right;padding:11px 4px;border-bottom:1px solid #27364e}
td:first-child,th:first-child{text-align:left}th{font-weight:500}tr:last-child td{border:0}
aside p,section p{margin-top:10px}#compare{overflow:auto}#compare table{min-width:520px}
@media(max-width:960px){.grid{grid-template-columns:1fr}#stats{grid-template-columns:1fr 1fr}#map{height:320px}}
</style><body><main>
<header><h1>PathBreaker</h1><small>Fictional Office Network &nbsp; / &nbsp; Local simulation</small></header>
<nav id="tabs" aria-label="Remediation scenario"></nav>
<div id="stats" aria-live="polite"></div>
<div class="grid"><section>
<div class="row"><h2>Network topology</h2><button id="reset">Reset view</button></div>
<div id="route"></div><div id="map"></div>
<div class="key"><span><b style="color:#b48cff">&#9679;</b> Entry</span>
<span><b style="color:#ffbc59">&#9679;</b> High impact</span><span><b style="color:#69acff">&#9679;</b> Normal</span>
<span><b style="color:#fc7185">&#9678;</b> Target</span><span>&#9676; Unreachable</span>
<span style="color:#68efb9">&#9473; Lowest cost</span></div>
<p id="removed"></p></section>
<section><h2>Original asset priorities</h2>
<p>Colors use simulated isolation impact. High impact starts at 15%.</p>
<table><thead><tr><th>Host</th><th>ML score</th><th>Impact</th></tr></thead><tbody id="ranking"></tbody></table>
<p>ML scores estimate the high-priority label. Both columns stay fixed at their original values for comparison.</p></section></div>
<section id="compare"><h2>Remediation comparison</h2><table><thead><tr><th>Scenario</th><th>Reachable</th><th>Exposure</th><th>Cost</th><th>Target</th></tr></thead><tbody id="summary"></tbody></table></section>
</main><script>
__VIS__
</script><script type="application/json" id="scenario-data">__DATA__</script><script>
const d=JSON.parse(document.getElementById("scenario-data").textContent), el=id=>document.getElementById(id);
const xy={web01:[-400,0],app01:[0,-140],db01:[400,0],vpn01:[-260,85],ws01:[-95,85],ad01:[80,85],jump01:[250,85],fs01:[80,205]};
function row(id,values){
 const tr=el(id).insertRow();values.forEach(v=>tr.insertCell().textContent=v);return tr
}
for(const r of d.scores) row('ranking',[r.host_id,(100*r.priority_score).toFixed(1)+'%',d.labels[r.host_id].impact_score.toFixed(1)+'%']);
const net=new vis.Network(el('map'),{nodes:[],edges:[]},{physics:false,edges:{smooth:false,arrows:'to',font:{color:'#eaf2fc',strokeWidth:5,strokeColor:'#111d31',size:17}},nodes:{font:{color:'#eef6ff',size:17},shape:'dot',size:21},interaction:{hover:true}});
let active=0;
function show(i){
 active=i;const v=d.views[i], path=v.path;
 Array.from(el('tabs').children).forEach((b,j)=>b.setAttribute('aria-pressed',i===j));
 Array.from(el('summary').rows).forEach((r,j)=>r.style.color=i===j?'#96f2d3':'');
 el('stats').replaceChildren();
 ['Reachable hosts','Exposure','Minimum cost','Target \\u00b7 '+d.target].forEach((label,j)=>{
 const card=document.createElement('div');card.className='stat';
 card.appendChild(document.createElement('small')).textContent=label;
 card.appendChild(document.createElement('strong')).textContent=metrics(v)[j];el('stats').append(card)
 });
 el('route').textContent=path.length?path.join(' \\u2192 '):'No route from '+d.entry+' to '+d.target;
 const removed=d.views[0].edges.filter(([a,b])=>!v.edges.some(([x,y])=>a===x&&b===y));
 el('removed').textContent=removed.length?'Removed links \\u00b7 '+removed.map(([a,b])=>a+' \\u2192 '+b).join('   /   '):'Drag hosts to reposition them. Scroll to zoom.';
 const nodes=[d.entry,...Object.keys(d.labels)].map(id=>{
 const [x,y]=Object.hasOwn(xy,id)?xy[id]:[0,0],on=v.reached.includes(id);
 const c=!on?'#37465b':id===d.entry?'#b48cff':d.labels[id].label?'#ffbc59':'#69acff';
 return {id,label:id,x,y,borderWidth:3,shapeProperties:{borderDashes:!on},color:{background:c,border:id===d.target?'#fc7185':on?c:'#adbed3'}}
 });
 const edges=v.edges.map(([from,to,w])=>{
 const best=path.some((n,k)=>n===from&&path[k+1]===to);
 return {from,to,label:String(w),width:best?4:1.5,color:{color:best?'#68efb9':'#8096b3',inherit:false}}
 });
 net.setData({nodes,edges});net.fit()
}
function metrics(v){
 const n=1+Object.keys(d.labels).length;
 return [v.reached.length+' / '+n,(100*v.reached.length/n).toFixed(1)+'%',v.cost??'\\u2014',v.path.length?'Reachable':'Unreachable']
}
d.views.forEach((v,i)=>{
 row('summary',[v.name,...metrics(v)]);
 const b=document.createElement('button');b.textContent=v.name;b.onclick=()=>show(i);el('tabs').append(b)
});
el('reset').onclick=()=>show(active);show(0);
</script></body></html>"""

if __name__ == "__main__":
    output = ROOT / "reports" / "dashboard.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(render(collect()), encoding="utf-8")
    print(f"Dashboard saved to {output}")
