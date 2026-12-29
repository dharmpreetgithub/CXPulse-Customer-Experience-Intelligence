"""Executive action report: one self-contained HTML page that prints cleanly to PDF."""
from html import escape as e

CSS = """
body{font:15px/1.5 'Segoe UI',system-ui,sans-serif;color:#191919;max-width:860px;margin:32px auto;padding:0 20px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:32px 0 8px}h3{font-size:16px;margin:0 0 4px}
.sub,.meta{color:#555}.meta{font-size:13px;margin-bottom:8px}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:6px 10px 6px 0;border-bottom:1px solid #e3e6ea;vertical-align:top}th{color:#555;font-weight:600}
td.n,th.n{text-align:right}.rec{border:1px solid #e3e6ea;border-radius:8px;padding:16px 18px;margin:14px 0;break-inside:avoid}
dl{margin:8px 0 0;display:grid;grid-template-columns:130px 1fr;gap:4px 12px}dt{color:#555}dd{margin:0}ul{margin:4px 0;padding-left:18px}
@media print{body{margin:0;max-width:none}}
"""


def pct(x):
    return f"{100 * x:.1f}%"


def executive_report(k, period, changes, insights, recs, matrix):
    kpis = [("Orders", f"{k['orders']:,}"), ("Average review score", f"{k['avg_review_score']:.2f} / 5"), ("Negative review rate", pct(k["negative_review_rate"])),
            ("On-time delivery", pct(k["on_time_rate"])), ("Non-delivery rate", pct(k["non_delivery_rate"])), ("Repeat purchase rate", pct(k["repeat_purchase_rate"]))]
    h = [f"<!doctype html><html lang='en'><meta charset='utf-8'><meta name='viewport' content='width=device-width'><title>CXPulse executive action report</title><style>{CSS}</style>",
         "<h1>CXPulse executive action report</h1>",
         "<p class='sub'>Olist public e-commerce data, Sep 2016 to Oct 2018. Review scores are a satisfaction proxy, not CSAT or NPS. Findings are associations, not proof of cause.</p>",
         "<h2>Position</h2><table><tr>" + "".join(f"<th>{e(n)}</th>" for n, _ in kpis) + "</tr><tr>" + "".join(f"<td>{e(v)}</td>" for _, v in kpis) + "</tr></table>",
         f"<h2>What changed</h2><p class='sub'>{e(period)}</p>"]
    if len(changes):
        h.append("<table><tr><th>KPI</th><th class='n'>Before</th><th class='n'>After</th><th class='n'>Change (points)</th><th>Reliable?</th></tr>")
        h += [f"<tr><td>{e(r.name)}</td><td class='n'>{pct(r.before)}</td><td class='n'>{pct(r.after)}</td><td class='n'>{100 * r.change:+.1f}</td><td>{'Yes' if r.significant else 'Could be chance'}</td></tr>"
              for r in changes.itertuples(index=False)]
        h.append("</table>")
    h += [f"<p><b>{e(i['title'])}.</b> {e(i['detail'])} {e(i['context'])}</p>" for i in insights]
    h.append("<h2>Priorities</h2><table><tr><th>Recommendation</th><th>Priority</th><th>Severity</th><th class='n'>Impact</th><th class='n'>Scale</th><th class='n'>Urgency</th><th class='n'>Actionability</th><th class='n'>Score</th></tr>")
    for r in recs:
        s = r["scores"]
        h.append(f"<tr><td>{e(r['title'])}</td><td>{r['priority']}</td><td>{r['severity']}</td>" + "".join(f"<td class='n'>{s[c]}</td>" for c in ("impact", "scale", "urgency", "actionability")) + f"<td class='n'>{r['score']:.1f}</td></tr>")
    h.append("</table><p class='sub'>Scores run from 1 to 5. Impact counts double. Actionability is a judgement; the other three are measured.</p><h2>Actions</h2>")
    for i, r in enumerate(recs, 1):
        rows = [("Problem", r["problem"]), ("Affected", r["segment"]), ("Action", r["action"]), ("KPIs", r["kpi"]), ("Expected direction", r["direction"]),
                ("How to measure", r["measurement"]), ("Monitoring", r["monitoring"]), ("Limitation", r["caveat"])]
        h.append(f"<div class='rec'><h3>{i}. {e(r['title'])}</h3><div class='meta'>{r['priority']} | Severity: {r['severity']} | Owner: {e(r['owner'])}</div><ul>"
                 + "".join(f"<li>{e(x)}</li>" for x in r["evidence"]) + "</ul><dl>" + "".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in rows) + "</dl></div>")
    return "\n".join(h) + "</html>\n"
