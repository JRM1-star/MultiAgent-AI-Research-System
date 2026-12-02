"""Smoke-test the Streamlit UI with a fake pipeline (needs apply_patches.py to have been run)."""
from pathlib import Path

import pipeline
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
FAKE = {"search_results": "s", "reader_results": "r", "report": "# Report\n\nBody", "critic_result": "Score: 8/10",
        "total_seconds": 1.2, "cached": False}


def test_run_flow_renders_report(monkeypatch):
    monkeypatch.setattr(pipeline, "run_research_pipeline", lambda topic, progress=None, **kw: dict(FAKE))
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="topic_input").set_value("quantum computing")
    at.button[0].click().run()
    assert not at.exception
    assert at.session_state["results"]["writer"] == "# Report\n\nBody"


def test_pipeline_error_is_shown_not_crashed(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("groq down")
    monkeypatch.setattr(pipeline, "run_research_pipeline", boom)
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input(key="topic_input").set_value("x")
    at.button[0].click().run()
    assert not at.exception
    assert any("groq down" in e.value for e in at.error)