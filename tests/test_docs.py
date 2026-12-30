"""The documents must stay true: links resolve, SQL examples run, and headline figures match the reports."""
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DOCS = [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]
GUIDE = (ROOT / "docs" / "INTERVIEW_GUIDE.md").read_text(encoding="utf-8")
LIVE = "https://cxpulse-customer-experience-intelligence-ecv7gkre5eappn4vsvy9v.streamlit.app"


def anchors(path):
    """Heading anchors, built the way GitHub builds them."""
    heads = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
    return {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in heads}


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.name)
def test_internal_links_resolve(path):
    broken = []
    for link in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
        if link.startswith("http"):
            continue
        file, _, anchor = link.partition("#")
        target = (path.parent / file).resolve() if file else path
        if not target.exists() or (anchor and anchor not in anchors(target)):
            broken.append(link)
    assert not broken


def test_live_link_is_at_the_top_and_spelled_the_same_everywhere():
    assert LIVE in "\n".join((ROOT / "README.md").read_text(encoding="utf-8").splitlines()[:10])
    for path in DOCS:
        for url in re.findall(r"https://cxpulse[\w.-]+", path.read_text(encoding="utf-8")):
            assert url.rstrip(".") == LIVE, path.name


def test_guide_sql_examples_run(con):
    examples = re.findall(r"```sql\n(.+?)```", GUIDE, re.S)
    assert len(examples) >= 8
    for sql in examples:
        assert len(con.execute(sql).df()) > 0


def test_headline_figures_match_the_reports():
    read = lambda name: json.loads((ROOT / "reports" / f"{name}.json").read_text(encoding="utf-8"))
    k, m, r, e = (read(n) for n in ("kpis", "model_metrics", "recovery_metrics", "model_evaluation"))
    win = next(t for t in m["test"] if t["model"] == m["winner"])
    model = next(t for t in r["test"] if t["model"] == r["winner"])
    rule = next(t for t in r["test"] if t["model"].startswith("Simple"))
    pct = lambda v: f"{100 * v:.1f}%"
    expected = [
        f"{k['orders']:,}", f"{k['avg_review_score']:.2f}", pct(k["negative_review_rate"]), pct(k["on_time_rate"]), pct(k["late_rate"]),
        f"{k['avg_delay_days']:.1f} days", pct(k["cancellation_rate"]), pct(k["non_delivery_rate"]), pct(k["repeat_purchase_rate"]), pct(k["freight_share"]),
        f"{win['roc_auc']:.3f}", pct(win["top10_recall"]), pct(win["top10_precision"]), pct(model["top10_recall"]), pct(rule["top10_recall"]),
        f"{e['auc_min']:.2f} to {e['auc_max']:.2f}"]
    assert [x for x in expected if x not in GUIDE] == []


def test_guide_covers_what_it_promises():
    assert len(re.findall(r"^\*\*\d+\. ", GUIDE, re.M)) >= 50
    assert len(re.findall(r"^### Case \d+", GUIDE, re.M)) >= 10
    terms = GUIDE.split("## 3. Glossary")[1].split("## 4. Every dashboard page")[0]
    for part in ("Meaning", "Why it matters", "In CXPulse", "In an interview"):
        assert terms.count(f"- **{part}:**") == len(re.findall(r"^#### ", terms, re.M))
    views = len(list((ROOT / "app" / "views").glob("*.py")))
    assert len(re.findall(r"^#### ", GUIDE.split("## 4. Every dashboard page")[1].split("## 5. The metrics")[0], re.M)) == views
