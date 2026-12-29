"""Runs the real Streamlit app in-process: every page, the filters and the simulator controls."""
import datetime as dt
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")
PAGES = ["overview", "journey", "experience", "delivery", "root_cause", "investigate", "customers", "risk", "simulator", "experiments", "recommendations"]
SCOPED = [p for p in PAGES if p not in ("risk", "experiments", "recommendations")]


def start(page="overview"):
    at = AppTest.from_file(APP, default_timeout=90).run()
    if page != "overview":
        at.switch_page(f"views/{page}.py").run()
    return at


def text(at):
    return " ".join(m.value for m in at.markdown)


@pytest.mark.parametrize("page", PAGES)
def test_page_loads(page):
    at = start(page)
    assert not at.exception
    assert at.title


@pytest.mark.parametrize("page", SCOPED)
def test_filters_change_the_scope(page):
    at = start(page)
    assert "99,441" in text(at)
    at.multiselect(key="states").set_value(["RJ"]).run()
    at.multiselect(key="cats").set_value(["bed_bath_table"]).run()
    assert not at.exception
    assert "(filtered)" in text(at) and "99,441" not in text(at)


@pytest.mark.parametrize("page", SCOPED)
def test_tiny_and_empty_selections(page):
    at = start(page)
    at.multiselect(key="states").set_value(["RR"]).run()
    assert not at.exception
    at.multiselect(key="cats").set_value(["audio"]).run()
    assert not at.exception
    at.date_input(key="dates").set_value((dt.date(2016, 9, 4), dt.date(2016, 9, 5))).run()
    assert not at.exception
    assert any("No orders match" in i.value for i in at.info)


def test_simulator_responds():
    at = start("simulator")
    before = text(at)
    at.slider(key="sim_late").set_value(80).run()
    assert not at.exception and text(at) != before
    next(b for b in at.button if b.label == "Conservative").click().run()
    assert not at.exception and at.slider(key="sim_late").value == 10


def test_simulator_new_levers_and_saved_scenarios():
    at = start("simulator")
    before = text(at)
    at.slider(key="sim_region").set_value(50).run()
    at.slider(key="sim_category").set_value(50).run()
    assert not at.exception and text(at) != before
    at.text_input(key="sim_name").set_value("Regional push").run()
    next(b for b in at.button if b.label == "Save scenario").click().run()
    assert not at.exception and "Regional push" in at.session_state["sim_saved"]
    for key in ("late", "target", "success", "seller", "undelivered", "recovery", "causal", "region", "category"):
        at.slider(key=f"sim_{key}").set_value(0)
    at.run()
    assert not at.exception


def test_drill_down_and_back():
    at = start("investigate")
    button = lambda label: next(b for b in at.button if b.label == label)
    button("Drill in").click().run()
    assert not at.exception and at.session_state["inv_path"] == [("outcome", "3+ days late")]
    assert "All orders / Delivery outcome: 3+ days late" in text(at)
    at.selectbox(key="inv_dim").set_value("customer_state").run()
    button("Drill in").click().run()
    assert not at.exception and len(at.session_state["inv_path"]) == 2
    at.multiselect(key="states").set_value(["RR"]).run()          # the drilled segment may now be empty
    assert not at.exception
    at.multiselect(key="states").set_value([]).run()
    button("Start over").click().run()
    assert at.session_state["inv_path"] == []


@pytest.mark.parametrize("metric", ["is_late", "undelivered", "is_late_handoff"])
def test_every_metric_and_dimension_works(metric):
    at = start("investigate")
    at.selectbox(key="inv_metric").set_value(metric).run()
    from cxpulse.investigate import DIMENSIONS
    for dim in [d for d in DIMENSIONS if d != "outcome"]:
        at.selectbox(key="inv_dim").set_value(dim).run()
        assert not at.exception, dim


def test_executive_page_comparisons_and_drivers():
    at = start()
    seen = set()
    for choice in ("Latest month vs previous month", "Last 3 months vs same months last year"):
        at.button_group(key="compare").set_value(choice).run()
        assert not at.exception
        seen.add(text(at))
    assert len(seen) == 2
    at.selectbox(key="driver_metric").set_value("is_late").run()
    at.selectbox(key="driver_dim").set_value("category").run()
    assert not at.exception


def test_experiment_page_controls():
    from cxpulse import experiments
    at = start("experiments")
    for d in experiments.DESIGNS:
        at.selectbox(key="ex_pick").set_value(d["key"]).run()
        at.slider(key="ex_drop").set_value(5).run()
        assert not at.exception, d["key"]
    at.number_input(key="ex_k0").set_value(5000).run()
    assert not at.exception and at.error


def test_risk_page_break_even():
    at = start("risk")
    before = text(at)
    at.slider(key="risk_worth").set_value(5).run()
    assert not at.exception and text(at) != before
