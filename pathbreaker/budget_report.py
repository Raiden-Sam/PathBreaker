"""Offline budget comparison for the fictional office. Run python -m pathbreaker.budget_report."""
import argparse
from html import escape
from pathlib import Path

from .planner import greedy_planner
from .scenario import load_scenario, validate_scenario

ROOT = Path(__file__).resolve().parents[1]
OFFICE = ROOT / "scenarios" / "office.json"

# The original examples live inside planner.py's __main__ block.
FIXES = [
    dict(name="Patch app01", type="patch", host="app01", cost=2),
    dict(name="Rotate ad01 credentials", type="rotate", host="ad01", cost=1),
    dict(name="Block jump01 -> db01", type="block", source="jump01", target="db01", cost=1),
]


def compare(scenario):
    validate_scenario(scenario)
    hosts = {node["id"] for node in scenario["nodes"]}
    edges = {(e["source"], e["target"]) for e in scenario["edges"]}
    if not {"app01", "ad01"} <= hosts or ("jump01", "db01") not in edges:
        raise ValueError("The reference office fixes do not match this scenario.")
    plans = []
    for budget in range(sum(f["cost"] for f in FIXES) + 1):
        result = greedy_planner(scenario, FIXES, budget)
        result.pop("modified_scenario")
        initial = result["initial_risk"]
        change = initial - result["final_risk"]
        result.update(budget=budget, reduction=change,
                      percent=100 * change / initial if initial else None)
        plans.append(result)
    return plans


def chart(title, before, after, fmt):
    bars = []
    for label, value in [("Before", before), ("After", after)]:
        width = 100 * value / before if before else 0
        bars.append(f'<div class="bar">{label}<div class="track">'
                    f'<div style="width:{width:.4f}%"></div></div>'
                    f'<b>{value:{fmt}}</b></div>')
    return f'<div><h3>{title}</h3>{"".join(bars)}</div>'


def panel(plan):
    b = plan["budget"]
    percent = plan["percent"]
    pct = f"{percent:.2f}%" if percent is not None else "N/A"
    risk = chart("Network risk", plan["initial_risk"], plan["final_risk"], ".4f")
    value = chart("Reachable asset value", plan["initial_value"], plan["final_value"], "g")
    rows = []
    for i, fix in enumerate(plan["selected_fixes"], 1):
        rows.append(f'<tr><td>{i}. {escape(fix["name"])}</td><td>{fix["cost"]}</td>'
                    f'<td>{fix["risk_reduction"]:.4f}</td><td>{fix["efficiency"]:.4f}</td></tr>')
    if not rows:
        message = "No budget allocated." if not b else "No affordable fix reduces risk."
        rows.append(f'<tr><td colspan="4">{message}</td></tr>')
    if plan["remaining_budget"]:
        note = "No remaining fix fits the unused budget and reduces risk."
    elif b:
        note = "The selected fixes use the full budget."
    else:
        note = "Select a higher budget to compare simulated fixes."
    return f"""
    <article id="p{b}">
    <div class="metrics">
      <div>Risk reduction<strong>{pct}</strong></div>
      <div>Risk points saved<strong>{plan['reduction']:.4f}</strong></div>
      <div>Budget used<strong>{plan['budget_used']} / {b}</strong></div>
      <div>Units left<strong>{plan['remaining_budget']}</strong></div>
    </div>
    <section class="charts">{risk}{value}</section>
    <section><h2>Recommended fixes</h2>
    <div class="scroll"><table><thead><tr><th>In selection order</th><th>Cost</th>
    <th>Risk saved</th><th>Saved per unit</th></tr></thead>
    <tbody>{''.join(rows)}</tbody></table></div><p>{note}</p></section>
    </article>"""


STYLE = """
*{box-sizing:border-box}body{margin:0;background:#091322;color:#edf5ff;font:15px/1.5 system-ui;
font-variant-numeric:tabular-nums}main{max-width:1060px;margin:auto;padding:34px 24px}
small{letter-spacing:2px;font-weight:700;color:#86ead1}h1{font-size:clamp(25px,4vw,36px);margin:5px 0}
p,footer{color:#acbfd7;font-size:14px;margin:8px 0}h2,h3{margin:0 0 12px;font-size:17px}
label{display:inline-block;margin:6px 4px 6px 0;border-radius:8px;padding:8px 18px;cursor:pointer;
background:#1a2b45;border:1px solid #3a4e69;font-weight:600}label:hover{border-color:#81eed2}
input{position:absolute;opacity:0;width:1px;height:1px}input:focus-visible+label{outline:3px solid white}
input:checked+label{color:#0a2830;background:#88eed3}article{display:none}
.metrics,.charts{display:grid;gap:14px;grid-template-columns:repeat(4,1fr);margin-top:16px}
section,.metrics>div{background:#111f36;border:1px solid #293e58;border-radius:14px;padding:20px}
.metrics>div{font-size:14px;color:#b6c7df}.metrics strong{display:block;font-size:26px;color:white}
.metrics>div:first-child strong{color:#86eed0}.charts{grid-template-columns:1fr 1fr;gap:35px;margin-bottom:16px}
.bar{display:grid;grid-template-columns:50px 1fr 65px;align-items:center;gap:10px;margin-top:10px;color:#bdcde2}
.track,.track div{height:12px;border-radius:4px;background:#243653}.track div{background:#92b7fe}
.bar:last-child .track div{background:#7ce2c9}b{text-align:right;color:white}
.scroll{overflow:auto}table{border-collapse:collapse;width:100%;min-width:475px}
th,td{text-align:right;padding:10px 2px;border-bottom:1px solid #2c415e}th{color:#b9c9de;font-size:13px}
td:first-child,th:first-child{text-align:left}footer{margin-top:20px}summary{cursor:pointer;color:#91ecd6}
@media(max-width:720px){.metrics{grid-template-columns:1fr 1fr}.charts{grid-template-columns:1fr}
main{padding:20px 12px}label{padding:8px 13px}.metrics>div{padding:12px}}
@media print{body{print-color-adjust:exact}main{padding:0}label{display:none}input:checked+label{display:inline-block}}
"""


def render(name, plans, budget=3):
    if budget not in range(len(plans)):
        raise ValueError("Budget outside the comparison range.")
    rules, controls, panels = [], [], []
    for plan in plans:
        b = plan["budget"]
        rules.append(f"#b{b}:checked ~ #p{b} {{display:block}}")
        checked = "checked" if b == budget else ""
        controls.append(f'<input type="radio" id="b{b}" name="budget" {checked}>'
                        f'<label for="b{b}">{b}</label>')
        panels.append(panel(plan))
    options = "".join(f"<li>{escape(f['name'])} · cost {f['cost']}</li>" for f in FIXES)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <title>PathBreaker | Remediation budget</title><style>{STYLE}{''.join(rules)}</style></head>
    <body><main><small>PATHBREAKER / LOCAL SIMULATION</small><h1>Remediation budget</h1>
    <p>{escape(name)} · Select a budget in cost units to compare plans.</p>
    {''.join(controls)}{''.join(panels)}
    <footer><details><summary>Candidate fixes and costs</summary><ul>{options}</ul></details>
    <p>Each budget starts from the original office. The greedy planner selects the affordable fix
    with the largest positive risk reduction per unit, then recalculates. It can miss a better combination.</p>
    <p>Risk sums asset value divided by (1 + minimum path cost) for reachable assets.
    Reachable value sums their asset values. Both exclude the entry host. Risk reduction is relative
    to initial risk and is undefined when initial risk is zero.</p></footer></main></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--budget", type=int, default=3, choices=range(sum(f["cost"] for f in FIXES)+1),
                        help="Budget selected when the report opens")
    args = parser.parse_args()
    scenario = load_scenario(OFFICE)
    plans = compare(scenario)
    out = ROOT / "reports" / "budget_report.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(scenario["name"], plans, args.budget), encoding="utf-8")
    for p in plans:
        print(f"Budget {p['budget']} | Used {p['budget_used']} | Risk {p['initial_risk']:.4f} -> "
              f"{p['final_risk']:.4f} | Value {p['initial_value']} -> {p['final_value']}")
    print("Saved", out)


if __name__ == "__main__":
    main()
