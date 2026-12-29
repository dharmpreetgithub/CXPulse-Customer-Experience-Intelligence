"""Runs the real Streamlit app in-process: every page, the filters and the simulator controls."""
import datetime as dt
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")
PAGES = ["overview", "experience", "delivery", "root_cause", "risk", "simulator", "recommendations"]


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


@pytest.mark.parametrize("page", ["overview", "experience", "delivery", "root_cause", "simulator"])
def test_filters_change_the_scope(page):
    at = start(page)
    assert "99,441" in text(at)
    at.multiselect(key="states").set_value(["RJ"]).run()
    at.multiselect(key="cats").set_value(["bed_bath_table"]).run()
    assert not at.exception
    assert "(filtered)" in text(at) and "99,441" not in text(at)


@pytest.mark.parametrize("page", ["overview", "experience", "delivery", "root_cause", "simulator"])
def test_tiny_and_empty_selections(page):
    at = start(page)
    at.multiselect(key="states").set_value(["RR"]).run()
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
