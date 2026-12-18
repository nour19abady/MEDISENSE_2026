"""Smoke tests: the whole Streamlit app runs without exceptions and the main flows work."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
DETAILED = "⚖️ Detailed — compare two at a time"


def run(page):
    at = AppTest.from_file(APP, default_timeout=180).run()
    if page != "Dashboard":
        at.sidebar.radio[0].set_value(page).run()
    return at


def reco(at):
    return " ".join(m.value for m in at.markdown if "Recommended" in m.value)


def test_dashboard():
    at = run("Dashboard")
    assert not at.exception
    assert len(at.metric) >= 5


def test_about_page():
    assert not run("About").exception


def test_evaluation_default_is_cefixime_and_recommends_sup001():
    at = run("Supplier Evaluation")
    assert not at.exception, at.exception
    assert "SUP001" in reco(at)


def test_manager_example_judgments_are_consistent():
    at = run("Supplier Evaluation")
    at.radio(key="ahp_mode").set_value(DETAILED).run()
    [b for b in at.button if "Example" in b.label][0].click().run()
    assert not at.exception and not at.error
    assert "SUP001" in reco(at)


def test_inconsistent_answers_are_rejected():
    at = run("Supplier Evaluation")
    at.radio(key="ahp_mode").set_value(DETAILED).run()
    for k, v in {"ahp_Effective_Cost__Lead_Time": 4, "ahp_Lead_Time__Credit_Days": 4,
                 "ahp_Effective_Cost__Credit_Days": -4}.items():
        at.slider(key=k).set_value(v).run()
    assert any("contradict" in e.value for e in at.error)
    assert not reco(at)                                  # no recommendation while answers are inconsistent


def test_add_custom_criterion_and_new_supplier():
    at = run("Supplier Evaluation")
    [x for x in at.text_input if x.label == "Name"][0].set_value("Return policy")
    [b for b in at.button if b.label == "Add criterion"][0].click().run()
    assert any(c["name"] == "Return policy" for c in at.session_state["criteria"])
    [x for x in at.text_input if x.label == "Supplier name"][0].set_value("Delta Pharma")
    at.number_input(key="ns_MED005_Effective_Cost").set_value(70.0)
    at.number_input(key="ns_MED005_Lead_Time").set_value(1.0)
    [b for b in at.button if b.label == "Add supplier"][0].click().run()
    assert not at.exception and not at.error
    assert "Delta Pharma" in reco(at)                    # cheap + fast new supplier wins


def test_calculation_details_are_hidden_until_switched_on():
    at = run("Supplier Evaluation")
    assert len(at.tabs) == 4
    at.sidebar.toggle[0].set_value(True).run()
    assert not at.exception and len(at.tabs) == 5
