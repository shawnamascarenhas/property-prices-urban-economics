"""Smoke test the complete Phase 12 Streamlit research platform."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_dashboard_renders_all_research_sections() -> None:
    script = Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py"
    app = AppTest.from_file(script, default_timeout=30)
    app.run()

    assert not app.exception
    assert len(app.tabs) == 6
    assert len(app.metric) == 8
    assert len(app.dataframe) >= 6
    assert len(app.get("plotly_chart")) >= 7
    assert any("conditional associations" in caption.value for caption in app.caption)
