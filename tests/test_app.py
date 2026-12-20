"""Smoke test: the Streamlit app runs without exceptions under a few settings."""
from pathlib import Path

import pytest

AppTest = pytest.importorskip("streamlit.testing.v1").AppTest
APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_runs():
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception


def test_app_presets_and_modes():
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.selectbox(key="preset").set_value("Data-driven timeline (METR long-run trend)").run()
    assert not at.exception
    at.radio(key="defection_model").set_value("game").run()
    assert not at.exception
    at.radio(key="map_view").set_value("Race − regulation").run()
    assert not at.exception
