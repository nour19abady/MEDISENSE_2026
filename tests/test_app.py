```python
"""Smoke tests for the current MEDISENSE Streamlit application."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = str(Path(__file__).resolve().parent.parent / "app.py")


def run_page(page="Dashboard"):
    """Run the app and navigate to the requested page."""
    at = AppTest.from_file(APP, default_timeout=180).run()

    if page != "Dashboard":
        at.sidebar.radio[0].set_value(page).run()

    return at


def test_dashboard_loads_without_errors():
    at = run_page("Dashboard")

    assert not at.exception


def test_supplier_evaluation_loads_without_errors():
    at = run_page("Supplier Evaluation")

    assert not at.exception


def test_about_page_loads_without_errors():
    at = run_page("About")

    assert not at.exception


def test_navigation_between_pages():
    at = run_page("Dashboard")
    assert not at.exception

    at.sidebar.radio[0].set_value("Supplier Evaluation").run()
    assert not at.exception

    at.sidebar.radio[0].set_value("About").run()
    assert not at.exception
```
