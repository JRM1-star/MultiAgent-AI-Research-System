from types import SimpleNamespace

import pytest

import cache
import pipeline


class FakeAgent:
    def __init__(self, messages):
        self.messages = messages

    def invoke(self, _):
        return {"messages": self.messages}


class FakeChain:
    def __init__(self, out):
        self.out = out

    def invoke(self, _):
        return self.out


def msg(text):
    return SimpleNamespace(content=text)


@pytest.fixture(autouse=True)
def fakes(tmp_path, monkeypatch):
    monkeypatch.setattr(cache, "DB_PATH", tmp_path / "c.db")
    search = FakeAgent([msg("raw tool: URL:https://a.com/1 URL:https://b.com/2"), msg("summary with https://a.com/1")])
    reader = FakeAgent([msg("scraped page text https://c.com/3"), msg("clean reader summary")])
    monkeypatch.setattr(pipeline, "build_search_agent", lambda: search)
    monkeypatch.setattr(pipeline, "build_reader_agent", lambda: reader)
    monkeypatch.setattr(pipeline, "writer_chain", FakeChain("# Report\nSources: https://a.com/1"))
    monkeypatch.setattr(pipeline, "critic_chain", FakeChain("Score: 8/10\nStrengths:\n- ok"))


def test_pipeline_returns_structured_state_and_reports_progress():
    steps = []
    state = pipeline.run_research_pipeline("topic", progress=lambda n, m: steps.append(n), use_cache=False)
    assert steps == [1, 2, 3, 4]
    assert state["report"].startswith("# Report") and state["score"] == 8.0
    assert set(state["timings"]) == {"search", "reader", "writer", "critic"}
    # raw tool output URLs (not just the agent's final summary) count as retrieved
    assert {"https://a.com/1", "https://b.com/2", "https://c.com/3"} <= set(state["retrieved_urls"])


def test_second_call_is_served_from_cache():
    first = pipeline.run_research_pipeline("Same Topic", progress=lambda *_: None)
    second = pipeline.run_research_pipeline("same  topic", progress=lambda *_: None)
    assert first["cached"] is False and second["cached"] is True
    assert cache.runs_today() == 1


def test_daily_limit_blocks_uncached_runs(monkeypatch):
    monkeypatch.setattr(cache, "DAILY_LIMIT", 0)
    with pytest.raises(pipeline.RateLimitError):
        pipeline.run_research_pipeline("new topic", progress=lambda *_: None)


def test_empty_topic_rejected():
    with pytest.raises(ValueError):
        pipeline.run_research_pipeline("   ")