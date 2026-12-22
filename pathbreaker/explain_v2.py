"""Run python -m pathbreaker.explain_v2 from the PathBreaker root."""
from html import escape
from math import comb
import joblib
import numpy as np
import pandas as pd


def explain(model, X):
    """Exact Shapley values using the office rows as the reference distribution."""
    n, p = X.shape
    if not 1 <= p <= 12 or not n or X.isna().any().any():
        raise ValueError("Expected complete V2 office rows with up to 12 features.")
    index = list(model.classes_).index(1)
    scores = model.predict_proba(X)[:, index]
    masks = np.arange(1 << p)
    bits = 1 << np.arange(p)
    included = (masks[:, None] & bits) != 0
    sizes = included.sum(axis=1)
    weights = np.array([1 / (p * comb(p - 1, k)) for k in range(p)])
    values = np.zeros((n, p))
    for i in range(n):
        # Each mask keeps this host's selected features. The remaining
        # columns come together from one reference host at a time.
        batch = pd.DataFrame({
            col: np.where(included[:, j, None], X[col].iloc[i],
                          X[col].to_numpy()[None, :]).ravel()
            for j, col in enumerate(X.columns)
        })
        means = model.predict_proba(batch)[:, index].reshape(-1, n).mean(axis=1)
        for j, bit in enumerate(bits):
            absent = masks[~included[:, j]]
            changes = means[absent + bit] - means[absent]
            values[i, j] = changes @ weights[sizes[absent]]
    np.testing.assert_allclose(scores.mean() + values.sum(axis=1), scores, atol=1e-7)
    return scores, values


class Recorder:
    """Reuse dashboard_v2's exact feature preparation, including demo defaults."""
    def __init__(self, model):
        self.model = model
        self.classes_ = model.classes_

    def predict_proba(self, X):
        self.frame = X.copy()
        return self.model.predict_proba(X)


def chart(names, values, row=None):
    scale = max(0.000001, max(abs(values)))
    lines = []
    for j in np.argsort(-np.abs(values), kind="stable"):
        val = values[j]
        label = str(names[j]).replace("_", " ").capitalize()
        if row is not None:
            raw = row.iloc[j]
            label += " = " + (f"{raw:.4g}" if isinstance(raw, float) else str(raw))
        color = "#84baff" if row is None else ("#79efd0" if val >= 0 else "#ffad80")
        amount = f"{val*100:.2f}" if row is None else f"{val*100:+.2f}"
        lines.append(f'<div class="xb"><span>{escape(label)}</span><div>'
                     f'<div style="background:{color};width:{abs(val)/scale:.3%}"></div>'
                     f'</div><b style="color:{color}">{amount} pp</b></div>')
    return "".join(lines)


def panel(X, scores, values):
    mean = scores.mean()
    importance = np.abs(values).mean(axis=0)
    parts = ["""<style>
    #xai{background:#121e33;color:#eff6ff;padding:22px;margin:20px auto;
    max-width:1320px;border:1px solid #30405c;border-radius:14px;font:15px/1.5 system-ui}
    #xai p{color:#bdd0e7;font-size:14px} #xai summary{cursor:pointer;padding:12px 0;color:#9ff0dc}
    #xai details{border-top:1px solid #31405a} #xai .xb{display:grid;align-items:center;
    grid-template-columns:minmax(130px,2fr) 3fr 95px;gap:12px;margin:8px 0;font-size:14px}
    #xai .xb div{height:9px;border-radius:6px;background:#243451}
    #xai b{text-align:right;font-variant-numeric:tabular-nums}
    </style><section id="xai"><h2>What drives the V2 scores?</h2>
    <p>Original office only · Synthetic inputs are listed in Office priorities.
    Scores estimate the high-priority label. Isolation impact measures a different quantity.</p>
    <h3>Feature importance across this office</h3>
    <p>Mean absolute contribution in percentage points (pp). Larger bars indicate more variation attributed to that feature.</p>""",
    chart(X.columns, importance),
    f"""<h3>Individual explanations · Office average {mean:.2%}</h3>
    <p>Expand a host to see which features raise (+) or lower (−) its score relative to the average.
    Each chart scales to its largest bar. Values are rounded.</p>"""]
    for i in np.argsort(-scores, kind="stable"):
        parts.append(f'<details{" open" if i == scores.argmax() else ""}><summary>'
                     f'{escape(str(X.index[i]))} · {scores[i]:.2%} · '
                     f'{100*(scores[i]-mean):+.2f} pp from average</summary>'
                     + chart(X.columns, values[i], X.iloc[i]) + '</details>')
    parts.append("""<p>Method · Exact Shapley contributions averaged over the original office assets.
    Mixing features can produce hypothetical combinations. These values explain model behavior,
    not the effect of a real intervention or performance on other networks.</p></section>""")
    return "".join(parts)


def main():
    from pathbreaker import dashboard_v2 as dash
    from pathbreaker.dashboard import render
    from pathbreaker.scenario import load_scenario
    data = dash.collect()
    office = load_scenario(dash.ROOT / "scenarios" / "office.json")
    bundle = joblib.load(dash.ROOT / "models" / "priority_model_v2.joblib")
    recorder = Recorder(bundle["model"])
    # Keep the same order as extract_features, before the ranking sort.
    from pathbreaker.features import extract_features
    hosts = [r["host_id"] for r in extract_features(office)]
    dash.rank_assets(office, {**bundle, "model": recorder})
    X = recorder.frame
    X.index = hosts
    print("Computing office explanations...")
    scores, values = explain(bundle["model"], X)
    expected = {r["host_id"]: r["priority_score"] for r in data["scores"]}
    np.testing.assert_allclose(scores, [expected[h] for h in hosts], atol=1e-7)
    html = render(data)
    
    if "</body>" in html:
        start, end = html.rsplit("</body>", 1)
    elif "</html>" in html:
        start, end = html.rsplit("</html>", 1)
        end = "</html>" + end
    else:
        start = html
        end = ""
    output = dash.ROOT / "reports" / "dashboard_v2_xai.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(start + dash.RANKING + panel(X, scores, values)
                      + "</body>" + end, encoding="utf-8")
    print(f"Verified {len(hosts)} scores. Office average {scores.mean():.2%}")
    print("Mean absolute contribution in percentage points")
    print(pd.Series(abs(values).mean(axis=0)*100, index=X.columns)
          .sort_values(ascending=False).round(3).to_string())
    print("Saved", output)


if __name__ == "__main__":
    main()
