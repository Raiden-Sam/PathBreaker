"""Offline zone and minimum-cut report. Run python -m pathbreaker.zone_map."""
import argparse
import json
from pathlib import Path
import networkx as nx
from jsonschema.exceptions import ValidationError
from .scenario import load_scenario, validate_scenario, build_weighted_graph
from .algorithms import bfs, dijkstra, minimum_cut

ROOT = Path(__file__).resolve().parents[1]
OFFICE = ROOT / "scenarios" / "office.json"


def report(scenario, target):
    validate_scenario(scenario)
    entry = scenario["entry"]
    graph = build_weighted_graph(scenario)
    if target not in graph:
        raise ValueError("Choose --target from " + ", ".join(sorted(graph)))

    def snapshot(g):
        reached = bfs({u: [v for v, _ in edges] for u, edges in g.items()},
                      entry, verbose=False)
        cost, path = dijkstra(g, entry, target)
        return dict(reached=sorted(reached), cost=cost if path else None, path=path)

    before = snapshot(graph)
    cut = set()
    if entry != target and before["path"]:
        _, edges = minimum_cut(graph, entry, target)
        cut = set(map(tuple, edges))
    changed = {u: [(v, w) for v, w in links if (u, v) not in cut]
               for u, links in graph.items()}
    after = snapshot(changed)
    if entry != target and after["path"]:
        raise ValueError("The selected cut did not separate entry and target.")
    layout = nx.Graph()
    layout.add_nodes_from(graph)
    links = [(u, v, w) for u, edges in graph.items() for v, w in edges]
    layout.add_edges_from((u, v) for u, v, _ in links)
    pos = nx.spring_layout(layout, seed=42, iterations=150)
    # Rotate the layout so the entry-to-target axis runs left to right.
    import math
    dx, dy = pos[target] - pos[entry]
    angle = math.atan2(dy, dx)
    c, s = math.cos(angle), math.sin(angle)
    points = {u: (float(x*c+y*s), float(y*c-x*s)) for u,(x,y) in pos.items()}
    xs, ys = zip(*points.values())
    def scale(x, axis, size):
        span = max(axis) - min(axis)
        return 0.5*size if span < 1e-5 else 75+(x-min(axis))*(size-150)/span
    width = max(980, 230*math.ceil(math.sqrt(len(graph))))
    height = max(510, int(width*0.55))
    nodes = []
    for node in scenario["nodes"]:
        u = node["id"]
        x, y = points[u]
        nodes.append(dict(id=u, zone=node["zone"], x=scale(x,xs,width), y=scale(y,ys,height)))
    # Keep the reference office stable when switching targets.
    office_positions = {"web01": (80,235), "app01": (490,80), "db01": (900,235),
                        "vpn01": (235,320), "ws01": (400,320), "ad01": (565,320),
                        "jump01": (730,320), "fs01": (565,465)}
    if set(graph) == set(office_positions):
        for item in nodes:
            item["x"], item["y"] = office_positions[item["id"]]
    return dict(name=scenario["name"], entry=entry, target=target, nodes=nodes,
                edges=links, cut=sorted(cut), views=[before, after], w=width, h=height)


def render(data):
    payload = json.dumps(data, allow_nan=False).replace("<", r"\u003c")
    return HTML.replace("__DATA__", payload)


HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>PathBreaker | Zone map</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#091222;color:#eef5ff;font:15px/1.55 system-ui}
main{max-width:1200px;margin:auto;padding:3vw}header,nav,footer,#zones{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header{justify-content:space-between}h1{font-size:26px;margin:4px 0}small{color:#83e6d0;letter-spacing:2px}
button,section{background:#122039;border:1px solid #304462;border-radius:12px;color:inherit}
button{padding:10px 15px;cursor:pointer;font-weight:600}button[aria-pressed=true]{background:#88ecd5;color:#091222}
section{margin-top:18px;overflow:hidden}#metrics,footer,#zones{padding:14px 20px}
#metrics{background:#172943;font-size:16px}#route{color:#8af1d7;overflow-wrap:anywhere}
svg{display:block;width:100%;background:#101d32;touch-action:none}svg text{fill:white;text-anchor:middle;font:600 14px system-ui;paint-order:stroke;stroke:#101d32;stroke-width:5;pointer-events:none}
g.host{cursor:grab}#zones,footer,p{color:#becde4}#zones span{display:inline-flex;align-items:center;gap:6px}
i{width:11px;height:11px;border-radius:50%}footer{border-top:1px solid #304462}
#cuts{color:#ffacac;overflow-wrap:anywhere}p{font-size:13px}
</style><main><header><div><small>PATHBREAKER / ZONE MAP</small><h1 id="name"></h1></div>
<nav><button id="original">Original</button><button id="after">After cut</button><button id="reset">Reset layout</button></nav></header>
<section><div id="metrics"><strong id="stats"></strong><div id="route"></div></div>
<div id="zones"></div><svg id="map" aria-label="Directed network by zone"></svg>
<footer><span style="color:#79f2d3">━ Lowest cost</span><span style="color:#ffa2a2">┄ Selected cut</span>
<span>Double ring · Target</span><span>Faded · Unreachable</span></footer></section>
<h3 id="heading"></h3><div id="cuts"></div><p>Drag hosts to reposition. Edge numbers show effort. Dashed lines in the after view show removed connections for comparison only. All changes are simulated.</p></main>
<script>
const d=__DATA__, $=id=>document.getElementById(id), svg=$('map');
const colors=['#8fbaff','#ffbc69','#bd9aff','#6de4cc','#f78cb7','#dae478'];
const zones=[...new Set(d.nodes.map(n=>n.zone))].sort();
const byId=new Map(d.nodes.map(n=>[n.id,n])), initial=d.nodes.map(n=>[n.x,n.y]);
let mode=0,drag=null;
$('name').textContent=d.name;
svg.setAttribute('viewBox', '0 0 '+d.w+' '+d.h);
zones.forEach((z,i)=>{let a=document.createElement('span'),dot=document.createElement('i');
dot.style.background=colors[i]||'hsl('+i*137.5+' 70% 70%)';a.append(dot,z);$('zones').append(a)});
function el(tag,attrs,parent=svg){
 let n=document.createElementNS('http://www.w3.org/2000/svg',tag);
 for(let [k,v] of Object.entries(attrs))n.setAttribute(k,v);parent.append(n);return n;
}
function draw(){
 const view=d.views[mode];svg.replaceChildren();
 $('original').setAttribute('aria-pressed',mode===0);$('after').setAttribute('aria-pressed',mode===1);
 $('stats').textContent=d.entry+' → '+d.target+'    |    Reachable '+view.reached.length+'/'+d.nodes.length+'    |    '+(view.cost===null?'Target unreachable':'Minimum cost '+view.cost);
 $('route').textContent=view.path.join(' → ')||'No remaining route';
 $('heading').textContent=d.entry===d.target?'Entry and target coincide. No separating cut exists.':!d.cut.length?'Target already unreachable':(mode?'Removed connections':'Minimum cut preview')+' ('+d.cut.length+')';
 $('cuts').textContent=d.cut.map(e=>e.join(' → ')).join('   •   ');
 const defs=el('defs',{});
 for(const [id,color] of [['routeArrow','#79f2d3'],['cutArrow','#ff9292'],['plainArrow','#879cb9']]){
 let m=el('marker',{id,markerWidth:10,markerHeight:10,refX:9,refY:5,orient:'auto',markerUnits:'userSpaceOnUse'},defs);
 el('path',{d:'M0 0 L10 5 L0 10 Z',fill:color},m)}
 for(let [u,v,w] of d.edges){
 let a=byId.get(u),b=byId.get(v),dx=b.x-a.x,dy=b.y-a.y,len=Math.hypot(dx,dy)||1;
 let curve=d.edges.some(([x,y])=>x===v&&y===u)?32:0;
 let x=(a.x+b.x)/2-curve*dy/len,y=(a.y+b.y)/2+curve*dx/len;
 let path='M'+(a.x+24*dx/len)+' '+(a.y+24*dy/len)+' Q'+x+' '+y+' '+(b.x-29*dx/len)+' '+(b.y-29*dy/len);
 let cut=d.cut.some(([i,j])=>i===u&&j===v),best=view.path.some((i,j)=>i===u&&view.path[j+1]===v);
 if(best)el('path',{d:path,fill:'none',stroke:'#79f2d3','stroke-width':cut?7:4,'marker-end':'url(#routeArrow)'});
 if(cut||!best)el('path',{d:path,fill:'none',stroke:cut?'#ff9292':'#879cb9','stroke-width':cut?3:1.6,'stroke-dasharray':cut?'8 6':'none','marker-end':cut&&mode?'none':cut?'url(#cutArrow)':'url(#plainArrow)'});
 el('text',{x:(a.x+b.x+2*x)/4,y:(a.y+b.y+2*y)/4-6}).textContent=w;
 }
 for(let n of d.nodes){
 let g=el('g',{class:'host',transform:'translate('+n.x+' '+n.y+')',opacity:view.reached.includes(n.id)?1:0.48});
 el('title',{},g).textContent=n.id+' · '+n.zone;
 if(n.id===d.target)el('circle',{r:26,fill:'none',stroke:'#fff','stroke-width':2},g);
 el('circle',{r:21,fill:$('zones').children[zones.indexOf(n.zone)].firstChild.style.background},g);
 el('text',{y:n.id==='ad01'?-35:46},g).textContent=n.id+(n.id===d.entry?' · entry':'');
 g.onpointerdown=e=>{drag=n;svg.setPointerCapture(e.pointerId)};
 }
}
svg.onpointermove=e=>{if(!drag)return;let p=new DOMPoint(e.clientX,e.clientY).matrixTransform(svg.getScreenCTM().inverse());
drag.x=Math.max(32,Math.min(d.w-32,p.x));drag.y=Math.max(32,Math.min(d.h-55,p.y));draw()};
svg.onlostpointercapture=svg.onpointercancel=svg.onpointerup=()=>drag=null;
$('original').onclick=()=>{mode=0;draw()};$('after').onclick=()=>{mode=1;draw()};
$('reset').onclick=()=>{d.nodes.forEach((n,i)=>[n.x,n.y]=initial[i]);draw()};draw();
</script></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path, nargs="?", default=OFFICE)
    parser.add_argument("--target")
    args = parser.parse_args()
    try:
        target = args.target
        if target is None and args.scenario.resolve() == OFFICE.resolve():
            target = "db01"
        data = report(load_scenario(args.scenario), target)
        out = ROOT / "reports" / "zone_map.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(render(data), encoding="utf-8")
        print("Saved", out)
    except (OSError, ValueError, ValidationError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
